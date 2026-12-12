"""The values a field can have, as docs/fields.md defines them.

The document is what Q decided. This file is the same list for programs. A
test compares the two, so that one cannot change without the other.
"""

import re

NOT_STATED = "not stated"
AN_INDIVIDUAL = "an individual"

WHO_PAYS = ("the filer", "the other party", "both", NOT_STATED)
KINDS = ("capacity", "hardware", "debt", "equity", "purchase", "other")
AMOUNT_NONE = "none"
AMOUNT_STATED = ("exact", "up to", AMOUNT_NONE)
STATUS_UNCLEAR = "unclear"
STATUSES = (
    "definitive",
    "not binding",
    "change to an earlier agreement",
    STATUS_UNCLEAR,
)
FURTHER = ("yes", "no")

# A number in full, such as 220000000 or 0.85
NUMBER = re.compile(r"\d+(\.\d+)?")
# "USD" and the like, or megawatts
UNIT = re.compile(r"[A-Z]{3}|MW")

MAX_QUOTE_WORDS = 30

# The five fields. Each has a quote and the document the quote is from.
FIELDS = ("other_party", "who_pays", "kind", "amount", "status")

# The values of a field that have no quote (docs/fields.md, "The quotes")
WITHOUT_QUOTE = {
    "other_party": (NOT_STATED,),
    "who_pays": (NOT_STATED,),
    "kind": (),
    "amount": (AMOUNT_NONE,),
    "status": (STATUS_UNCLEAR,),
}


def value_of(row: dict, field: str) -> str:
    """The value that decides whether the field has a quote."""
    return row["amount_stated"] if field == "amount" else row[field]


def value_problem(row: dict) -> str | None:
    """What is wrong with the values of a row, or None. Quotes are not looked at."""
    if not row["other_party"].strip():
        return "the other party is empty"
    if row["who_pays"] not in WHO_PAYS:
        return f"who pays: {row['who_pays']!r} is no value of the field"
    if row["kind"] not in KINDS:
        return f"the kind: {row['kind']!r} is no value of the field"
    if row["amount_stated"] not in AMOUNT_STATED:
        return f"the amount: {row['amount_stated']!r} is no value of the field"
    if row["amount_stated"] == AMOUNT_NONE:
        if row["amount"] or row["amount_unit"]:
            return 'the amount is "none" and has a number or a unit'
    else:
        if not NUMBER.fullmatch(row["amount"]):
            return f"the amount: {row['amount']!r} is no number in full"
        if not UNIT.fullmatch(row["amount_unit"]):
            return f"the amount: {row['amount_unit']!r} is no unit"
    if row["status"] not in STATUSES:
        return f"the status: {row['status']!r} is no value of the field"
    if row["further_agreements"] not in FURTHER:
        return f"further agreements: {row['further_agreements']!r} is no value"
    return None
