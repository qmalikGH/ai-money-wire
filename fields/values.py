"""The values a field can have, as docs/fields.md defines them.

The document is what Q decided. This file is the same list for programs. A
test compares the two, so that one cannot change without the other.
"""

import re
from decimal import Decimal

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


def field_problem(row: dict, field: str) -> str | None:
    """What is wrong with the value of one field, or None. Quotes are not looked at."""
    if field == "other_party":
        if not row["other_party"].strip():
            return "the other party is empty"
    elif field == "who_pays":
        if row["who_pays"] not in WHO_PAYS:
            return f"who pays: {row['who_pays']!r} is no value of the field"
    elif field == "kind":
        if row["kind"] not in KINDS:
            return f"the kind: {row['kind']!r} is no value of the field"
    elif field == "amount":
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
    elif row["status"] not in STATUSES:
        return f"the status: {row['status']!r} is no value of the field"
    return None


def value_problem(row: dict) -> str | None:
    """What is wrong with the values of a row, or None. Quotes are not looked at."""
    for field in FIELDS:
        problem = field_problem(row, field)
        if problem:
            return problem
    if row["further_agreements"] not in FURTHER:
        return f"further agreements: {row['further_agreements']!r} is no value"
    return None


# Is a field right (spec 009, T13)

# The columns that hold the value of each field
VALUE_COLUMNS = {
    "other_party": ("other_party",),
    "who_pays": ("who_pays",),
    "kind": ("kind",),
    "amount": ("amount_stated", "amount", "amount_unit"),
    "status": ("status",),
}

# The reference may list more than one spelling of a name, divided like this
BETWEEN_SPELLINGS = " | "

# Words that are left out before two names are compared: articles, and the
# words for the legal form of a company
LEFT_OUT = frozenset(
    [
        "a",
        "an",
        "the",
        "inc",
        "incorporated",
        "corp",
        "corporation",
        "co",
        "company",
        "llc",
        "lp",
        "llp",
        "ltd",
        "limited",
        "plc",
        "pbc",
        "pte",
        "sa",
        "ag",
        "nv",
        "gmbh",
    ]
)


def plain_name(name: str) -> str:
    """A name in lower case, without punctuation and without the words of LEFT_OUT.

    "Dell Marketing L.P." and "dell marketing lp" both give "dell marketing".
    """
    # "L.P." becomes "lp", every other sign becomes a space
    words = re.sub(r"[^\w]+", " ", name.lower().replace(".", "")).split()
    return " ".join(word for word in words if word not in LEFT_OUT)


def same_party(name: str, reference: str) -> bool:
    """True if the name is one of the spellings that the reference lists."""
    spellings = {plain_name(one) for one in reference.split(BETWEEN_SPELLINGS)}
    return bool(name.strip()) and plain_name(name) in spellings


def agrees(field: str, answer: dict, reference: dict) -> bool:
    """True if the answer's value of the field is the reference's value.

    An empty value agrees with nothing: the answer failed, or the value was
    not stored because its quote did not pass a check.
    """
    if field == "other_party":
        return same_party(answer["other_party"], reference["other_party"])
    if field == "amount":
        if answer["amount_stated"] != reference["amount_stated"]:
            return False
        if answer["amount_unit"] != reference["amount_unit"]:
            return False
        if not reference["amount"]:
            return not answer["amount"]
        # "220000000" and "220000000.0" are the same number
        return bool(answer["amount"]) and Decimal(answer["amount"]) == Decimal(
            reference["amount"]
        )
    return bool(answer[field]) and answer[field] == reference[field]
