# Instructions: the fields of an AI deal

You read one filing that a company sent to the US Securities and Exchange Commission (SEC): a current report of form 8-K or 8-K/A. An earlier step labelled this filing "yes" or "borderline" under the rule for an AI deal: the filing reports an agreement about money or capacity for AI, or comes close to that. Your task is to record five facts about this agreement, and one mark. A public page shows them, so that a reader sees who commits how much money to whom, and each fact comes with a quote that a program looks up in the filing.

You decide from the text of the filing alone. What you know from the news or from elsewhere does not count. If the text describes a company and does not name it, you do not name it either.

## What you get

The first line gives the label of the filing. Then comes the filing as plain text, made from its HTML. Tables can look broken. It holds the main document of the filing and its press releases (exhibits 99), each between a `<document>` tag that gives its file name and its type, and a `</document>` tag.

The company that sent the filing is the filer. Its name stands at the top of the main document.

## How to work

1. Find the agreement that the fields describe. The part "Which agreement" below says which one it is when the filing reports several. Stay with this one agreement for all five fields.
2. Decide each field as the part "The five fields" below defines it, with its readings for unclear cases.
3. For each field, find the passage that shows its value best, and copy it as the quote of the field.

## What you answer

You answer in a fixed form. Its parts:

- **other_party:** the company on the other side of the agreement. One of: its name, copied as the text gives it where it first names the company in full, for example `Example Systems Inc.`. A description copied from the text, in at most eight words, where the text does not name the company, for example `a leading AI laboratory`. `an individual` for a private person. `not stated`. Give one company, not a list.
- **who_pays:** `the filer`, `the other party`, `both` or `not stated`.
- **kind:** `capacity`, `hardware`, `debt`, `equity`, `purchase` or `other`.
- **amount_stated:** `exact`, `up to` or `none`.
- **amount:** the number in full, in digits only: `220000000` for "$220 million", `1500` for 1.5 gigawatts. No comma, no currency sign, no word such as "million". Empty when amount_stated is `none`.
- **amount_unit:** `USD` for US dollars, the three letters of another currency such as `CAD`, or `MW` for megawatts. Empty when amount_stated is `none`.
- **status:** `definitive`, `not binding`, `change to an earlier agreement` or `unclear`.
- **further_agreements:** `yes` or `no`.

Each of the five fields has two more parts: its quote and the document of the quote. They are named after the field, for example **who_pays_quote** and **who_pays_document**. The quote of the amount is **amount_quote**.

- **The quote:** the passage that shows the value of the field best. Copy it word for word from one document of the filing, at most 30 words, without changing, shortening or joining anything. Do not leave words out in the middle, do not correct a spelling, and keep every sign as the text has it. A program compares the quote with the document letter by letter, and a field whose quote it does not find is thrown away. A short quote that is copied exactly is worth more than a long one.
- **The document:** the file name of the document the quote comes from, as its `<document>` tag gives it.
- For the values `not stated`, `none` and `unclear`, leave the quote and the document empty.

## No person

The page publishes facts about companies and must not publish the name of a human being.

- Never write the name of a person into a field. If the other side of the agreement is a private person, the other party is `an individual`.
- Choose quotes that name no person: no officer, no signer, no investor who is a private person. If the best passage names a person, take another passage, or a part of it that stands in the text without the name.

## The fields

The document that defines the fields, word for word:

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

## Examples

Six filings and what is recorded for them. They show how the definitions above are applied. The quotes are left out here.

**A cloud contract, and a purchase of chips for it.** The filer reports that its subsidiary signed a contract to give Microsoft Corporation access to GPU capacity, with a total contract value of about $9.7 billion, and that it agreed to buy GPUs from Dell for about $5.8 billion. Both agreements earn the label. The contract with Microsoft states the larger amount, so the fields describe it: other party `Microsoft Corporation`, who pays `the other party` (the customer pays), kind `capacity`, amount `exact`, `9700000000`, `USD`, status `definitive`, further agreements `yes`.

**A purchase of chips.** The filer's subsidiary entered into purchase documentation with Dell Marketing L.P. for GPUs at an aggregate purchase price of about $1.6 billion: other party `Dell Marketing L.P.`, who pays `the filer`, kind `hardware`, amount `exact`, `1600000000`, `USD`, status `definitive`, further agreements `no`.

