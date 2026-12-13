"""The only place in this project that sends requests to the SEC.

Every request goes through SecClient, which keeps the rules under
"Talking to the SEC" in CLAUDE.md:

- No request without a contact string. It comes from the environment
  variable SEC_USER_AGENT and is never printed or written to a file.
- At least one second between two requests, across all SEC hosts. Also from
  one run to the next, whichever program ran before: a run waits a second
  after the last request in any request log of the project.
- Only the three SEC hosts, only over https. A redirect is not followed.
- Nothing is fetched twice. An answer with status 200 is kept in the cache,
  and an address that failed is not asked for again in the same run.
- At most 1,500 requests in one run.
- On a refusal (status 403 or 429): a pause of ten minutes, then half speed.
  On a second refusal the run ends. A refusal is remembered for 24 hours,
  through the request logs: a run that starts in that time keeps the rest of
  the pause, goes at half speed and ends at its first refusal (spec 006).

Every request gets one row in a request log. A program that works with the
database writes it into the table sec_requests (spec 014), and the gap and
the memory of a refusal come from that table too, over the last 24 hours.
The closed measurements of packages 001 to 013 keep their own file in their
data folder, requests.csv; without another path the log is
source_check/data/requests.csv. A client reads these files as well.
"""

import csv
import hashlib
import http.client
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

PACKAGE_FOLDER = Path(__file__).parent
PROJECT_FOLDER = PACKAGE_FOLDER.parent
LOG_PATH = PACKAGE_FOLDER / "data" / "requests.csv"
CACHE_FOLDER = PACKAGE_FOLDER / "cache"

ALLOWED_HOSTS = ("www.sec.gov", "efts.sec.gov", "data.sec.gov")
MIN_GAP_SECONDS = 1.0
MAX_REQUESTS_PER_RUN = 1500
REFUSAL_STATUSES = (403, 429)
PAUSE_AFTER_REFUSAL_SECONDS = 10 * 60
# How long a later run remembers a refusal (decided by Q in spec 006)
REMEMBER_REFUSAL_SECONDS = 24 * 60 * 60
TIMEOUT_SECONDS = 30

LOG_COLUMNS = ["run", "sent_at", "host", "address", "status", "bytes", "sha256"]


class ContactStringMissing(Exception):
    """SEC_USER_AGENT is empty, or does not look like a name and an e-mail address."""


class RunEnded(Exception):
    """The run may send no more requests."""


@dataclass
class Response:
    # None if no answer came at all: no connection, a timeout, a broken answer
    status: int | None
    # Only for status 200
    body: bytes | None
    from_cache: bool = False


def read_contact_string(environ=os.environ) -> str:
    """The contact string from SEC_USER_AGENT. The messages never contain it."""
    value = environ.get("SEC_USER_AGENT", "").strip()
    if not value:
        raise ContactStringMissing(
            "SEC_USER_AGENT is not set. It needs a name and an e-mail address, "
            "see .env.example. No request was sent."
        )
    # A line break cannot be sent in a header, and the error that Python then
    # raises shows the whole string
    if any(not character.isprintable() for character in value):
        raise ContactStringMissing(
            "SEC_USER_AGENT holds a line break or another character that cannot "
            "be sent. It must be one line with a name and an e-mail address, "
            "see .env.example. No request was sent."
        )
    if "@" not in value or " " not in value:
        raise ContactStringMissing(
            "SEC_USER_AGENT does not look like a name and an e-mail address, "
            "see .env.example. No request was sent."
        )
    return value


def check_address(address: str) -> None:
    parts = urlsplit(address)
    if parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS:
        raise ValueError(f"Not an SEC address this project may fetch: {address}")


def path_in_cache(address: str, cache_folder: Path = CACHE_FOLDER) -> Path:
    """Where the answer for an address is kept. Programs that only read use it too."""
    # The file name is a fingerprint of the address, so any address fits.
    name = hashlib.sha256(address.encode()).hexdigest()
    return Path(cache_folder) / name


class _DoNotFollowRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        # Returning nothing makes urllib report the redirect as an HTTP error,
        # with its status (for example 301), instead of following it.
        return None


