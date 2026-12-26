# The seats of the companies

The rule that gives each company of the data its seat and puts the seat on the map (spec 015, "In scope", 8). On the map of the start page, the report, each company stands at its seat. Until 2026-12-14 the start screen of spec 015 drew each floor of the AI stack as a map of the world (`docs/floors.md`). The seats are the table `company_seats` in the database, copied to `data/company_seats.csv`.

## Where a seat comes from

A seat is the city of a company's head office.

- **A company with the SEC's number** (a key `cik-…`): its business address in the SEC's JSON service, `https://data.sec.gov/submissions/CIK##########.json`, one request per company, through the project's client for the SEC and under its rules (`CLAUDE.md`, "Talking to the SEC"). The table keeps the city, the code and name of the state or country, and the postcode, as the SEC writes them. It keeps nothing else of the answer: no street and no phone number. Since 2026-12-26 a city with a digit in it is left empty, because it holds a postcode or a part of a street. Such a company outside the United States is not on the map until Claude names its place in `listed_as`. A row of the SEC says "SEC", and Claude does not overrule it. `python -m deals.seats fetch` fetches the seats of the companies that have none yet.
- **A company without it** (a key `name-…`), such as OpenAI, a fund or a foreign firm: Claude gives the seat by hand, with one sentence why. Such a row says "Claude". `python -m deals.seats place FILE` writes them.

Claude gave the 47 seats of 2026-12-14 from what is publicly known about each company and checked them with a web search on the same day. The search changed four of them: Lambda stands in San Jose, Crusoe in Denver, Aligned Data Centers in Plano and Reflection AI in Brooklyn.

A company that has no row yet is not on the map, and its detail says so. This is the case for a new company of the daily run until its seat is fetched or Claude gives it, and for a company whose head office Claude could not find.

## From a seat to a point

Three public lists turn a seat into a point on the map. Reduced copies of them are committed in `page/geo/`, written by `python -m page.places make FOLDER` from the downloaded files. The page loads nothing from another address.

| File | What it holds | Source |
|---|---|---|
| `page/geo/zip_points.csv` | The inner point of each ZIP Code Tabulation Area of the United States, about 33,800 | The Census Bureau's Gazetteer file of 2024, `2024_Gaz_zcta_national.txt` |
| `page/geo/places.csv` | 7,342 populated places of the world, the largest first | Natural Earth 5.1.2, `ne_10m_populated_places_simple.geojson` |
| `page/geo/land.json` | The coast lines of the land, without Antarctica | Natural Earth 5.1.2, `ne_110m_land.geojson` |

The files of the Census Bureau are works of the United States government, and Natural Earth puts its data in the public domain. Every latitude and longitude is rounded to 0.01 degree, about a kilometre, which the map cannot show.

`point_of()` in `page/places.py` takes the first of these that finds a point:

1. Where the row names a place of the lists in the column `listed_as`, that place.
2. In the United States, the postcode: the inner point of its ZIP area. A postcode that is no ZIP area, such as one of a post office box, takes the mean of the areas with the same first three digits.
3. Elsewhere, and in the United States without a postcode: the place of Natural Earth with the city's name in the seat's country, the largest if there are several.
4. Otherwise no point: the company is not on the map, until Claude names a place of the lists in `listed_as`, with one sentence why.

Where the lists do not hold the city of the SEC, such as Herzliya, Kasukabe or Schiphol Airport, Claude names the nearest place of the lists in `listed_as`. The row still says "SEC", because the address is the SEC's, and the panel of the company says where on the map it stands.

On the map, a dot stands at the point of its seat. Where several companies of one floor share a city, the one with the most deals takes the point and the others the nearest free places around it, so a crowd of New York or San Francisco spreads around its city.

## What a seat is not

A seat is the address of the head office, nothing more.

- **It is not where the money of a deal lands.** A data centre, a factory or a power plant usually stands elsewhere, often in another state or country. The map shows who the parties are and where they sit, not where they build.
- **It is not where a company is registered.** Many companies are incorporated in Delaware or the Cayman Islands and run from somewhere else. The SEC's business address is where the company says it does business.
- **It is not checked against the filings.** The SEC's address is the company's own statement to the SEC. Claude's seats rest on public sources, named in their sentence where it matters.

## The daily run

After it has put the rows of a day into deals, the daily run fetches the seat of each new company with the SEC's number: at most 20 requests a run, and none after a refusal of the SEC in the same run. A new company without the SEC's number is not on the map until Claude gives its seat, as it stands under "Not placed yet" until Claude places it.

## Without a seat on 2026-12-14

For these 17 companies, Claude found no public source that names the city of the head office with confidence:

- Absea Biotechnology
- AI Infrastructure Partnership
- BitRock Ltd.: only its province, Alberta, is known
- Chinese Top Asset Management Holdings Limited
- Easton Global Holdings Limited: only its registered office in the British Virgin Islands is known
- Firebolt: its sources name Tel Aviv-Yafo and Palo Alto
- Hunt Properties, Inc.
- Lanchuang Holdings Limited
- Lia Invest, LLC
- Project LightShift, Inc.: only that it is a corporation of Florida is known
- Quick Capital, LLC
- REBOOT Health AI, Inc.: only that it is a corporation of Delaware is known
- Sharon AI: its sources do not agree
- SmartCore Holdings Limited
- Starmet Ventures Inc.
- Tillman Digital Gateway
- Volta Infra

## How the seats are checked

- `python -m page.check`, line "015-13 the seats": every row keeps the rule (`problems_of()` in `deals/seats.py`), the detail of each company on the start page names its seat and where it comes from, or says that it is not on the map. A company without a row fails nothing, so that a new company does not stop the daily run. The line says how many companies with the SEC's number have no seat yet: criterion 13 of spec 015 holds when it says 0.
- `tests/test_seats.py`: the lists, the chain of `point_of()`, the reading of the SEC's answer, the fetch with its limit and its stop at a refusal, and the seats of the repository.
- `tests/test_dashboard.py`: every point lies on the map, a company without a point is not on it, and the detail of each company names its seat and where it comes from.
