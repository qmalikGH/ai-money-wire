"""The lines of page.check for spec 013: the tiles, the map, the newest and the
largest deals, and the steps of an entry.

Each number is counted here once more from the tables of the database, as the
spec and its "Decisions needed" say it, and not with the code of page.map or
page.overview. So a mistake in the build shows here.
"""

import re
from datetime import date
from decimal import Decimal

from page.corrections import corrected

PAGE_STARTS = "2026-12-01"

# Spec 013, "Which deals the map shows" and "The colours of the kinds"
MAP_COMPANIES = 12
BLUE, ORANGE, SLATE, GREY = "#1D4ED8", "#B4480E", "#475569", "#9AA1AD"
# The amount of a grey arrow is written darker, so that it can be read
GREY_TEXT = "#5B6270"
COLOUR_OF_KIND = {
    "equity": BLUE,
    "debt": BLUE,
    "compute_equity": BLUE,
    "project_finance": BLUE,
    "backstop_guarantee": BLUE,
    "capacity": ORANGE,
    "cloud_services": ORANGE,
    "capacity_lease": ORANGE,
    "build_contract": ORANGE,
    "hardware": SLATE,
    "chip_purchase": SLATE,
}
FINAL = {"definitive", "change to an earlier agreement", "binding", "confirmed"}
# Spec 013, items 5 and 6 of "In scope"
NEWEST = 7
LARGEST = 8


def result(problems: list[str], detail: str) -> tuple[bool, str]:
    return not problems, detail if not problems else detail + ". " + "; ".join(problems)


def dollars(amount: Decimal) -> str:
    """An amount as the page writes it short: $300B, $14.2B, $450M.

    An amount that rounds to 1000 of a unit is written as 1 of the next one.
    """
    units = ((10**9, "B"), (10**6, "M"), (10**3, "K"))
    for place, (size, letter) in enumerate(units):
        if amount >= size:
            number = amount / size
            text = f"{number:.0f}" if number >= 100 else f"{number:.1f}"
            if text == "1000" and place > 0:
                return "$1" + units[place - 1][1]
            return "$" + text.removesuffix(".0") + letter
    return f"${amount:,.0f}"


def plain(value: str) -> str:
    """A value of a list in plain words, as the page writes it."""
    return value.replace("_", " ")


def amount_text(deal: dict) -> str:
    """The amount of a deal as the title of an arrow writes it."""
    if deal["amount"] is None:
        return "no amount stated"
    start = "up to " if deal["up_to"] else ""
    if deal["unit"] != "USD" and deal["usd"] is not None:
        return start + with_dollars_in_front(deal)
    return f"{start}{deal['amount']:,} {deal['unit']}"


# Spec 025: an amount in another currency, converted here once more


def exchange_rates(store) -> dict[tuple[str, str], Decimal]:
    """The dollars for one unit of a currency on a filing day."""
    return {
        (row["day"], row["currency"]): Decimal(row["dollars_per_euro"])
        / Decimal(row["per_euro"])
        for row in store.rows("exchange_rates")
    }


def dollars_of(amount: Decimal | None, unit: str, day: str, rates: dict):
    """An amount in whole dollars, or None where there is no rate for it."""
    if unit == "USD":
        return amount
    rate = rates.get((day, unit))
    if amount is None or rate is None:
        return None
    return (amount * rate).quantize(Decimal(1))


def said(amount: Decimal) -> str:
    """A number with "trillion", "billion" or "million" where it is that large."""
    for zeros, word in ((12, "trillion"), (9, "billion"), (6, "million")):
        if amount >= 10**zeros:
            number = f"{amount.scaleb(-zeros):,.2f}"
            return re.sub(r"\.?0+$", "", number) + " " + word
    return f"{amount:,}"


