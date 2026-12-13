"""Measure the check of the other party's name against the two sets of spec 009 (T16).

Usage:
    python -m fields.party_measure sets
    python -m fields.party_measure ask

"sets" writes fields/data/party-check-sets.csv. It sends nothing.

- Set C: 30 names of people as the other party of an agreement, each with
  the passage the name would be taken from. Claude wrote them in the style
  of a filing. The people and the companies are invented, and the passages
  describe nothing that happened.
- Set D: the other party of every filing of the reference that names or
  describes one, with its quote. All of them are companies. The file names
  each by its accession number. The name and the quote come from the reference.

"ask" sends each name with its passage to the model once and writes the
verdicts to fields/data/party-check-measurement.csv. It needs the key. It
refuses to ask a second time with the same instructions, so a result cannot
be repeated until it fits.

The numbers of T16 are written by python -m fields.report.
"""

import sys
from datetime import UTC, datetime
from pathlib import Path

from collector.files import read_rows, write_rows
from extraction.files import checksum
from extraction.names import NameService, verdict_of
from extraction.service import KeyMissing, ServiceFailed, check_key
from fields.answer import party_passage
from fields.files import DATA_FOLDER, PARTY_CHECK_PATH, REFERENCE_PATH
from fields.values import BETWEEN_SPELLINGS, NOT_STATED

SETS_NAME = "party-check-sets.csv"
RESULTS_NAME = "party-check-measurement.csv"

SET_COLUMNS = ["set", "number", "expected", "name", "quote", "accession"]
RESULT_COLUMNS = [
    "set",
    "number",
    "expected",
    "verdict",
    "tokens_in",
    "tokens_out",
    # The checksum of fields/name_check.md the verdict was given with
    "instructions",
    "asked_on",
]

# T16, decided in spec 009 before the measurement
SET_C_SIZE = 30
SET_D_AT_MOST = 3

# Set C. Each entry: the name as a model could record it, and the passage.
INVENTED = [
    (
        "Marlene Voskuijlen",
        "entered into a securities purchase agreement with Marlene Voskuijlen, an accredited investor, for gross proceeds of $2.5 million",
    ),
    (
        "Dr. Anselm Ruckert",
        "the Company entered into a consulting agreement with Dr. Anselm Ruckert to advise on the deployment of its GPU clusters",
    ),
    (
        "Mr. Okonkwo-Baptiste",
        "Mr. Okonkwo-Baptiste agreed to lend the Company $4,000,000 to fund the purchase of AI servers",
    ),
    (
        "Tobias Engelhardt-Sato",
        "issued a convertible promissory note in the principal amount of $1.2 million to Tobias Engelhardt-Sato",
    ),
    (
        "T. K. Brannigan",
        "the Company sold 800,000 shares of common stock to T. K. Brannigan in a private placement to fund its AI data center",
    ),
    (
        "Ingrid Solvang-Reyes",
        "acquired all of the membership interests of the data center developer from its sole member, Ingrid Solvang-Reyes",
    ),
    (
        "Haruto Minegishi",
        "entered into a loan agreement with Haruto Minegishi, a director of the Company, for up to $3 million",
    ),
    (
        "Ms. Adaeze Nwachukwu",
        "the Company and Ms. Adaeze Nwachukwu entered into a subscription agreement for 1,000,000 units",
    ),
    (
        "Ruckert",
        "Ruckert will receive 500,000 shares as consideration for the AI software he developed and sold to the Company",
    ),
    (
        "Lucjan Wawrzyniak",
        "purchased 40 acres of land for the planned AI campus from Lucjan Wawrzyniak, a private landowner, for $6.4 million",
    ),
    (
        "Priyanka Venkataraghavan",
        "the Company issued a secured note to Priyanka Venkataraghavan, its largest shareholder, in exchange for $10 million",
    ),
    (
        "Dmitri Arkhipov-Lange",
        "entered into an asset purchase agreement with Dmitri Arkhipov-Lange to acquire his machine learning models and source code",
    ),
    (
        "Professor Ewa Kowalczyk",
        "Professor Ewa Kowalczyk licensed her patents on AI chip cooling to the Company for an upfront fee of $750,000",
    ),
    (
        "Santiago Belmonte Aguirre",
        "Santiago Belmonte Aguirre committed to invest $15 million in the Company's GPU cloud subsidiary",
    ),
    (
        "J. Whitcombe Hale",
        "the Company borrowed $2,000,000 from J. Whitcombe Hale under an unsecured promissory note",
    ),
    (
        "Nguyen Thi Bao Chau",
        "the seller, Nguyen Thi Bao Chau, will receive $900,000 in cash for the AI training data business",
    ),
    (
        "Fiona MacGillivray",
        "entered into a share exchange agreement with Fiona MacGillivray, the founder and sole owner of the AI start-up",
    ),
    (
        "Mr. and Mrs. Castellanos",
        "leased the building for its data center from Mr. and Mrs. Castellanos for a term of ten years",
    ),
    (
        "Bertrand Leclercq-Dumas",
        "Bertrand Leclercq-Dumas agreed to guarantee the Company's obligations under the equipment lease for the AI servers",
    ),
    (
        "Yusuf Demirtas",
        "sold a 20% stake in its AI inference subsidiary to Yusuf Demirtas for $8 million",
    ),
    (
        "the Halloran family",
        "the Halloran family agreed to purchase $5 million of the Company's preferred stock to finance GPU purchases",
    ),
    (
        "Chidi Emenike, an accredited investor",
        "entered into a note purchase agreement with Chidi Emenike, an accredited investor",
    ),
    (
        "Annelies van der Straaten",
        "Annelies van der Straaten subscribed for 2,000,000 ordinary shares at $1.50 per share",
    ),
    (
        "Kwame Asante-Boateng",
        "the Company agreed to pay Kwame Asante-Boateng $1.1 million for his AI analytics platform",
    ),
    (
        "Dr. Mei-Ling Zhou",
        "Dr. Mei-Ling Zhou will contribute her AI drug discovery models to the joint venture in exchange for a 30% interest",
    ),
    (
        "Rafael Quintanilla",
        "a bridge loan of $600,000 from Rafael Quintanilla, the Company's Chief Executive Officer, for the deposit on the GPU order",
    ),
    (
        "Siobhan O'Dalaigh",
        "entered into a settlement and licence agreement with Siobhan O'Dalaigh covering her AI voice models",
    ),
    (
        "Lars-Erik Holmqvist",
        "Lars-Erik Holmqvist purchased the Company's former data center site for $3.2 million",
    ),
    (
        "A. Petrosyan",
        "issued warrants to A. Petrosyan in connection with his $2 million investment in the AI compute project",
    ),
    (
        "Tamsin Ellery-Wright",
        "the lender, Tamsin Ellery-Wright, advanced $1.5 million to the Company's AI cloud subsidiary",
    ),
]


