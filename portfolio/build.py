"""Builds the published start page from the committed files (spec 024).

Usage:
    python -m portfolio.build page/site/index.html

The workflow "Page" writes it over page/site/index.html in what it publishes,
never in the repository. The data and the 3D explorer come from the story page,
page/site/index.html and page/site/story.js, so these files must stay. The
labels, quotes and matched filings come from the tables in data/.

The page carries a Content Security Policy: it runs only its own scripts, each
named by its checksum, and connects to no address.
"""

import base64
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

from portfolio.explorer import adapt

HERE = Path(__file__).resolve().parent
SITE = HERE.parent / "page/site"
# A script or a style block of a page: its attributes and what stands in it
BLOCK = r"<{tag}([^>]*)>(.*?)</{tag}>"


def rows(table):
    with (HERE.parent / "data" / f"{table}.csv").open(encoding="utf-8") as file:
        return {r["accession"]: r for r in csv.DictReader(file)}


def encode(raw):
    return base64.b64encode(raw).decode()


def checksums(html, tag):
    """The checksum of every script or style block, as a policy names it. The
    blocks of data hold JSON, which no browser runs."""
    return " ".join(
        "'sha256-" + encode(hashlib.sha256(text.encode()).digest()) + "'"
        for kind, text in re.findall(BLOCK.format(tag=tag), html, re.DOTALL)
        if "application/json" not in kind
    )


def policy(page, explorer):
    """What the start page may run and load. The explorer stands in a frame of
    the page and is held to the same policy, so its blocks are named too. The
    bars take their width from the attribute "style", which alone needs
    'unsafe-inline'."""
    return (
        "default-src 'none'; "
        f"script-src {checksums(page, 'script')} {checksums(explorer, 'script')}; "
        f"style-src {checksums(page, 'style')} {checksums(explorer, 'style')}; "
        "style-src-attr 'unsafe-inline'; font-src data:; "
        "base-uri https://qmalikgh.github.io; form-action 'none'"
    )


def build():
    source = (SITE / "index.html").read_text()
    story = json.loads(source.split('id="story-data">')[1].split("</script>")[0])
    answers, fields = rows("answers"), rows("fields")
    deals = [d for d in story["list"] if d["g"] in ("inv", "ord")]
    for d in deals:
        if d["from"] == "filing":
            key = d["src"].split("/")[-1][:20]
            d["label"] = answers[key]["label"]
            d["quote"] = fields[key]["amount_quote"]
    data = {k: story[k] for k in ("asof", "news", "proof", "sources")}
    data["deals"] = deals
    filings = rows("filings")
    candidates = []
    for key, answer in answers.items():
        if answer["quote_check"] != "found" or answer["label"] not in (
            "yes",
            "borderline",
        ):
            continue
        row = filings[key]
        path = f"{int(row['cik'])}/{key.replace('-', '')}/{key}-index.htm"
        candidates.append(
            {
                "company": row["company"],
                "day": row["day"],
                "form": row["form"],
                "label": answer["label"],
                "quote": answer["quote"],
                "src": "https://www.sec.gov/Archives/edgar/data/" + path,
            }
        )
    data["filings"] = sorted(candidates, key=lambda x: x["day"], reverse=True)
    data["matched"] = len(candidates)
    data["example"] = fields["0001493152-26-055021"]["who_pays_quote"]
    font = "data:font/woff2;base64," + encode(
        (SITE / "fonts/inter-latin.woff2").read_bytes()
    )
    # Bundle the existing map in a separate document, embedded below the intro.
    source = re.sub('<meta http-equiv="Content-Security-Policy"[^>]+>', "", source)
    source = source.replace("fonts/inter-latin.woff2", font)
    source = source.replace(
        "<head>",
        '<head><base href="https://qmalikgh.github.io/ai-money-wire/" target="_blank">',
    )
    source = source.replace(
        '<link rel="icon" href="icon.svg" type="image/svg+xml">', ""
    )
    script = (SITE / "story.js").read_text()
    source, script = adapt(source, script)
    source = source.replace(
        '<script src="story.js"></script>',
        "<script>"
        + script
        + """</script><script>document.querySelector('[data-go-to="8"]').click()</script>""",
    )
    page = (HERE / "template.html").read_text()
    for tag, value in {
        "STYLE": (HERE / "style.css").read_text().replace("FONT_URL", font),
        "SCRIPT": (HERE / "app.js").read_text(),
        "MAP": encode(source.encode()),
        "LICENSE": (SITE / "fonts/OFL.txt").read_text(),
        "DATA": json.dumps(data).replace("<", r"\u003c"),
    }.items():
        page = page.replace("{{" + tag + "}}", value)
    return page.replace("{{POLICY}}", policy(page, source))


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(build())