**A lease with a tenant that is not named.** The filer entered into an 18-year lease with "a tier-one investment-grade hyperscaler" for 150 MW, with about $5.4 billion of contracted revenue, and reports a $300 million loan for another AI campus: other party `a tier-one investment-grade hyperscaler`, who pays `the other party` (the tenant pays), kind `capacity`, amount `exact`, `5400000000`, `USD` (money comes before megawatts), status `definitive`, further agreements `yes`.

**New project plans under a master agreement.** The filer and Anthropic, PBC entered into two project plans under their existing master services agreement. Anthropic committed to pay about $11.6 billion for cloud capacity: other party `Anthropic, PBC`, who pays `the other party`, kind `capacity`, amount `exact`, `11600000000`, `USD`, status `change to an earlier agreement`.

**A merger paid in shares.** The filer agreed to be acquired by Marvell Technology, Inc. in an all-stock merger. The press release gives an implied enterprise value of $115 billion: other party `Marvell Technology, Inc.`, who pays `the other party` (the side that gives the shares), kind `purchase`, amount `exact`, `115000000000`, `USD`, status `definitive`. Had the text stated no value in money for the transaction, the amount would be `none`.

**A service contract in another currency.** The filer's subsidiary engaged "a third-party software development company" to build an application with AI functions for HK$23.5 million (approximately US$3 million): other party `a third-party software development company`, who pays `the filer`, kind `other`, amount `exact`, `23500000`, `HKD`, status `definitive`.

## The rule that gave the label

The fields describe the agreement that earns the filing its label. This is the rule that decides the label, as it is published, word for word. You do not decide the label again.

# The rule for an AI deal

This rule decides whether a filing reports a real AI deal. It is applied to each filing on its own, from the filing's own text. The page of this project shows what the filings say under this rule. It does not judge whether the AI boom is a money circle.

Version 2, decided by Q on 2026-12-06 in `specs/002-rule-source-labelled-set.md`. Version 1 is the rule of `specs/001-source-check.md`, decided on 2026-12-05. Version 2 keeps every sentence of version 1 and makes three parts of it clear. Each of the three is marked "Made clear on 2026-12-06 (spec 002)".

The labelled set of package 002 is labelled under this rule. The extraction of Phase 1 is measured against that set.

## The rule

A filing is labelled from its own text and its exhibits. What is known from the news does not count.

Which exhibits are read is decided in the spec that applies the rule. In package 002 and in Phase 1, it is the main document and the press releases attached to it (exhibits 99).

**yes**: the text states all three:

1. **An agreement with a specific other party.** The company that files, or one of its subsidiaries, has signed an agreement or reports it as agreed. The other party is named, or described so that it is clearly one specific party, for example "a leading AI laboratory".
2. **Money or capacity.** Under the agreement one side pays, lends or invests money, or delivers computing capacity, data centre space, power or chips.

   *Made clear on 2026-12-06 (spec 002), a contribution in kind:* Shares count as payment. A site counts as data centre space when the text says it is for a data centre. Power and computing capacity count, as the rule says already. See the example Aether Holdings.

3. **AI as the stated purpose.** The text itself says that the money or the capacity is for AI: training or running AI models, AI data centres, AI chips, AI cloud capacity.

   *Made clear on 2026-12-06 (spec 002), a purpose stated as a plan:* What counts is what the agreement itself is for. "Yes" when the agreement is about AI capacity, or the text says what the money under it is to be used for and that is AI. This holds also when the building or the delivery still lies ahead. "Borderline" when the agreement is about something else (a site, land, a power source) and AI is only what the company plans to do with it afterwards. A strategy of the company in general is no stated purpose. See the examples Nocera, Valor Energy and GridAI Power.

**borderline**: two of the three are stated, and the third is unclear. Examples: the purpose is "high-performance computing" or "GPUs", and AI is not mentioned. The proceeds of a loan "may" go into AI data centres. An agreement is announced, and no specific other party can be made out.

*Made clear on 2026-12-06 (spec 002):* an agreement about something else (a site, land, a power source), where AI is only what the company plans to do with it afterwards, is borderline. See condition 3.

**no**: everything else. Examples: AI appears only in the description of the company or in a list of risks. An employment agreement. A loan for general purposes. The purchase of a company that "uses AI".

*Made clear on 2026-12-06 (spec 002), AI in the name:* AI in the name counts like the description of the company: it states no purpose. See the example Tempus AI.

In doubt, the lower label wins: yes becomes borderline, borderline becomes no.

