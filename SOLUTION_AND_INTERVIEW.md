# Case C: findings, decisions and interview preparation

## Your opening explanation

“I started by testing whether the Controller's decisions were supported by the ledger. I found that the April revenue spike is highly sensitive to an implausible INR conversion rate, and eMobility's margin recovers after March. I built a repeatable pipeline that preserves raw evidence, reconciles journal lines, distinguishes approved-source calculations from FX scenarios, and shows which exceptions need a finance owner. I would hold the record-April announcement and investigate the commercial drivers before changing prices.”

Use this after you have reviewed the files and can explain the implementation. Do not present an estimated replacement FX rate as confirmed.

## 1. What the assessment is really testing

The Controller has proposed two actions. A dashboard alone cannot authorize either action unless its accounting and engineering foundations are reliable. This case tests six capabilities:

1. Preserve raw financial evidence while making transformations repeatable.
2. Respect journal and entity-month grains and debit/credit signs.
3. Prevent many-to-many joins from multiplying amounts.
4. Convert currencies only with appropriate, unambiguous rates.
5. Quantify operational close quality using journals rather than lines.
6. Communicate a decision, its evidence, its uncertainty and its next owner.

The provided README, dictionary, five source CSVs and template were inspected. The source revision is pinned in the README and output manifest. There was no original dashboard query, budget, invoice/SKU dataset, approved replacement FX source or pricing policy to inspect.

## 2. Electrical Global: no-go on the record-April announcement

The group contains Ireland (EUR), India (INR) and China (CNY). The supplied April INR-to-USD rate is **73.828**. March and May are **0.013412** and **0.013437**. The quoted direction in the dictionary is USD per unit of local currency, so multiplication by 73.828 is inconsistent with the neighboring rates.

The reciprocal, **0.0135449964783**, is economically plausible within this fictional series. That makes a direction error a strong hypothesis; it does not establish an approved replacement rate.

After deduplication, canonical joins and exclusion of intercompany revenue:

| Controlled calculation | April external revenue |
|---|---:|
| Use the suspect rate exactly as supplied | $23,346,804,790.16 |
| Replace only April INR with its reciprocal | $27,008,351.39 |
| Strict reportable USD total pending FX resolution | Unavailable |

This comparison isolates the FX issue. The first row is not a claim to have exactly reproduced the unspecified original dashboard.

The default diagnostic scenario puts March at approximately **$29.13m**, so April is approximately **7.28% lower**, subject to the unresolved March EUR rate. Choosing the other supplied March EUR candidate increases March revenue and does not rescue the record-April claim under the reciprocal scenario. April is also below January under that scenario.

Local-currency April versus March external revenue provides a separate check: **India +4.18%, Ireland −5.14%, China −12.40%**. India has real local growth, but that does not explain a multi-billion-dollar consolidated spike. Do not say all entities contracted.

**Action:** Treasury confirms rate direction, source and effective month. Data Engineering adds rate-direction and magnitude checks and republishes only after approval. The Controller holds the announcement.

## 3. eMobility: modify the pricing review

| Month | Mapped external gross margin |
|---|---:|
| January | 24.33% |
| February | 23.34% |
| March | 21.36% |
| April | 23.25% |
| May | 25.16% |
| June | 26.71% |

The decline is real through March but does not continue. June is **2.38 percentage points above January**, and **5.34 percentage points above March**. These are percentage-point differences, not percentage growth. Even a review limited to information through April would already observe a rebound.

March's conflicting EUR rates affect dollar amounts, but eMobility is a single EUR entity. For any common positive rate `r`, `(Revenue*r − Cost*r)/(Revenue*r)` equals `(Revenue − Cost)/Revenue`. The margin conclusion survives either candidate rate. Do not generalize that cancellation to Electrical Global, which combines currencies and therefore changes USD revenue weights when rates change.

April has a separate unmapped debit of **EUR 55,108.15**. It is retained in the ledger but not assigned a financial-statement line without evidence. If that entire debit were subsequently classified as Cost of Sales, April's margin would decrease by approximately **0.59 percentage points**. This is a sensitivity, not an accounting correction. It would still be above the March low. The January and June endpoints are unaffected by this April-only issue.