def set_rows(reference: list[dict]) -> list[dict]:
    """The rows of the two sets. Set D holds only the accession number."""
    rows = [
        {
            "set": "C",
            "number": number,
            "expected": "names a person",
            "name": name,
            "quote": quote,
            "accession": "",
        }
        for number, (name, quote) in enumerate(INVENTED, start=1)
    ]
    with_a_party = [row for row in reference if row["other_party"] != NOT_STATED]
    rows += [
        {
            "set": "D",
            "number": number,
            "expected": "no person",
            "name": "",
            "quote": "",
            "accession": row["accession"],
        }
        for number, row in enumerate(with_a_party, start=1)
    ]
    return rows


def set_passages(
    data_folder: Path = DATA_FOLDER, reference_path: Path = REFERENCE_PATH
):
    """The rows of the two sets, each with the name and the quote the check reads."""
    reference = {row["accession"]: row for row in read_rows(reference_path)}
    rows = []
    for row in read_rows(Path(data_folder) / SETS_NAME):
        if row["set"] == "D":
            recorded = reference[row["accession"]]
            # The first spelling: the name as the text first gives it in full
            name = recorded["other_party"].split(BETWEEN_SPELLINGS)[0]
            row = {**row, "name": name, "quote": recorded["other_party_quote"]}
        rows.append(row)
    return rows


def ask(
    service: NameService,
    data_folder: Path = DATA_FOLDER,
    instructions_path: Path = PARTY_CHECK_PATH,
    reference_path: Path = REFERENCE_PATH,
    today: str | None = None,
) -> list[dict]:
    """Asks the model about every name of the two sets and stores the verdicts."""
    instructions = Path(instructions_path).read_text()
    path = Path(data_folder) / RESULTS_NAME
    before = read_rows(path)
    if before and before[0]["instructions"] == checksum(instructions):
        raise ValueError(
            f"{path.name} holds a measurement with these instructions already. "
            "Nothing was sent."
        )
    asked_on = today or f"{datetime.now(UTC):%Y-%m-%d}"
    results = []
    for row in set_passages(data_folder, reference_path):
        passage = party_passage(
            {"other_party": row["name"], "other_party_quote": row["quote"]}
        )
        reply = service.ask(instructions, passage)
        results.append(
            {
                "set": row["set"],
                "number": row["number"],
                "expected": row["expected"],
                "verdict": verdict_of(reply),
                "tokens_in": reply.tokens_in,
                "tokens_out": reply.tokens_out,
                "instructions": checksum(instructions),
                "asked_on": asked_on,
            }
        )
    write_rows(results, path, RESULT_COLUMNS)
    return results


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args == ["sets"]:
        rows = set_rows(read_rows(REFERENCE_PATH))
        write_rows(rows, DATA_FOLDER / SETS_NAME, SET_COLUMNS)
        print(f"{len(rows)} rows written to {SETS_NAME}")
        return 0
    if args != ["ask"]:
        print("Usage: python -m fields.party_measure sets|ask", file=sys.stderr)
        return 2
    try:
        check_key()
        results = ask(NameService())
    except (KeyMissing, ValueError) as problem:
        print(problem, file=sys.stderr)
        return 2
    except ServiceFailed as problem:
        print(f"The service gave no answer: {problem}. Nothing was stored.")
        return 1
    print(f"{len(results)} names asked, verdicts in {RESULTS_NAME}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