def with_dollars_in_front(deal: dict) -> str:
    """ "≈ $10 billion (13.4 trillion KRW)", the dollars in three digits."""
    rounded = Decimal(f"{deal['usd']:.2e}").quantize(Decimal(1))
    return f"≈ ${said(rounded)} ({said(deal['amount'])} {deal['unit']})"


def rates_hold(store) -> tuple[bool, str]:
    """Spec 025, criterion 3: each rate is of the filing day or of the last
    days before it, never of a later one. An amount without a rate fails
    nothing: the page shows it in its own currency, and the next run asks
    again."""
    problems = []
    for row in store.rows("exchange_rates"):
        name = f"{row['currency']} of {row['day']}"
        age = date.fromisoformat(row["day"]) - date.fromisoformat(row["rate_day"])
        if not 0 <= age.days <= 7:
            problems.append(f"{name} has the rate of {row['rate_day']}")
        if min(Decimal(row["per_euro"]), Decimal(row["dollars_per_euro"])) <= 0:
            problems.append(f"{name} has no rate above 0")
    stored = exchange_rates(store)
    in_deals = {row["accession"]: row["day"] for row in store.rows("deal_filings")}
    needed = {
        (in_deals[row["accession"]], row["amount_unit"])
        for row in corrected(store.rows("fields"))
        if row["accession"] in in_deals
        and row["amount"]
        and row["amount_unit"] not in ("", "USD", "MW")
    }
    without = ", ".join(
        f"{unit} of {day}" for day, unit in sorted(needed - set(stored))
    )
    return result(
        problems,
        f"{len(stored)} rates for {len(needed)} filing days and currencies, "
        f"without a rate: {without or 'none'}",
    )


# The deals, as the tables give them


def filing_deals(stored: dict[str, dict], shown: dict[str, bool], store) -> list[dict]:
    """The deals in filings, each with the fields of its newest filing that has
    stored fields. A field the page does not show counts as not given."""
    filings: dict[str, list[dict]] = {}
    for row in store.rows("deal_filings"):
        filings.setdefault(row["deal"], []).append(row)
    rates = exchange_rates(store)
    deals = []
    for deal in store.rows("deals"):
        mine = sorted(filings[deal["deal"]], key=lambda r: (r["day"], r["accession"]))
        newest = [row for row in mine if row["accession"] in stored] or mine
        filing = newest[-1]
        fields = stored.get(filing["accession"], {})

        def get(name: str, field: str, fields=fields) -> str:
            return fields.get(name, "") if shown.get(field) else ""

        amount, unit, up_to = None, "", False
        if get("amount_stated", "amount") in ("exact", "up to") and get(
            "amount", "amount"
        ):
            amount = Decimal(get("amount", "amount"))
            unit = get("amount_unit", "amount")
            up_to = get("amount_stated", "amount") == "up to"
        who, other = get("who_pays", "who_pays"), filing["other_party"]
        sides = (None, None)
        if other and shown.get("other_party") and who == "the filer":
            sides = (filing["filer"], other)
        elif other and shown.get("other_party") and who == "the other party":
            sides = (other, filing["filer"])
        # A company that pays itself is no flow between two companies
        if sides[0] == sides[1]:
            sides = (None, None)
        deals.append(
            {
                "deal": deal["deal"],
                "companies": deal["companies"],
                "day": deal["first_day"],
                "kind": get("kind", "kind"),
                "status": get("status", "status"),
                "amount": amount,
                "unit": unit,
                "usd": dollars_of(amount, unit, filing["day"], rates),
                "up_to": up_to,
                "payer": sides[0],
                "receiver": sides[1],
                "href": f"#deal-{deal['deal']}",
                "listed": False,
            }
        )
    return deals


