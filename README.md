# AI Money Wire

A pipeline that reads the filings companies must send to the U.S. Securities and Exchange Commission (SEC), asks a language model which of them report a deal of the AI boom, checks every quote word for word, and publishes each entry with a link to its source.

**The page:** <https://qmalikgh.github.io/ai-money-wire/>

The page shows what the filings say. It does not judge whether the AI boom is a money circle.

## What it does

Four steps. A workflow on GitHub starts them twice a day, and each run looks back seven days ([`docs/schedule.md`](docs/schedule.md)):

1. **Collect** (`collector/`). A program reads the SEC's daily index and lists every filing of the forms 8-K, 6-K and 10-Q of that day, with their amendments, and checks that each one can be fetched. A company files an 8-K when something important happens, for example when it signs a large agreement. A company from abroad files a 6-K instead, and a 10-Q is the report of a quarter. Of a 10-Q, and of a very long 6-K, a filter keeps only the paragraphs that may report a deal ([`docs/sources.md`](docs/sources.md)).
2. **Read** (`extraction/`). A language model, Claude Haiku 5.5, reads each filing and labels it "yes", "borderline" or "no" under a written rule: [`docs/ai-deal-rule.md`](docs/ai-deal-rule.md). For "yes" and "borderline" it copies a short quote from the filing that shows why. For these rows a second model, Claude Sonnet 5.5, records five fields of the deal: the other party, who pays, the kind of deal, the amount and the status, each with its own quote ([`docs/fields.md`](docs/fields.md)).
3. **Check** (`extraction/`, `page/check.py`). A program checks that each quote stands word for word in the document it names. A quote that does not is not shown. Before a quote is stored, the model is asked whether it names a person, and a quote that does is left out. Other check programs recompute every number on the page from the data.
4. **Publish** (`page/`, `portfolio/`, `deals/`). The start page ([`portfolio/`](portfolio/)) shows who orders from whom, a map with the companies at their head offices, rankings of buyers, suppliers and financing, what would be left without the largest buyers, the newest deals, and how the project works. It is one file with its data, scripts and font inside, and its policy lets it connect to no address. It is built when the site is published, from the tables in `data/` and from the story page, the start page until 2026-12-19, which is no longer shown itself. The story page says in an intro what the project does, tells in six chapters who pays for the AI boom, and shows in a seventh where the dollars come from and how the filings are read and checked. In the chapters every company is a tower of coloured blocks in a small city, one storey is 20 billion dollars, and the same towers line up into rankings of investments, orders and payers ([`DESIGN.md`](DESIGN.md), [`docs/design.md`](docs/design.md)). Its script draws it in the visitor's browser from the data in the page, with no library and its own font. The page "All deals" is a report on five pages that filter each other: a map of the world from OpenStreetMap with the companies at their head offices ([`docs/map.md`](docs/map.md)), which companies receive and pay the most stated dollars, who pays whom from one floor of the AI stack to another, all deals in a table, and what the data is and is not. Each deal opens with its quotes and its link to the filing at the SEC or to the public list it comes from. Its script draws the report in the visitor's browser from the data in the page, with the map library MapLibre; the map file and the library are files of the site, so the browser asks no other server and sends nothing. A page of its own shows all filings: the deals in them, filings that report the same deal under it, each with its checked quote and a link to the filing, one name for each company ([`docs/deals.md`](docs/deals.md)), the counts per filing day, and how the model did in the measurement. A page "Earlier deals" shows the deals from before 2026-12-01 as two public lists record them (`earlier/`). Those rows have no quote from a filing; a sample of them was checked against the filings.

The data of the runs lies in a PostgreSQL database at Supabase, in Frankfurt. Each run writes a copy of every table into [`data/`](data/), one CSV file each, and commits it with the page, so every number on the page can be recomputed from this repository ([`docs/database.md`](docs/database.md)).

The full text of a filing is never stored here, only short quotes. The data holds facts about companies, not about people.

## What was measured, and what was not

Before the model labelled new filings, it was measured on a set of filings with reference labels. A program writes each number from the data files in this repository, so anyone can recompute it.

