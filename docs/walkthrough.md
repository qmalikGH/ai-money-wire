# Walkthrough: one filing from the SEC to the page

Seven stops along the main path of the project. Each stop names one place in the code, shows the line that one filing left in the data there, and ends with a question. The source check and the labelled set (packages 001 and 002), the check programs and the tests are not explained here.

The filing: the 8-K that Hut 8 Corp. filed on 2026-12-01, accession number `0001104659-26-133026`. It is a row of the page, and number 31 in the list Q labelled (`docs/fresh-sample.md`).

## 1. The rule

A filing is an AI deal, "yes", when its own text states three things: an agreement with a specific other party, money or capacity under it, and AI as the stated purpose. Two of the three with the third unclear is "borderline". Everything else is "no". Only the text of the filing counts, never the news. In doubt, the lower label wins.

Hut 8's press release states all three: a lease, 7.2 billion dollars, and an AI data centre for a developer of AI models. Q labelled it "borderline" on his first reading and "yes" after a second look:

```
fresh_sample/data/labels_q.csv
31,0001104659-26-133026,borderline,yes
```

**Where:** `docs/ai-deal-rule.md`, section "The rule"

**Question:** A company named "Tempus AI" reports a loan of 500 million dollars "for general corporate purposes". Which label, and why?

## 2. Collect

Once per filing day, the Collector asks the SEC for the index of that day: a list of every filing. It keeps the lines with the form 8-K or 8-K/A, fetches each of these filings, checks that it arrived whole, and writes one row per filing into the database (spec 014). The row holds facts about the filing, not its text. A day that is complete is not fetched again, so running the Collector twice changes nothing.

```
data/filings.csv
2026-12-01,0001104659-26-133026,8-K,1964789,Hut 8 Corp.,fetched,,8-K EX-99.1,17978,
```

From left to right: the day, the accession number, the form, the company's number at the SEC, the company, the status, an empty field for what went wrong, the documents that will be read (the main document and one press release), the length of their text in characters, and an empty field (spec 011).

**Where:** `collector/collect.py`, function `collect_day`

**Question:** Why does the repository hold this one line, and not the text of the filing?

## 3. Talking to the SEC

Every request to the SEC goes through one class, `SecClient`. Its function `fetch` first looks into the cache. Only if the file is not there does it send a request: with a contact string that says who is asking, and at least one second after the last request of any of our programs. It writes every request into the table `sec_requests`. If the SEC refuses a request (status 403 or 429), it waits ten minutes and goes on at half speed. After a second refusal it ends the run.

```
data/sec_requests.csv
collect-20261206T161852Z,2026-12-06T16:19:31.485+00:00,www.sec.gov,https://www.sec.gov/Archives/edgar/data/1964789/0001104659-26-133026.txt,200,235832
```

The run, the time, the host, the address, the status (200 means the file came) and the size. The contact string is stored nowhere.

**Where:** `source_check/sec_client.py`, function `fetch`

**Question:** The SEC allows ten requests per second. Why does this project send at most one?

## 4. Read

For each collected filing, the answer program puts the main document and the press releases together as plain text and sends them to the model, Claude Haiku 5.5, with the instructions in `extraction/instructions.md`. The instructions hold the rule word for word and the form of the answer: a label, a quote of at most 30 words, and the document the quote is from.

The function `read_answer` trusts nothing in that answer. Is it in the fixed form? Does a "yes" have a quote? Is the named document one that was sent? Does the quote stand word for word in it? Only then is the quote check "found":

```
data/answers.csv
0001104659-26-133026,haiku,3322049ecfccade7,answered,,yes,"Under the Transaction, Hut 8 will execute its first in-house AI data center build-out, leveraging existing energized, interconnected utility capacity.",tm2630922d1_ex99-1.htm,found,10322,420
```

**Where:** `extraction/answer.py`, function `read_answer`

**Question:** The model answers "yes" with a quote that is not in the filing word for word. What is stored, and does the filing get a row on the page?

## 5. Measure