_OPENER = urllib.request.build_opener(_DoNotFollowRedirects)


def send_request(address: str, contact_string: str) -> tuple[int | None, bytes | None]:
    """Send one GET request. Returns the status and, for status 200, the body."""
    request = urllib.request.Request(address, headers={"User-Agent": contact_string})
    try:
        with _OPENER.open(request, timeout=TIMEOUT_SECONDS) as answer:
            body = answer.read()
            return answer.status, body if answer.status == 200 else None
    except urllib.error.HTTPError as error:
        return error.code, None
    except (OSError, http.client.HTTPException):
        return None, None


def request_logs(project_folder: Path = PROJECT_FOLDER) -> list[Path]:
    """The request logs in files of the project that a new run has to know.

    That is requests.csv in the data folder of a package, and of logs kept
    per month the two newest of each folder. A refusal is remembered for 24
    hours, so an older month cannot matter.
    """
    paths = set(Path(project_folder).glob("*/data/requests.csv"))
    for folder in Path(project_folder).glob("*/data"):
        paths.update(sorted(folder.glob("requests-*.csv"))[-2:])
    return sorted(paths)


def logged_requests(paths: list[Path]) -> list[tuple[datetime, str]]:
    """When each request in these logs was sent, and its status as the log holds it."""
    requests = []
    for path in paths:
        if not path.exists():
            continue
        with path.open(newline="") as file:
            for row in csv.DictReader(file):
                requests.append((datetime.fromisoformat(row["sent_at"]), row["status"]))
    return requests


def stored_requests(store, now: datetime) -> list[tuple[datetime, str]]:
    """The requests of the table sec_requests of the last 24 hours, as logged_requests."""
    since = (now - timedelta(seconds=REMEMBER_REFUSAL_SECONDS)).astimezone(UTC)
    rows = store.rows(
        "sec_requests", at_least={"sent_at": since.isoformat(timespec="milliseconds")}
    )
    return [(datetime.fromisoformat(row["sent_at"]), row["status"]) for row in rows]


def requests_of(store, programs: tuple[str, ...]) -> list[dict]:
    """The rows of the table sec_requests that runs of these programs sent.

    A run is named after its program and its start, for example
    "answer-20261213T072301Z". Until spec 014 each package kept its own
    request log, and a check reads the rows of the programs that wrote to it.
    """
    prefixes = tuple(f"{program}-" for program in programs)
    return [
        row for row in store.rows("sec_requests") if row["run"].startswith(prefixes)
    ]


class SystemClock:
    """The real clock. The tests use a fake one, so they never wait."""

    def monotonic(self) -> float:
        return time.monotonic()

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    def utc_now(self) -> datetime:
        return datetime.now(UTC)