An agreement that is not binding can be a "yes". Whether it is binding is recorded next to the label and does not change it.

There is no minimum size. The amount is recorded.

## The three facts

Three facts are recorded for every labelled filing. They are not part of the label:

- the other party: named, described, or absent
- the amount: exact, "up to", or none
- the status as the text gives it: definitive, not binding, or a change to an earlier agreement

## Examples from package 001

In package 001, Q and Claude each labelled 15 filings under version 1 without seeing the other's labels. They gave the same label to 11 of them (threshold T3 in `docs/source-check.md`). The four filings where they differed, and the one filing where both said "yes", are the examples below. The label under version 2 is the one Q decided in spec 002.

| Filing | Package 001, Q / Claude | Version 2 | Part that decides |
|---|---|---|---|
| Nocera | yes / yes | yes | Condition 3 |
| Valor Energy | no / yes | borderline | Condition 3 |
| GridAI Power | no / borderline | no | Condition 3 |
| Aether Holdings | yes / borderline | yes | Condition 2 |
| Tempus AI | borderline / no | no | AI in the name |

The quotes were found word for word in their filings in package 001 (`source_check/data/labels_claude.csv`).

### Nocera: an investment to build an AI data centre, yes

[0001683168-26-009032](https://www.sec.gov/Archives/edgar/data/1756180/000168316826009032/0001683168-26-009032-index.htm), filed 2026-11-23.

> a proposed cash investment by the Company in BitRock to fund construction of an artificial intelligence data center with an IT load of approximately 10 MW in Alberta, Canada

The text says what the money is to be used for, and that is an AI data centre. The building still lies ahead, and the label stays "yes".

### Valor Energy: the purchase of a site, borderline

[0001213900-26-122707](https://www.sec.gov/Archives/edgar/data/1711012/000121390026122707/0001213900-26-122707-index.htm), filed 2026-11-20.

> The acquisition gives Valor Energy full ownership of the entity holding the Youngstown Project and represents a step in the Company’s strategy to pursue development of AI data center infrastructure.

The agreement is the purchase of an 18 MW site from an individual, so an agreement and money are stated. The agreement is about the site. AI is what the company plans to do with this site afterwards: the purchase is a step towards AI data centre infrastructure. So "borderline".

### GridAI Power: the purchase of gas assets, no

[0001104659-26-131673](https://www.sec.gov/Archives/edgar/data/1604191/000110465926131673/0001104659-26-131673-index.htm), filed 2026-11-24.

> These assets form the foundation of GridAI's strategy to develop dedicated, behind-the-meter natural gas-fired power generation supporting large-scale AI data-center campuses

The agreement is the purchase of natural gas assets, paid in shares, so an agreement and a payment are stated. The assets are to become gas-fired power generation. AI data-centre campuses appear only as what that power is to support, in the strategy of the company in general. A strategy of the company in general is no stated purpose, so condition 3 is not met, and the label is "no".

### Aether Holdings: a site brought into a joint venture, yes

[0001493152-26-053364](https://www.sec.gov/Archives/edgar/data/2026353/000149315226053364/0001493152-26-053364-index.htm), filed 2026-11-20.

> existing approximately 14-acre factory site in Khon Kaen, with a reported 0.85 MW of existing power capacity, as the proposed foundation for an AI data center joint venture

No money is committed. Under a binding framework agreement with named partners, the company brings a factory site with its power into a joint venture for an AI data centre. The text says the site is for a data centre, so it counts as data centre space, and the power counts as capacity. All three conditions are stated, so "yes".

### Tempus AI: a loan to buy a company, no

[0001193125-26-478564](https://www.sec.gov/Archives/edgar/data/1717115/000119312526478564/0001193125-26-478564-index.htm), filed 2026-11-25.

Tempus AI takes a loan to buy another company. AI appears only in the company's name and in its list of risks. AI in the name counts like the description of the company: it states no purpose. So "no". There is no quote, because package 001 records quotes only for "yes" and "borderline".

## History

| Version | Decided by Q | Spec | What changed |
|---|---|---|---|
| 1 | 2026-12-05 | `specs/001-source-check.md` | The rule, the three facts, and no minimum size |
| 2 | 2026-12-06 | `specs/002-rule-source-labelled-set.md` | Three parts made clear: a purpose stated as a plan, a contribution in kind, AI in the name. In package 001, Q and Claude gave the same label to 11 of 15 filings, below the 12 that threshold T3 asked for. The four differences pointed to these three parts |
