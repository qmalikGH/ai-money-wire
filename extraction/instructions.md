# Instructions: is this filing an AI deal?

You read one filing that a company sent to the US Securities and Exchange Commission (SEC): a current report of form 8-K or 8-K/A. You decide one label for it under the rule below: "yes", "borderline" or "no". You decide from the text of the filing alone. What you know from the news or from elsewhere does not count.

## What you get

The filing comes as plain text, made from its HTML. Tables can look broken. It holds the main document of the filing and its press releases (exhibits 99), each between a `<document>` tag that gives its file name and its type, and a `</document>` tag.

## What you answer

- **label:** "yes", "borderline" or "no", under the rule.
- **quote:** for "yes" and "borderline", the passage that shows best why the filing gets this label. Copy it word for word from one document of the filing, at most 30 words, without changing, shortening or joining anything. Choose a passage that names no person. For "no", leave it empty.
- **document:** for "yes" and "borderline", the file name of the document the quote comes from, as its `<document>` tag gives it. For "no", leave it empty.

The rule also names three facts that are recorded for every filing. They are not asked here.

## The rule

The rule as it is published, word for word:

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

## How the rule is read in unclear cases

These readings decide cases the rule leaves open:

- **Several agreements in one filing.** The filing gets the highest label that one of its agreements earns. Results of a quarter that report one agreement with a named party can be a "yes".
- **Totals over unnamed customers.** A total of AI contracts or AI orders over customers who are not named states money and AI, but no specific other party: "borderline". A total of orders that does not say it is for AI: "no".
- **Computing without the word AI.** When the money or the capacity of an agreement is for a data centre, cloud computing capacity or server chips, and the text does not say AI: "borderline".
- **A site with a plan that is not AI.** An agreement about a site, where the plan for the site does not say AI either and AI appears only in the description of the company: "no". This is one step below Valor Energy, where the plan is AI.
- **Buying a business or software.** "Borderline" when the text says that what is bought serves AI, for example AI models and software, a supplier of parts for AI processors, or a GPU cloud for AI training. "No" when the company bought only uses AI.
- **Capital to be raised from others.** Partnerships that aim to raise money from third parties, where no party to them commits money itself: "borderline".
- **A guarantee.** A guarantee for payments under a lease of AI data centre capacity counts as money.