def listed_deals(store) -> list[dict]:
    """The earlier deals that are not superseded, each with who pays whom."""
    names = {}
    for row in store.rows("earlier_names"):
        names[row["value"]] = (
            []
            if row["names"] == "unnamed"
            else [n.strip() for n in row["names"].split(";")]
        )
    key_of = {row["name"]: row["key"] for row in store.rows("companies")}

    def first(value: str) -> str | None:
        keys = [key_of[name] for name in names.get(value, []) if name in key_of]
        return keys[0] if keys else None

    deals = []
    for deal in store.rows("earlier_deals"):
        if deal["status"] == "superseded":
            continue
        payer, receiver = first(deal["buyer"]), first(deal["provider"])
        if payer is None or receiver is None:
            payer = first(deal["financiers"])
            receiver = first(deal["provider"]) or first(deal["buyer"])
        if payer is None or receiver is None or payer == receiver:
            payer = receiver = None
        amount = Decimal(deal["amount_usd"]) if deal["amount_usd"] else None
        deals.append(
            {
                "deal": deal["deal"],
                "day": deal["announced"],
                "kind": deal["kind"],
                "status": deal["status"],
                "amount": amount,
                "unit": "USD" if amount is not None else "",
                "usd": amount,
                "up_to": False,
                "payer": payer,
                "receiver": receiver,
                "href": f"earlier.html#deal-{deal['deal']}",
                "listed": True,
            }
        )
    return deals


def in_dollars(deal: dict) -> Decimal:
    return Decimal(0) if deal["usd"] is None else deal["usd"]


def expected_map(deals: list[dict]) -> tuple[list[str], list[dict]]:
    """The 12 companies of the map, and its arrows as the page should draw them."""
    flows = [deal for deal in deals if deal["payer"] and deal["receiver"]]
    totals: dict[str, Decimal] = {}
    for flow in flows:
        for key in (flow["payer"], flow["receiver"]):
            totals[key] = totals.get(key, Decimal(0)) + in_dollars(flow)
    companies = sorted(totals, key=lambda key: (-totals[key], key))[:MAP_COMPANIES]
    pairs: dict[tuple, list[dict]] = {}
    for flow in flows:
        if flow["payer"] in companies and flow["receiver"] in companies:
            pairs.setdefault((flow["payer"], flow["receiver"]), []).append(flow)
    arrows = []
    for (payer, receiver), group in pairs.items():
        total = sum((in_dollars(deal) for deal in group), Decimal(0))
        biggest = max(group, key=lambda d: (in_dollars(d), d["day"], d["deal"]))
        others = [deal for deal in group if deal["amount"] is not None]
        if total:
            label = dollars(total)
        elif len(others) == 1:
            label = f"{others[0]['amount']:,} {others[0]['unit']}"
        else:
            label = ""
        stroke = COLOUR_OF_KIND.get(biggest["kind"].replace(" ", "_"), GREY)
        arrows.append(
            {
                "href": biggest["href"],
                "payer": payer,
                "receiver": receiver,
                "label": label,
                "stroke": stroke,
                # The amount is written in the colour of the line, darker for grey
                "fill": (GREY_TEXT if stroke == GREY else stroke) if label else None,
                "dashed": biggest["status"].replace("_", " ") not in FINAL,
                "lighter": all(deal["listed"] for deal in group),
                "deals": len(group),
                "group": sorted(group, key=lambda d: (d["day"], d["deal"])),
                "total": total,
                "biggest": biggest,
            }
        )
    return companies, arrows


def arrow_title(arrow: dict, names: dict[str, str]) -> str:
    """What the title of an arrow says: who pays whom, the amount and the days."""
    start = f"{names[arrow['payer']]} pays {names[arrow['receiver']]}: "
    group = arrow["group"]
    if len(group) == 1:
        deal = group[0]
        details = [
            amount_text(deal),
            deal["day"],
            plain(deal["kind"]),
            plain(deal["status"]),
        ]
        return start + ", ".join(detail for detail in details if detail)
    total = f"{arrow['total']:,} USD" if arrow["total"] else "no amount in dollars"
    return (
        f"{start}{len(group)} deals, {total} together, {group[0]['day']} to "
        f"{group[-1]['day']}. The link leads to the largest, of "
        f"{arrow['biggest']['day']}"
    )


