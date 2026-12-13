"""Stand-ins for the clock and the network, shared by the tests.

With them, the tests of the request rules send nothing to the SEC and never wait.
No test reaches the database (spec 014): the tests run with neither its address
nor its key, and read a folder of tables or the copy in data/ instead.
"""

from datetime import UTC, datetime, timedelta

import pytest

from source_check.sec_client import SecClient

CONTACT_STRING = "Test Project test@example.com"


@pytest.fixture(autouse=True)
def no_database(monkeypatch):
    """Every test runs as GitHub's checks do: without the database's address and key."""
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SECRET_KEY", raising=False)


class FakeClock:
    """A clock that only moves when the client sleeps."""

    def __init__(self):
        self.seconds = 0.0

    def monotonic(self) -> float:
        return self.seconds

    def sleep(self, seconds: float) -> None:
        self.seconds += seconds

    def utc_now(self) -> datetime:
        return datetime(2026, 12, 5, tzinfo=UTC) + timedelta(seconds=self.seconds)


class FakeSec:
    """Answers in place of the SEC, with the statuses it was given, then with 200."""

    def __init__(self, clock: FakeClock, statuses: list[int | None]):
        self.clock = clock
        self.statuses = list(statuses)
        # One entry per request: the time on the clock, the address, the contact string
        self.requests = []

    def __call__(self, address: str, contact_string: str):
        self.requests.append((self.clock.monotonic(), address, contact_string))
        status = self.statuses.pop(0) if self.statuses else 200
        body = f"text of {address}".encode() if status == 200 else None
        return status, body

    def times(self) -> list[float]:
        return [time for time, _, _ in self.requests]


@pytest.fixture
def make_client(tmp_path):
    """Makes a client that talks to a FakeSec and writes into a temporary folder.

    Returns the client and the FakeSec. Two clients made in one test share
    the cache folder and the log, like two runs on the same machine. A test
    can give a client the request log of another package in the temporary
    folder, and start it some seconds after the fake clock's zero.
    """

    def make(statuses=(), max_requests=1500, log_path=None, started_at=0.0, store=None):
        clock = FakeClock()
        clock.seconds = started_at
        sec = FakeSec(clock, statuses)
        client = SecClient(
            "test",
            CONTACT_STRING,
            log_path=log_path or tmp_path / "requests.csv",
            cache_folder=tmp_path / "cache",
            max_requests=max_requests,
            send=sec,
            clock=clock,
            # The temporary folder stands for the project, so no test reads
            # the request logs of this repository
            project_folder=tmp_path,
            store=store,
        )
        return client, sec

    return make