- [`docs/source-check.md`](docs/source-check.md): the first look at the source, and how much of a public list of large AI deals it reports
- [`docs/labelled-set.md`](docs/labelled-set.md): the set of filings with reference labels
- [`docs/extraction.md`](docs/extraction.md): the model against the reference, and what a month costs
- [`docs/fresh-sample.md`](docs/fresh-sample.md): the model against a person, on a sample of the filings the page shows
- [`docs/schedule.md`](docs/schedule.md): the daily run, the check for names in quotes, and whether GitHub starts the runs on time
- [`docs/fields-and-quality.md`](docs/fields-and-quality.md): how often each field is right, a second model's check of the reference, and whether the run missed deals
- [`docs/earlier.md`](docs/earlier.md): the deals from before the page starts, taken from two public lists, and how a sample of them agrees with the filings
- [`docs/sources.md`](docs/sources.md): the forms 6-K and 10-Q, the filter that shortens them, what they cost and what the model finds in them
- [`docs/deals.md`](docs/deals.md): which filings report the same deal, one name for each company, and Claude's reading of the merges

Each of the eight has a section "Not measured". The most important limits:

- The reference labels were not given by a person. Claude gave them, under the same rule, in the sessions that built this project. So the measurement says how well the smaller model follows Claude's reading of the rule. Afterwards a person labelled a sample of the filings of 2026-12-01 to 12-04 without seeing the model's answers. The page shows that label next to the model's in each row. The rows of later days say "not checked": no person reads them before they are published.
- The measurement covers one month of filings. Most of its "yes" are large deals that were in the news. It says little about small deals.

[`docs/roadmap.md`](docs/roadmap.md) says where the project stands and what comes next. [`docs/walkthrough.md`](docs/walkthrough.md) follows one filing from the SEC to the page, in seven short stops.

## How it is built

Claude Code writes the specs, the code and the tests. The owner decides and reviews, as [`CLAUDE.md`](CLAUDE.md) says. Every change starts from a spec in [`specs/`](specs/README.md), except the design of the page, which the owner decides from previews.

## Run the tests

They need Python 3.13 or newer. They send no request to the SEC, none to the model and none to the database.

```
python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
.venv/bin/pytest
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

The programs that fetch filings or ask the model need a contact string for the SEC and a key for the model, and the programs of the daily run the address and a key of the database. [`.env.example`](.env.example) says how to set them.

## Licence

The code, the data and the documents of this project are under the MIT licence: [`LICENSE`](LICENSE).

Some sources are not ours. [`source_check/data/ledger.csv`](source_check/data/ledger.csv) is a copy of the AI Compute Deal Ledger by Regards of Wallstreet, read on 2026-12-05 from <https://www.regardsofwallstreet.com/data/ai-deals.csv>. Its first lines say what the copy leaves out. The ledger is under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and so is what the other files in `source_check/data/` take from it.

[`earlier/data/`](earlier/data/) holds a newer copy of the ledger, read on 2026-12-13, and a copy of the deals of the AI data center buildout and funding tracker by Carbon Neutral Data Center, read the same day from <https://carbonneutraldatacenter.com/tracker/deals.csv>. Both are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and so is what the other files in `earlier/data/` and the page "Earlier deals" take from them. The first lines of each copy say what it leaves out.

The map of the report is not ours either ([`docs/map.md`](docs/map.md)). [`page/site/map/world.pmtiles`](page/site/map/) holds data from OpenStreetMap, © OpenStreetMap contributors, under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/), cut from the basemap of Protomaps; [`page/site/map/NOTICE.txt`](page/site/map/NOTICE.txt) says so beside it, and [`page/site/map/ODbL-1.0.txt`](page/site/map/ODbL-1.0.txt) holds the licence. The letters of its names, in [`page/site/map/fonts/`](page/site/map/fonts/), are Noto Sans under the SIL Open Font License 1.1. The map library in [`page/site/vendor/`](page/site/vendor/), MapLibre GL JS and pmtiles, is under the BSD 3-clause licence, and fflate inside pmtiles under the MIT licence, each with its licence file beside it. The font of the start page, Inter, in [`page/site/fonts/`](page/site/fonts/), is under the SIL Open Font License 1.1. The countries of the map in Explore, [`page/geo/countries.json`](page/geo/countries.json), are world-atlas 2.0.2 by Mike Bostock from the public-domain data of Natural Earth, under the ISC licence beside it. [`page/vendor.csv`](page/vendor.csv) lists the files of the map, the library and the font with their source, version, licence and checksum.

The filings are public documents of the SEC.