# The lines of the check


def tiles_match(
    page, deals: list[dict], filings_read: int, rows: int, companies: list[dict]
) -> tuple[bool, str]:
    """Spec 013, item 3: the four tiles, each with its number from the tables.

    "companies" are the rows of the table companies.
    """
    keys = {row["key"] for row in companies}
    with_dollars = [deal for deal in deals if deal["usd"] is not None]
    total = sum((deal["usd"] for deal in with_dollars), Decimal(0))
    parts = [
        f"{len(deals):,} Deals in filings since {PAGE_STARTS}",
        f'From {rows:,} filings labelled "yes" or "borderline".',
        f"{dollars(total)} In dollars in these deals",
        f"{len(with_dollars)} of the {len(deals)} deals have an amount in dollars.",
        f"{filings_read:,} Filings read",
        f"{len(keys):,} Companies with one name on this site",
    ]
    missing = [repr(part) for part in parts if part not in page.text]
    return result(
        missing, f"{len(deals)} deals, {dollars(total)}, {len(keys)} companies"
    )


def map_matches(page, deals: list[dict], companies: list[dict]) -> tuple[bool, str]:
    """Spec 013, criteria 2 and 3: the companies and every arrow of the map.

    Each arrow on the page has the link, the amount, the colours, the line and
    the lightness that the rule gives it, and the title that the tables give
    it: who pays whom, the amount, the days and the number of deals.
    "companies" are the rows of the table companies.
    """
    names = {}
    for row in companies:
        names.setdefault(row["key"], row["shown"])
    for row in companies:
        if row["by"] == "Claude":
            names[row["key"]] = row["shown"]
    boxes, arrows = expected_map(deals)
    problems = []
    if sorted(page.boxes) != sorted(names[key] for key in boxes):
        problems.append(f"the boxes are {sorted(page.boxes)}")
    wanted = {
        (
            a["href"],
            a["label"],
            a["stroke"],
            a["fill"],
            a["stroke"],
            a["dashed"],
            a["lighter"],
            arrow_title(a, names),
        )
        for a in arrows
    }
    drawn = {
        (
            arrow["href"],
            arrow["text"].strip(),
            arrow["stroke"],
            arrow["fill"],
            arrow["head"],
            arrow["dashed"],
            arrow["opacity"] is not None,
            arrow["title"],
        )
        for arrow in page.arrows
    }
    if len(page.arrows) != len(arrows):
        problems.append(
            f"{len(page.arrows)} arrows on the page, {len(arrows)} by the rule"
        )
    problems += [f"missing {arrow}" for arrow in sorted(wanted - drawn, key=str)]
    problems += [
        f"not by the rule {arrow}" for arrow in sorted(drawn - wanted, key=str)
    ]
    count = sum(arrow["deals"] for arrow in arrows)
    from_filings = sum(not a["lighter"] for a in arrows)
    note = f"{count} deals in {len(arrows)} arrows."
    if note not in page.text:
        problems.append(f"the page lacks {note!r}")
    return result(
        problems,
        f"{len(boxes)} companies, {len(arrows)} arrows for {count} deals, "
        f"{from_filings} arrows with a deal from a filing",
    )


def section_links(html: str, name: str) -> list[str]:
    """The addresses of the links between a mark and the end of its card."""
    start = html.find(name)
    if start < 0:
        return []
    end = html.find("</section>", start)
    return re.findall(r'href="([^"]+)"', html[start:end])


def newest_match(page, html: str, deals: list[dict]) -> tuple[bool, str]:
    """Spec 013, item 5: the seven deals first filed last, with their day."""
    ordered = sorted(deals, key=lambda deal: deal["deal"])
    ordered.sort(key=lambda deal: deal["day"], reverse=True)
    wanted = ordered[:NEWEST]
    problems = []
    if section_links(html, "<h2>Newest deals</h2>") != [d["href"] for d in wanted]:
        problems.append("the deals or their order differ")
    problems += [
        f"the day of {deal['deal']}"
        for deal in wanted
        if f"First filed {deal['day']}{deal['companies']}" not in page.text
    ]
    if not wanted:
        return result(problems, "no deals")
    return result(problems, f"{len(wanted)} deals, the newest of {wanted[0]['day']}")


