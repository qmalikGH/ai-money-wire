# The fields of a deal

This document says what is recorded about a filing that the rule in `docs/ai-deal-rule.md` labels "yes" or "borderline": five fields and one mark. Like the label, each field comes from the filing's own text. What is known from the news does not count.

Version 1, decided by Q on 2026-12-12 in `specs/009-fields-and-their-quality.md`. The reference of package 009 is recorded under this document, and the model is asked under it.

The rule names three facts that are recorded next to the label: the other party, the amount and the status. The fields below are those three, and two more. The rule and the label do not change.

## Which agreement

The fields describe one agreement of the filing: the one that earns the filing its label.

If several agreements earn that label, the fields describe the one with the largest amount of money that the text states. If none of them states money, the one with the largest capacity. If none states either, the one the text reports first.

A filing with the label "borderline" may report no agreement with one specific party, for example a total of AI orders over customers who are not named. Then the fields describe what the label rests on, and the other party is "not stated".

## The filer

The company that sent the filing to the SEC is the filer. Its name and its number come from the SEC's index, not from the text. An agreement that a subsidiary of the filer signed counts as the filer's.

## The five fields

### The other party

The company on the other side of the agreement.

| Value | When |
|---|---|
| A name | The text names the company. The name is copied as the text gives it where it first names the company in full, without a short form that the text defines for it, such as (the "Lender") |
| A description | The text only describes the company, for example "a leading AI laboratory". The description is copied from the text, in at most eight words |
| "an individual" | The other side is a private person. The name of a person is never recorded |
| "not stated" | No specific other party can be made out |

How unclear cases are read:

- **Several companies on the other side.** The one the text names first.
- **Banks and agents.** An underwriter, a placement agent, a trustee or an administrative agent is not the other party. In a loan, the other party is the lender that the text names first. When notes or shares are sold to buyers who are not named, the other party is "not stated".
- **A subsidiary of the filer** is never the other party.
- **A purchase of a company.** The seller, if the text names it. Otherwise the company that is bought. In a merger, the company on the other side of the merger.

### Who pays

Which side commits money under the agreement: the side that pays, lends, invests or guarantees it.

| Value | When |
|---|---|
| "the filer" | The filer or its subsidiary pays, lends, invests or guarantees |
| "the other party" | The other side does. This holds also when the other party is "not stated", for example customers who are not named and pay the filer |
| "both" | Each side commits money, for example both pay into a joint venture |
| "not stated" | No side commits money, or the text does not say which |

How unclear cases are read:

- **A purchase, a lease, a supply contract.** The buyer, the tenant or the customer pays.
- **A loan, notes, a credit line.** The lender pays. That the borrower pays it back later does not count.
- **Shares given as payment.** The side that gives the shares pays, as the rule counts shares as payment.
- **A guarantee.** The side that guarantees pays.
- **A contribution in kind**, such as a site or power brought into a joint venture, is no money. If nothing else is committed, the value is "not stated".

### The kind of deal

What the money or the capacity of the agreement is for.

| Value | What it covers |
|---|---|
| "capacity" | Computing capacity, cloud services, data centre space or power: sold, leased or hosted |
| "hardware" | Chips, servers or other equipment: bought or supplied |
| "debt" | A loan, notes, a credit line, or a guarantee |
| "equity" | Shares, a stake, an investment in a company, a joint venture |
| "purchase" | The purchase of a business, a site, land or other assets, also by a merger |
| "other" | Everything else, for example a licence or a service contract |

How unclear cases are read:

- **Parts of several kinds.** The kind of the part that the recorded amount belongs to. If no amount is recorded, the kind that comes first in the table above.
- **A guarantee for payments under a lease** is "debt". The lease itself is "capacity".
- **A site brought into a joint venture** is "equity".

### The amount

The total that is committed under the agreement, as the text gives it. It has three parts.

| Part | Values |
|---|---|
| How it is stated | "exact", "up to" or "none" |
| The number | In full, without a word such as "million": 220000000 for "$220 million". Empty for "none" |
| The unit | "USD" for US dollars. The three letters of another currency, such as "CAD". "MW" for megawatts, only where the text gives no money. Empty for "none" |

How unclear cases are read:

- **"exact"** also when the text says "approximately", "about", "more than" or "at least". The number is the one the text gives.
- **"up to"** when the text gives a maximum: "up to", "as much as", "not to exceed". For a range, the upper end is recorded as "up to".
- **Money comes before capacity.** If the text gives both, the money is recorded. Capacity is recorded in megawatts: 1 gigawatt is 1000.
- **Several numbers.** The total of the agreement, not a first part of it. A number per year is recorded as it stands and is not multiplied.
- **A number of shares** is no amount. Shares count only with a value in money that the text states. A value that the text states for the whole transaction counts too, such as an enterprise value, or the valuation of the company that is bought.
- **Another currency.** The amount is recorded in the currency of the agreement. A conversion into US dollars that the text adds is not recorded.
- **"none"** when the text gives neither money nor capacity for the agreement.

### The status

How firm the agreement is, as the text gives it.

| Value | When |
|---|---|
| "definitive" | The text reports the agreement as signed, entered into, executed or closed |
| "not binding" | A letter of intent, a memorandum of understanding, a term sheet, an agreement in principle, or the text calls it non-binding or proposed |
| "change to an earlier agreement" | An amendment, an extension or an expansion of an agreement the same parties had before. This value comes before "definitive" |
| "unclear" | The text announces the agreement and does not say whether it is signed, or no single agreement can be made out |

How unclear cases are read:

- **An order under a master agreement.** A new order form, a project plan or an addendum under a master agreement that the same parties had before is a "change to an earlier agreement".

## The mark: further agreements

"yes" when the filing reports at least one more agreement that would earn "yes" or "borderline" on its own. Otherwise "no". The mark has no quote. It shows which filings the package "Deals and company names" has to take apart.

## The quotes

Each field has its own quote: the passage that shows its value best.

- It is copied word for word from one document of the filing, at most 30 words, without changing, shortening or joining anything.
- It names no person.
- The same passage may serve several fields.
- The values "not stated", "none" and "unclear" have no quote.
- For "an individual", the quote is a passage that shows that the other side is a private person, without the name. If there is none, the field is not recorded.

A program checks that each quote stands word for word in the document it names, where only the kind and the number of spaces and line breaks may differ. A value whose quote is not found is not stored.

## History

| Version | Decided by Q | Spec | What changed |
|---|---|---|---|
| 1 | 2026-12-12 | `specs/009-fields-and-their-quality.md` | The five fields, the mark, and how unclear cases are read |

Four readings were added on 2026-12-12 while Claude recorded the reference, before any model was asked: a purchase of a company, a value for the whole transaction, another currency, and an order under a master agreement. Each came up in a filing of the set for writing the instructions. No reading was added because of a filing of the test set.