class SecClient:
    """One client per run of a program. All its requests count as one run."""

    def __init__(
        self,
        program: str,
        contact_string: str,
        log_path: Path = LOG_PATH,
        cache_folder: Path = CACHE_FOLDER,
        max_requests: int = MAX_REQUESTS_PER_RUN,
        send=send_request,
        clock=None,
        project_folder: Path = PROJECT_FOLDER,
        store=None,
    ):
        self.contact_string = contact_string
        self.log_path = Path(log_path)
        # With a store (database/store.py), the log is its table sec_requests
        # and log_path is not written
        self.store = store
        # Where the request logs of the other packages are looked for
        self.project_folder = Path(project_folder)
        self.cache_folder = Path(cache_folder)
        self.max_requests = max_requests
        self.send = send
        self.clock = clock or SystemClock()

        # The run's name in the request log, for example probe-20261205T193000Z
        self.run = f"{program}-{self.clock.utc_now():%Y%m%dT%H%M%SZ}"
        self.requests_sent = 0
        self.refusals = 0
        self.asked_for = set()
        self.gap_seconds = MIN_GAP_SECONDS
        # The time on the monotonic clock before which no request may be sent
        self.next_request_at = None
        self._remember_earlier_runs()

    def _remember_earlier_runs(self) -> None:
        """Sets the start of this run by what the request logs say about earlier runs.

        The logs are this run's own, every request log of the project in a
        file, and with a store the rows of the last 24 hours of its table.

        - The first request comes at least one gap after the last request in
          any of them.
        - After a refusal in the last 24 hours, this run goes at half speed
          and counts that refusal as its first, so it ends at its next one.
          Its first request comes no earlier than ten minutes after it.
        """
        paths = {self.log_path, *request_logs(self.project_folder)}
        requests = logged_requests(sorted(paths))
        now = self.clock.utc_now()
        if self.store is not None:
            requests += stored_requests(self.store, now)
        if not requests:
            return
        seconds_left = 0.0

        # The log holds a status as text, for example "403"
        refused = [str(status) for status in REFUSAL_STATUSES]
        refusals = [sent_at for sent_at, status in requests if status in refused]
        if refusals:
            since_refusal = (now - max(refusals)).total_seconds()
            if since_refusal < REMEMBER_REFUSAL_SECONDS:
                self.refusals = 1
                self.gap_seconds = 2 * MIN_GAP_SECONDS
                # At most the whole pause, also if the log's time seems to lie
                # ahead of the clock
                seconds_left = min(
                    PAUSE_AFTER_REFUSAL_SECONDS,
                    PAUSE_AFTER_REFUSAL_SECONDS - since_refusal,
                )

        since_last = (now - max(sent_at for sent_at, _ in requests)).total_seconds()
        # At most one gap, for the same reason
        gap_left = min(self.gap_seconds, self.gap_seconds - since_last)
        seconds_left = max(seconds_left, gap_left)
        if seconds_left > 0:
            self.next_request_at = self.clock.monotonic() + seconds_left

    def fetch(self, address: str) -> Response:
        """The answer for one address: from the cache, or else from the SEC."""
        check_address(address)

        cache_path = path_in_cache(address, self.cache_folder)
        if cache_path.exists():
            return Response(status=200, body=cache_path.read_bytes(), from_cache=True)

        if address in self.asked_for:
            raise ValueError(
                f"Already requested in this run, without success: {address}"
            )
        if self.refusals >= 2:
            raise RunEnded("The SEC refused two requests. The run ends.")
        if self.requests_sent >= self.max_requests:
            raise RunEnded(f"This run has sent its {self.max_requests} requests.")

        self._wait_for_turn()
        sent_at = self.clock.utc_now()
        status, body = self.send(address, self.contact_string)
        self.next_request_at = self.clock.monotonic() + self.gap_seconds
        self.requests_sent += 1
        self.asked_for.add(address)

        if status == 200:
            self._keep_in_cache(cache_path, body)
        self._log(sent_at, address, status, body)

        if status in REFUSAL_STATUSES:
            self.refusals += 1
            # Half speed from now on, and a pause before the next request
            self.gap_seconds = 2 * MIN_GAP_SECONDS
            self.next_request_at = self.clock.monotonic() + PAUSE_AFTER_REFUSAL_SECONDS

        return Response(status=status, body=body)

    def _wait_for_turn(self) -> None:
        if self.next_request_at is None:
            return
        seconds_left = self.next_request_at - self.clock.monotonic()
        if seconds_left > 0:
            self.clock.sleep(seconds_left)

    def _keep_in_cache(self, cache_path: Path, body: bytes) -> None:
        # Write to a side file first, so an interrupted run leaves no half file.
        self.cache_folder.mkdir(parents=True, exist_ok=True)
        part_path = cache_path.with_suffix(".part")
        part_path.write_bytes(body)
        part_path.replace(cache_path)

    def _log(self, sent_at: datetime, address: str, status, body) -> None:
        row = [
            self.run,
            sent_at.isoformat(timespec="milliseconds"),
            urlsplit(address).hostname,
            address,
            "no answer" if status is None else status,
            "" if body is None else len(body),
            "" if body is None else hashlib.sha256(body).hexdigest(),
        ]
        if self.store is not None:
            self.store.add("sec_requests", [dict(zip(LOG_COLUMNS, row, strict=True))])
            return
        is_new_file = not self.log_path.exists()
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            if is_new_file:
                writer.writerow(LOG_COLUMNS)
            writer.writerow(row)
