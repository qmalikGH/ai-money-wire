# The floors of the AI stack

The rule that puts each company of the data on one floor of the AI stack (spec 015, "The floors"). The page "Stack" of the report, the start page, shows who pays whom from floor to floor, and each floor with its companies. Claude places every company under this rule, by hand, with one sentence why (spec 015, "Who places a company on its floor"). The placements are the table `company_floors` in the database, copied to `data/company_floors.csv`.

## The seven floors

From top to bottom:

| Floor | Key | Who stands on it |
|---|---|---|
| Money | `money` | Banks, funds and investors: companies whose business is money. They lend, invest, underwrite or trade |
| Models & software | `models` | Who builds AI models or software, and buys the computing to run it |
| Cloud & computing | `cloud` | Who rents out computing: servers with chips, by the hour or by contract |
| Data centres | `data-centres` | Who builds, owns or runs the buildings that hold the servers, and leases their space and capacity |
| Chips & hardware | `chips` | Who makes chips, servers, networking or storage equipment |
| Power & land | `power` | Who makes or sells electricity and energy, or owns the land and property on which the rest stands |
| Outside the AI stack | `outside` | Whose business is elsewhere, such as aviation, paper, shipping, biotechnology, publishing or a state |

A company of the daily run that Claude has not placed yet stands under "Not placed yet", until Claude places it.

## What puts a company on its floor

A company stands on the floor of the business it does in its deals. Where it has several, it stands on the floor of the one that brings it the most revenue (spec 015).

What that means for each kind of deal:

1. **What a company sells in a deal is its business there.** A company that rents out computing to Anthropic stands on "Cloud & computing", one that leases data centre capacity on "Data centres", one that sells chips on "Chips & hardware". So SpaceX stands on "Cloud & computing", because in its deals it rents out computing.
2. **Paying is no business.** Buying, investing, lending, selling its own shares or taking a loan is not the business a company does. A company that only pays or raises money in its deals stands on the floor of its own business, the one whose money it pays with. Life360 buys computing from Amazon to run its app, so it stands on "Models & software". Nvidia invests in OpenAI with the money of its chips, so it stands on "Chips & hardware". A bank, a fund or an investor does the business of money, so it stands on "Money".
3. **Several floors.** Where a company sells things of several floors in its deals, or where its deals and its own business point to different floors, the one that brings it the most revenue decides. Meta owns a data centre in a joint venture, but its apps bring it most of its revenue, so it stands on "Models & software".
4. **Where the data say little.** A company's own business comes from its filings in the data, from its name in the records of the SEC, or from what is publicly known about it. Where none of these tells it, the company stands on the floor of what it pays for or works on in its deal, and its sentence says so. These placements are listed below.
5. **No floor fits.** A company whose business no floor holds, such as aviation, paper or a ministry, stands on "Outside the AI stack". Data for training models counts as "Models & software" where preparing it is the company's business, as for Nexscient. A publisher that licenses its content for training, as Wiley does, stands outside, because publishing is its business.

The industry codes of the SEC do not decide: they know no AI, and Microsoft stands there as "prepackaged software". The model is not asked.

## Placed on little information

For these companies, the data do not show their own business, and they stand on the floor of what they pay for or work on in their deal (point 4):

- Digital Prizm: orders a software platform from Apimeds Pharmaceuticals
- Empery Digital: invests in a company that buys a property with Hunt Properties
- GeoX Intelligence: sells services to clients that VCI Global brings it
- Nature's Miracle Holding: invests in the project company of an AI data centre in Alberta
- Next Technology Holding: raises money, among others, for research on AI
- PMA Graphene Technology: buys a maker of AI models and cloud platforms for safety monitoring
- Toppoint Holdings: buys the developer of an AI operating system for businesses

## How the placement is checked

`page.check` checks that every key of the table `companies` has a row in `company_floors`, with one of the seven floors and one sentence why, and that no row names a key the table `companies` does not hold. The sentences are Claude's reading and can be wrong: each one can be read and questioned in `data/company_floors.csv`.