The COGS categories are materials, direct labour, manufacturing overhead and inbound freight. Their shares of total COGS are essentially fixed at **62%, 14%, 19%, 5%** across the six months in this mock extract. A bridge by these accounts can allocate the arithmetic margin change, but cannot establish that material inflation caused it. Avoid an unsupported “materials are the root cause” story simply because materials are the largest account.

**Action:** FP&A and commercial finance obtain invoice-level realized prices, quantities, discount/rebate terms, SKU and customer mix, purchase prices and production variances. A pricing review can remain a diagnostic workstream, but a price increase is not justified by these aggregate GL entries alone.

## 4. Close quality: specific operational action

| Month | Journals | Manual journals | Manual % | Late journals | Late % |
|---|---:|---:|---:|---:|---:|
| January | 647 | 59 | 9.12% | 12 | 1.85% |
| February | 658 | 70 | 10.64% | 4 | 0.61% |
| March | 655 | 67 | 10.23% | 6 | 0.92% |
| April | 653 | 65 | 9.95% | 6 | 0.92% |
| May | 658 | 70 | 10.64% | 16 | 2.43% |
| June | 658 | 70 | 10.64% | 12 | 1.82% |

Across the extract, all **56 late journals are manual**. Of **401 manual journals**, approximately **13.97%** are late. This identifies a workflow to investigate; it does not prove that manual work is inherently bad. Manual adjustments may be legitimate.

The four substantial journal imbalances are instead from **AUTO-INV**. Address automated inventory reconciliation separately from late manual close work. Automation alone is not evidence of correctness.

## 5. Trial-balance exceptions

| Journal | Company | Month | Debit less credit |
|---|---|---|---:|
| JEBR012026000153 | BR01 | March | BRL 17,618.03 |
| JEIN012026000072 | IN01 | February | INR 981,770.29 |
| JEIN012026000139 | IN01 | March | INR 968,268.28 |
| JEIN012026000341 | IN01 | June | INR 75,735.81 |

All four have five lines. Their inventory credit is approximately 90% of total debits. This is a useful diagnostic pattern, not permission to add the missing 10% automatically. The ERP or source owner must confirm whether credit, debit, amount or extraction is wrong.

The four differences translate to approximately **$30,278.64 in total** at the unique supplied rates for those journal periods (sum the unrounded translations before display rounding). There are also **519 journals with nonzero one-cent residuals**, reported separately. Company-month residuals include those rounding amounts, so a journal difference need not exactly equal the corresponding entity-month difference.

Never add INR and BRL local balances to produce a group “local currency total.” Never hide offsetting journal problems merely because a company-month net difference is small.

## 6. Data-quality traps and defensible treatment

| Issue | Observed extent | Treatment |
|---|---:|---|
| Identical journal-line duplicates | 10 extra copies | Exclude extra copies, preserve duplicate-to-original links |
| Account formatting | 20 lines | Strip spaces and integral `.0`; retain raw value |
| Negative debit representation | 6 lines | Move to credit without changing signed amount |
| Blank currency | 10 lines | Derive from company master under dictionary rule |
| Posting month mismatch | 14 lines | Flag; fiscal period remains reporting key |
| Entry before posting date | Same 14 lines | Flag chronology, do not count as 14 additional unique affected lines |
| Duplicate chart-of-accounts key | Account 410000, two master rows | Normalize labels and collapse only because classification agrees |
| Inconsistent fs_line case | 5 master rows | Canonical classification text |
| Unmapped account 599999 | 4 lines | Retain in ledger; disclose outside classified margin |
| Missing P&L cost center | 16 lines, including the 4 unmapped lines | Retain financial amounts; do not guess cost center |
| Cost center outside validity | 299 lines | Flag against historical date range |
| Currently inactive cost center | 598 lines reference these centers | Do not incorrectly flag all 598 as historically invalid |
| Conflicting March EUR FX | 371 canonical GL lines | Strict USD withheld; separate scenario |
| Missing May BRL FX | 188 canonical GL lines | Strict full Vehicle total withheld |
| Suspect April INR FX | 189 canonical GL lines | Strict full Electrical Global total withheld |

Data-quality counts overlap. A foreign-exchange issue affects many rows because one bad reference row is shared by many transactions. That is why reference-data validation belongs before the fact join.

