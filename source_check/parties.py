"""The parties of the ledger and their SEC company numbers (CIK).

Usage:
    python -m source_check.parties

The mapping in data/ledger_parties.csv is made by hand: for each party of the
ledger, its CIK, or "none", with the reason. This program helps make it and
checks it. It fetches the SEC's list of companies with a ticker,
company_tickers.json, with one request, and prints one line per party:

- the entries of the list whose name matches the party's name
- if data/ledger_parties.csv exists: whether the CIK there is in the list,
  and "missing" for a party that has no row yet

A party with a CIK whose company has no ticker is not an error: the line says
"CIK not in the list of tickers", and the reason in the file must explain it.
"""

import csv
import json
import re
import sys

from source_check.ledger import parties, read_ledger
from source_check.sec_client import (
    PACKAGE_FOLDER,
    ContactStringMissing,
    SecClient,
    read_contact_string,
)

TICKERS_ADDRESS = "https://www.sec.gov/files/company_tickers.json"
LEDGER_PARTIES_PATH = PACKAGE_FOLDER / "data" / "ledger_parties.csv"
NO_CIK = "none"

# Words that say what kind of company it is, not which one
LEGAL_FORMS = {
    "inc", "corp", "corporation", "co", "company", "ltd", "limited", "plc",
    "nv", "sa", "ag", "group", "holdings", "holding", "the", "llc", "lp", "de",
}  # fmt: skip


def name_words(name: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", name.lower().replace(".", ""))
    return [word for word in words if word not in LEGAL_FORMS]


def matches(party: str, title: str) -> bool:
    """True if the shorter of the two names starts the longer one, word for word."""
    a, b = name_words(party), name_words(title)
    if not a or not b:
        return False
    shorter, longer = sorted((a, b), key=len)
    return longer[: len(shorter)] == shorter


def company_list(client: SecClient) -> dict[str, list[dict]]:
    """CIK (as text, without leading zeros) -> the list's entries for it."""
    response = client.fetch(TICKERS_ADDRESS)
    if response.status != 200:
        raise RuntimeError(f"company_tickers.json: status {response.status}")
    companies = {}
    for entry in json.loads(response.body).values():
        companies.setdefault(str(entry["cik_str"]), []).append(entry)
    return companies


def read_ledger_parties() -> list[dict]:
    with LEDGER_PARTIES_PATH.open(newline="") as file:
        return list(csv.DictReader(file))


def main() -> int:
    try:
        contact_string = read_contact_string()
    except ContactStringMissing as problem:
        print(problem, file=sys.stderr)
        return 2

    client = SecClient("parties", contact_string)
    companies = company_list(client)
    mapped = (
        {row["party"]: row for row in read_ledger_parties()}
        if LEDGER_PARTIES_PATH.exists()
        else {}
    )

    all_parties = sorted({party for row in read_ledger() for party in parties(row)})
    for party in all_parties:
        found = [
            f"{entry['title']} ({entry['ticker']}, CIK {cik})"
            for cik, entries in companies.items()
            for entry in entries[:1]
            if matches(party, entry["title"])
        ]
        line = f"{party}: list has {'; '.join(found[:5]) or 'no match'}"
        if party not in mapped:
            line += " | missing"
        elif mapped[party]["cik"] == NO_CIK:
            line += " | mapped to none"
        elif mapped[party]["cik"] in companies:
            title = companies[mapped[party]["cik"]][0]["title"]
            line += f" | mapped to CIK {mapped[party]['cik']}, {title}"
        else:
            line += (
                f" | mapped to CIK {mapped[party]['cik']}, not in the list of tickers"
            )
        print(line)
    extra = sorted(set(mapped) - set(all_parties))
    if extra:
        print(f"In ledger_parties.csv, but not a party of the ledger: {extra}")
    print(
        f"Run {client.run}: {len(all_parties)} parties, {client.requests_sent} requests"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