Before it read December, the model labelled 332 filings that Claude had labelled before under the same rule. The function `thresholds` counts how the two compare: the model answered "yes" for 22 of the 25 filings Claude calls "yes", and for 0 of the 288 Claude calls "no". 49 of 51 quotes were found word for word. Hut 8's filing is one of the 332:

```
extraction/data/answers-measurement-set.csv
0001104659-26-133026,haiku,3322049ecfccade7,answered,,yes,"signed an 18-year, $7.2 billion lease (the “Agreement”) with a developer of frontier AI models (the “Tenant”),"
```

The same filing was read twice. Both times the label is "yes", but the quote differs: the model does not answer the same way every time.

These numbers compare the model with Claude, not with a person. That is what Q's labels added: on the first reading he gave 4 of 19 rows the model's label, after the second look 17 of 19.

**Where:** `extraction/report.py`, function `thresholds`

**Question:** The model finds 22 of 25 "yes". Why does that not mean a person would agree with 22 of 25?

## 6. Publish

`page/build.py` reads the filings, the answers and Q's labels, and writes the page of all filings. Its function `table_rows` picks the answers "yes" and "borderline" whose quote was found, newest day first. The file is committed like every other file, and a test fails when the committed page is not what the build writes.

When a pull request is merged into `main`, the workflow `.github/workflows/page.yml` publishes the folder `page/site` as it is committed. It only adds the legal notice, from a secret. Nothing is built at GitHub, so the page on the web is the file in the repository.

```
page/site/filings.html
<td>Hut 8 Corp.</td><td class="label model">yes</td><td class="label person">yes</td>
```

**Where:** `page/build.py`, function `table_rows`

**Question:** Someone changes one label in `data/answers.csv` by hand and commits only that. What happens at GitHub?

## 7. A change

Every change takes the same path. A spec says what must be true at the end and how to check it, and Q approves it. Then a plan, one branch, small commits. GitHub runs the tests and the linter on every push. A pull request brings the branch to `main`, and only Q merges it.

Each run leaves one line as well. This one collected the day of Hut 8's filing: 216 filings listed, 216 fetched, none failed.

```
data/collector_runs.csv
collect-20261206T161852Z,2026-12-01,216,216,0,218,all fetched
```

Five things to look at before a merge:

1. **The criteria.** Does the summary say for each criterion of the spec how it was checked, and which ones were not?
2. **The green tick.** Did the checks pass on the newest commit of the pull request?
3. **The files.** Does "Files changed" show a file you did not expect: a secret, the text of a filing, a file outside the package?
4. **One line by hand.** Open the link of one row and find its quote at the SEC.
5. **What failed.** Is it said plainly what failed and what was not measured, in the summary and in the roadmap?

**Where:** `specs/README.md`, section "Life of a spec"

**Question:** A pull request has a green tick. Name one thing the tick does not tell you.

## Questions

Q's answers in the chat, from 2026-12-07 to 2026-12-12, and what Claude added.

1. **The rule.** Q: "no", because there is no agreement between two sides and AI is not clearly stated. Claude: the label is right. But a loan is an agreement with the lender, and money flows. Only the AI purpose is missing, and the text denies it: "no", not "borderline".
2. **Collect.** Q: because the text could hold names of people, which the project does not keep. Claude: yes. And the text is not needed: the line says where the SEC keeps it.
3. **Talking to the SEC.** Q: to stay far below the limit, and because more is not needed. Claude: yes. The limit counts all machines of one user together.
4. **Read.** Q: nothing is stored, the filing gets no row, and the model is asked again later. Claude: no row is right. But the answer is stored, marked "not found", and counts in the day's numbers. Only a failed answer is asked again.
5. **Measure.** Q: because the model is not always right, and a person makes mistakes too. Claude: true. The main reason is another: Claude gave the 25 labels, not a person.
6. **Publish.** Q: it is not merged, because the test fails, and the web still shows the file of the repository. Claude: yes. GitHub marks the commit with a red cross, but it does not refuse the merge. Q decides.
7. **A change.** Q: that the work is fully correct, because he has not checked it yet. Claude: yes. The tick says the tests passed. Claude wrote the tests too.
