"""Write the results of the sample check (spec 010, T17) to sample-checks.csv.

Usage:
    python -m earlier.write_checks

Claude read the filings of the 20 sampled deals and wrote down, for each deal,
what it found. This program holds those findings and writes them to
earlier/data/sample-checks.csv, so the file is made in one way and can be made
again. It sends nothing and reads no filing. Whether each quote stands word for
word in its filing is checked by earlier/quotes.py.

Outcomes, as in T17 of the spec:
- agrees: a filing names the same companies, the same amount (rounded as the
  list rounds it) and a date within 30 days of the list's.
- differs: a filing records the deal, but the companies, the amount or the
  date do not agree.
- no filing found: no filing that the method reaches records the deal. This
  counts apart and not as a disagreement.
"""

import csv
import sys

from earlier.files import CHECKS_PATH, SAMPLE_PATH

COLUMNS = [
    "order",
    "deal",
    "outcome",
    "address",
    "accession",
    "form",
    "filed",
    "companies_agree",
    "amount_agree",
    "date_agree",
    "quote",
    "note",
]

ANTHROPIC_PROSPECTUS = (
    "https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/"
    "anthropicpbc-424b4.htm"
)

# One entry per sampled deal: outcome, address, accession, form, filed,
# companies, amount, date, quote, note.
FINDINGS = {
    "ibm-together-ai-cloud-2026-08": (
        "no filing found",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        (
            "Together AI files nothing with the SEC. IBM's filings in the window "
            "(two earnings 8-Ks, a notes 8-K, two 10-Qs) do not name Together AI "
            "or $240 million. Package 001 searched the same filings."
        ),
    ),
    "meta-coreweave-initial-2025-09": (
        "agrees",
        "https://www.sec.gov/Archives/edgar/data/1769628/0001769628-25-000050.txt",
        "0001769628-25-000050",
        "8-K",
        "2025-09-30",
        "yes",
        "yes",
        "yes",
        (
            "Meta has initially committed to pay the Company up to approximately "
            "$14.2 billion through December 14, 2031"
        ),
        (
            "CoreWeave's 8-K, item 1.01: the order form with Meta was entered on "
            "September 25, 2025, 5 days before the list's date."
        ),
    ),
    "xai-series-e": (
        "no filing found",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        (
            "xAI filed nothing with the SEC at the time. The 10-K of Nvidia and "
            "the 10-Q of Cisco in the window do not name xAI. SpaceX's prospectus "
            "of June 2026, after the window, lists xAI's Series E preferred stock "
            "with a carrying value, not an amount raised."
        ),
    ),
    "spacex-anthropic-colossus1-2026-05": (
        "differs",
        ANTHROPIC_PROSPECTUS,
        "0001628280-26-074944",
        "424B4",
        "2026-11-19",
        "yes",
        "no",
        "yes",
        (
            "Under the SpaceXAI Arrangements, we agreed to spend an aggregate of "
            "up to $120.5 billion over terms extending into 2029"
        ),
        (
            "The list's own source. It gives one sum for several agreements made "
            "between May and October 2026, not $45 billion for the first. "
            "SpaceX's prospectus dates the first agreement May 3, 2026 and "
            "names a monthly fee, but no total."
        ),
    ),
    "qualcomm-amazon-custom-silicon-2026-09": (
        "agrees",
        "https://www.sec.gov/Archives/edgar/data/804328/0001104659-26-105718.txt",
        "0001104659-26-105718",
        "8-K",
        "2026-09-08",
        "yes",
        "yes",
        "yes",
        (
            "by Amazon during the term of the Warrant, up to a maximum amount of "
            "$60 billion in payments"
        ),
        (
            "Qualcomm's 8-K: the agreement with Amazon is dated September 3, "
            "2026, 5 days before the list's date."
        ),
    ),
    "oracle-total-rpo-2026-09": (
        "agrees",
        "https://www.sec.gov/Archives/edgar/data/1341439/0001193125-26-387905.txt",
        "0001193125-26-387905",
        "8-K",
        "2026-09-10",
        "yes",
        "yes",
        "yes",
        (
            "Oracle booked more than $30 billion of additional AI cloud contracts "
            "in Q1 increasing its RPO to $664 billion"
        ),
        "Oracle's earnings 8-K. The list too names no customer.",
    ),
    "apld-hyperscaler-lease-150mw-2026-11": (
        "agrees",
        "https://www.sec.gov/Archives/edgar/data/1144879/0001493152-26-054002.txt",
        "0001493152-26-054002",
        "8-K",
        "2026-11-24",
        "yes",
        "yes",
        "yes",
        (
            "The lease provides for approximately $5.4 billion in base-term "
            "contracted revenue"
        ),
        (
            "Applied Digital's 8-K: an 18-year lease with an unnamed "
            "hyperscaler for 150 MW, announced November 23, 2026."
        ),
    ),
    "amazon-anthropic-investment-2024-11": (
        "differs",
        (
            "https://www.sec.gov/Archives/edgar/data/1018724/000101872425000004/"
            "amzn-20241231.htm"
        ),
        "0001018724-25-000004",
        "10-K",
        "2025-02-07",
        "yes",
        "yes",
        "no",
        (
            "In Q4 2024, we entered into an agreement and invested $1.3 billion in "
            "a third convertible note, and will invest an additional $2.7 billion "
            "by Q4 2025."
        ),
        (
            "The amounts add up to the list's $4 billion. The filing dates the "
            "agreement only to a quarter, so a date within 30 days of the list's "
            "cannot be shown."
        ),
    ),
    "meta-coreweave-expansion-2026-04": (
        "agrees",
        "https://www.sec.gov/Archives/edgar/data/1769628/0001769628-26-000154.txt",
        "0001769628-26-000154",
        "8-K",
        "2026-04-09",
        "yes",
        "yes",
        "yes",
        ("Meta has initially committed to pay the Company approximately $21 billion"),
        "CoreWeave's 8-K of the list's date.",
    ),
    "dell-ai-backlog-fq3-fy2027": (
        "agrees",
        "https://www.sec.gov/Archives/edgar/data/1571996/0001571996-26-000050.txt",
        "0001571996-26-000050",
        "8-K",
        "2026-11-24",
        "yes",
        "yes",
        "yes",
        (
            "We ended the quarter with a record $132.3 billion AI backlog after "
            "booking $60.2 billion of orders"
        ),
        ("Dell's earnings 8-K of the list's date. The list too names no customer."),
    ),
    "iren-nvidia-cloud-2026-05": (
        "agrees",
        "https://www.sec.gov/Archives/edgar/data/1878848/0001878848-26-000025.txt",
        "0001878848-26-000025",
        "8-K",
        "2026-05-08",
        "yes",
        "yes",
        "yes",
        "$3.4bn AI Cloud contract with NVIDIA",
        "IREN's earnings 8-K; the press release in it is dated May 7, 2026.",
    ),
    "apld-contracted-backlog-fy2026": (
        "differs",
        "https://www.sec.gov/Archives/edgar/data/1144879/0001144879-26-000044.txt",
        "0001144879-26-000044",
        "8-K",
        "2026-07-27",
        "yes",
        "no",
        "yes",
        ("representing approximately $36 billion in total contracted lease revenue"),
        (
            "Applied Digital's earnings 8-K of the list's date gives $36 billion. "
            "The $41 billion of the list first appears in the 8-K of "
            "November 24, 2026, four months later."
        ),
    ),
    "anthropic-aws-commitment-2026-04": (
        "agrees",
        ANTHROPIC_PROSPECTUS,
        "0001628280-26-074944",
        "424B4",
        "2026-11-19",
        "yes",
        "yes",
        "yes",
        (
            "In April 2026, we entered into an agreement with Amazon, pursuant to "
            "which we committed to spend an aggregate of at least $110.0 billion"
        ),
        (
            "The list's own source. Every day of April 2026 lies within 30 days "
            "of the list's date, April 20."
        ),
    ),
    "aligned-acquisition": (
        "no filing found",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        (
            "BlackRock's 10-Qs and 8-Ks in the window do not name Aligned or an "
            "amount. Its earnings 8-K of October 14, 2026 says only that the AI "
            "Infrastructure Partnership made its first deployment. The other "
            "parties do not file with the SEC."
        ),
    ),
    "anthropic-azure-commitment-2025-11": (
        "agrees",
        ANTHROPIC_PROSPECTUS,
        "0001628280-26-074944",
        "424B4",
        "2026-11-19",
        "yes",
        "yes",
        "yes",
        (
            "In November 2025, we entered into an agreement with Microsoft, which "
            "was subsequently amended between February and November 2026, "
            "pursuant to which we committed to spend an aggregate of at least "
            "$47.2 billion"
        ),
        (
            "The list's own source. Every day of November 2025 lies within "
            "30 days of the list's date, November 18."
        ),
    ),
    "openai-oracle-stargate-2025-09": (
        "no filing found",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        (
            "Oracle's filings in the window (earnings 8-K, two 10-Qs and others) "
            "speak of large unnamed contracts but do not name OpenAI or "
            "$300 billion. OpenAI files nothing. Package 001 searched the same "
            "filings."
        ),
    ),
    "sharonai-cloud-agreement-2026-08": (
        "agrees",
        "https://www.sec.gov/Archives/edgar/data/2068385/0001493152-26-035925.txt",
        "0001493152-26-035925",
        "8-K",
        "2026-08-04",
        "yes",
        "yes",
        "yes",
        "US$373m Five-Year AI Cloud Service Agreement",
        (
            "Sharon AI's 8-K of the list's date. The customer is unnamed there "
            "and in the list."
        ),
    ),
    "msft-nvda-anthropic-investment-2025-11": (
        "differs",
        (
            "https://www.sec.gov/Archives/edgar/data/1045810/000104581025000230/"
            "nvda-20251026.htm"
        ),
        "0001045810-25-000230",
        "10-Q",
        "2025-11-19",
        "no",
        "no",
        "yes",
        (
            "In November 2025, we entered into an agreement, subject to certain "
            "closing conditions, to invest up to $10 billion in Anthropic."
        ),
        (
            "Nvidia's part, up to $10 billion, stands in its 10-Q. Microsoft's "
            "part of the list's $15 billion stands in none of the filings read: "
            "Microsoft's 10-Q in the window names Anthropic only in a risk "
            "factor."
        ),
    ),
    "spacex-google-colossus2-2026-06": (
        "no filing found",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        (
            "SpaceX's prospectus and 10-Q and Alphabet's 10-Q and 8-Ks in the "
            "window do not name the agreement or $30 billion. Package 001 found "
            "only the title of a free writing prospectus that names a cloud "
            "service agreement with Google, a form the method does not search."
        ),
    ),
    "oracle-20b-atm": (
        "agrees",
        (
            "https://www.sec.gov/Archives/edgar/data/1341439/000119312526032654/"
            "d60756d424b5.htm"
        ),
        "0001193125-26-032654",
        "424B5",
        "2026-02-02",
        "yes",
        "yes",
        "yes",
        (
            "we are entering into an Equity Distribution Agreement with certain "
            "agents under which we may sell up to $20 billion of shares of our "
            "common stock"
        ),
        "Oracle's prospectus supplement of the list's date.",
    ),
}


def sampled_deals() -> list[str]:
    with SAMPLE_PATH.open(newline="") as file:
        return [row["deal"] for row in csv.DictReader(file)]


def check_rows() -> list[dict]:
    rows = []
    for order, deal in enumerate(sampled_deals(), start=1):
        values = FINDINGS[deal]
        rows.append(dict(zip(COLUMNS, [str(order), deal, *values], strict=True)))
    return rows


def main() -> int:
    deals = sampled_deals()
    if sorted(deals) != sorted(FINDINGS):
        print("The findings do not cover exactly the sampled deals.", file=sys.stderr)
        return 1
    with CHECKS_PATH.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(check_rows())
    print(f"Wrote {len(deals)} rows to {CHECKS_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