def largest_match(html: str, deals: list[dict]) -> tuple[bool, str]:
    """Spec 013, item 6: the eight deals with the most dollars, a filled bar for
    a final one, and the amount of each."""
    with_dollars = sorted(
        (deal for deal in deals if deal["usd"] is not None), key=lambda d: d["deal"]
    )
    with_dollars.sort(key=lambda deal: deal["usd"], reverse=True)
    wanted = with_dollars[:LARGEST]
    start = html.find("<h2>Largest deals in filings</h2>")
    part = html[start : html.find("</section>", start)]
    rows = re.findall(
        r'<a href="([^"]+)">.*?<span class="(bar [^"]*)".*?'
        r'<span class="bar-amount">([^<]+)</span>',
        part,
    )
    expected = [
        (
            deal["href"],
            deal["status"] in FINAL,
            ("up to " if deal["up_to"] else "")
            + ("" if deal["unit"] == "USD" else "≈ ")
            + dollars(deal["usd"]),
        )
        for deal in wanted
    ]
    found = [
        (href, "final" in classes.split(), amount) for href, classes, amount in rows
    ]
    problems = (
        [] if found == expected else [f"the page has {found}, the tables {expected}"]
    )
    if not expected:
        return result(problems, "no bars")
    return result(problems, f"{len(wanted)} bars, the largest {expected[0][2]}")


def steps_match(
    page, filings_read: int, rows: int, deals: int, fields_model: str = ""
) -> tuple[bool, str]:
    """Spec 013, item 8: the four steps, with the numbers of the page.

    "fields_model" is the model whose fields the page shows, as the numbers
    file of the fields names it, or "" before one is measured.
    """
    recorder = fields_model or "a model"
    parts = [
        (
            "Every filing day, the 8-Ks, 6-Ks and 10-Qs of the day are read from "
            f"the SEC's EDGAR system: {filings_read:,} filings so far."
        ),
        f"{rows:,} filings are labelled “yes” or “borderline”.",
        f"For each of them {recorder} records five fields",
        (
            "Filings that report the same deal are joined, and each company gets "
            f"one name: {deals:,} deals."
        ),
    ]
    missing = [repr(part) for part in parts if part not in page.text]
    return result(missing, f"{filings_read} filings, {rows} rows, {deals} deals")


def left_out(page) -> tuple[bool, str]:
    """Spec 013, "What is left out of the mock-up": none of it is on the page."""
    words = [
        "One loop on this map",
        "Sources disagree",
        "Where sources disagree",
        "checked by hand each month",
    ]
    found = [repr(word) for word in words if word.lower() in page.text.lower()]
    return result(found, f"{len(words)} parts of the mock-up left out")


def design_results(
    page,
    html: str,
    stored: dict,
    shown: dict[str, bool],
    filings_read: int,
    rows: int,
    store,
    fields_model: str = "",
) -> list[tuple[str, tuple[bool, str]]]:
    deals = filing_deals(stored, shown, store)
    companies = store.rows("companies")
    return [
        ("013-2 the tiles", tiles_match(page, deals, filings_read, rows, companies)),
        (
            "013-3 the map",
            map_matches(page, deals + listed_deals(store), companies),
        ),
        ("013-2 the newest deals", newest_match(page, html, deals)),
        ("013-2 the largest deals", largest_match(html, deals)),
        (
            "013-2 the steps of an entry",
            steps_match(page, filings_read, rows, len(deals), fields_model),
        ),
        ("013-1 what the mock-up has and the page leaves out", left_out(page)),
    ]