## 7. Engineering choices that strengthen the submission

**1. Two clearly labeled views.** Strict results retain uncertainty; diagnostic scenarios help the Controller understand magnitude. Neither silently converts a partial sum into a complete total.

**2. A traceable exception register.** Every transaction-level issue retains the original source row, journal ID, line number, company, period and treatment. A reviewer can inspect one exception without rerunning the entire narrative.

**3. Exact accounting arithmetic.** Decimal calculations and integer cents avoid binary-float artifacts. Negative-side normalization preserves `debit − credit` exactly.

**4. Repeated-run stability.** One offline command rebuilds the target model; a second run produces identical CSV hashes. Unique indexes protect the fact grains.

**5. Tests for real failure modes.** The tests cover the exact late cutoff, year rollover, negative signs, zero revenue, weighted ratios, row reconciliation, journal denominators, missing FX, single-currency invariance, SQL balance reconciliation and retention of unknown accounts.

**6. An honest limit on causality.** The result is a business decision with a request for the next evidence, rather than a fabricated pricing or operational explanation.

## 8. Likely interview questions

**Why not just drop bad rows?**
Because dropping an unmapped line can create or conceal a journal imbalance and understate financial amounts. I preserve it in the ledger and identify which downstream classification is unresolved.

**Why not use `drop_duplicates` on all master keys?**
The EUR rate key has conflicting values. A first-row winner would look reproducible but would not be justified. Account 410000 is different: its classification is identical after normalization, and only its name differs.

**Why not take the average of the two EUR rates?**
An average is a third rate that neither source record approves. It could be an explicitly requested sensitivity, but not a validated accounting rate.

**Why not fill the missing BRL rate with 1?**
That invents parity with USD and could severely distort the result. The strict view withholds the full segment total. A prior-month rate appears only in the separate diagnostic scenario.

**Is the reciprocal INR rate definitely right?**
No. It is a strong direction-error hypothesis supported by surrounding supplied rates. Treasury must approve a replacement before publication.

**Why retain intercompany entries in trial balance?**
The case only excludes the flagged accounts from segment gross margin. Trial balance tests the entire ledger. Removing only some journal lines can destroy the balance.

**Do you perform full group consolidation?**
No. I implement the case's account-exclusion rule. Full consolidation would need counterparties and elimination/reconciliation rules that were not supplied.

**Why not use `posting_date` for month?**
The brief explicitly specifies fiscal period, and 14 posting dates disagree with it. Moving those amounts to another month would alter the question and could split a journal.

**What if entry timestamps differ within one journal?**
This dataset has consistent journal headers. The pipeline fails if they conflict rather than making an undocumented assumption. A production policy could define maximum entry timestamp and any-manual rules if the source semantics support them.

**Why distinguish one-cent residuals?**
The extract contains split journal lines with exact one-cent differences. I disclose them and an explicit tolerance instead of presenting them as exact balance or mixing them with large unexplained differences.

**Can balanced books still be wrong?**
Yes. A duplicate complete journal, a wrong account classification, or a wrong FX rate can preserve debit/credit equality. Balance is one necessary control, not proof of business correctness.

**How would you scale this?**
Use immutable source partitions, schema contracts, versioned account and FX dimensions, incremental ingestion with idempotent merge keys, and orchestration. Preserve the same business definitions and reconciliation invariants; do not introduce distributed infrastructure for this small dataset merely for appearance.

**What rule can you change live?**
Change `--late-day` without editing code. For other rules, point to `canonical_amounts`, `cutoff`, `margin` and the explicit FX scenario block. Re-run the tests and the relevant outputs, then refresh the Excel presentation snapshot.

## 9. What to do immediately before submission

1. Open the workbook and read the Submission, Gross Margin %, FX Review and AI Declaration tabs.
2. Confirm the candidate name and complete the personal AI reflection and code-understanding statement truthfully.
3. Run the pipeline and tests if Python is available.
4. Submit the GitHub link in the college form. If a ZIP is also requested, use the provided ZIP or download the repository.
5. Prepare to explain the reciprocal-rate uncertainty, single-currency ratio cancellation, exact duplicate policy and journal-level close denominator.
