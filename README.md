# Case C — GL margin analysis

**Candidate: Aryan Jadhao**  
**Decision: hold the Electrical Global record-revenue announcement and modify the eMobility pricing review.**

The source data supports a challenge to both premises. The analysis separates clean accounting facts, unresolved exceptions and explicit FX scenarios. No balancing entries or account classifications have been invented.

## Start here

- [Results workbook](Case_C_Results.xlsx): recommendation, required KPIs, charts, quality issues and AI declaration.
- [Controller recommendation](outputs/controller_recommendation.txt): one screen, five supporting numbers.
- [Detailed findings and interview guide](SOLUTION_AND_INTERVIEW.md).
- [Python pipeline](code/pipeline.py) and [tests](code/test_pipeline.py).
- [Computed evidence](outputs/): all KPI tables, row-level exceptions, source manifest and a SQLite target model.

Before submitting, complete your personal reflection and understanding attestation in the workbook's **AI Declaration** tab. Those statements cannot truthfully be made on your behalf. The computational work is complete; those personal fields remain for you.

## Run in one command

From this folder, with Python 3.10 or newer:

```bash
python code/pipeline.py
```

No pip installs, credentials, internet access or paid services are required. This regenerates the clean SQLite target, CSVs, summary JSON, provenance manifest and recommendation. The Excel workbook is a reviewed presentation snapshot of these outputs; the pipeline does not silently update the workbook after a rule change. The workbook's ratios and chart links are editable formulas. Its authoring script is supplied separately and requires `@oai/artifact-tool` in the authoring environment.

Run the checks:

```bash
python -m unittest discover -s code -p "test_*.py" -v
```

For an interview rule change, the deadline is parameterized:

```bash
python code/pipeline.py --late-day 6 --output outputs_day6
```

## Headline evidence

| Finding | Result |
|---|---:|
| Raw GL lines | 11,239 |
| Exact duplicate copies retained in an exception file | 10 |
| Canonical GL lines | 11,229 |
| Distinct journals | 3,929 |
| Company/month trial balances | 60 |
| Journals with differences greater than 0.01 local currency | 4 |
| Journals with nonzero differences of at most 0.01 local currency | 519 |
| Manual journals | 401 |
| Late journals | 56 |

All late journals are manual in this extract. That suggests focusing close controls on manual accrual and adjustment workflows, while investigating the four substantial imbalances separately in the automated inventory interface.

## The two decisions

**Electrical Global:** April INR-to-USD is stored as `73.828`, whereas nearby supplied monthly rates are around `0.013`. A controlled calculation using the suspect rate produces $23.35bn of external revenue. Replacing only that rate with its reciprocal gives approximately $27.01m. This is an explicit direction-error hypothesis, **not an approved corrected rate**. The exact original dashboard calculation was not supplied. Strict April USD results are withheld pending Treasury validation.

**eMobility:** mapped external gross margin is 24.33%, 23.34%, 21.36%, 23.25%, 25.16%, 26.71% from January through June. It declines to March and recovers thereafter. Even if the Controller's decision were assessed only through April, April already improves over March. GL totals alone do not separate price, quantity, product mix, input inflation or manufacturing efficiency. Request invoice and operational detail before prescribing a price increase.

## Accounting and data policy

- Report by `fiscal_period`, never by a silently corrected posting date.
- Revenue = credits minus debits for `fs_line=Revenue`. Cost of sales = debits minus credits for `fs_line=Cost of Sales`.
- Exclude `is_intercompany=Y` only from segment margin. Keep all accounts and sources in trial balance and close metrics.
- Calculate ratios from summed USD revenue and cost, not averages of entity percentages.
- Normalize the six negative-side entries by moving the amount to the opposite side. Signed amounts remain identical.
- Keep Decimal arithmetic through aggregation and integer cents in the clean fact. Display rounding happens at the end.
- The journal rounding tolerance is a disclosed case assumption of 0.01 local currency. Report all exact differences. Company/month residuals are assessed using their constituent journal exceptions, not suppressed by an arbitrary monthly tolerance.
- Deduplicate only identical rows at `(journal_id,line_no)`. Conflicting copies fail the run rather than choosing a winner.
- Canonicalize account strings and financial-statement labels. The duplicate account 410000 has the same normalized accounting classification, so it becomes one master record. Do not multiply transaction rows through a many-to-many join.
- Infer blank currency from company master because the dictionary states that amounts are in company local currency. Conflicting nonblank currency fails validation.
- Keep unmapped account 599999 in all ledger and journal counts. Do not infer Cost of Sales from its leading digit. Margin is explicitly based on mapped accounts.
- Validate cost centers historically using their validity dates, including the open-ended date 9999-12-31. A currently inactive flag does not invalidate a historical posting.
- Use one journal as the unit of manual and late counts. The fifth calendar day begins at midnight, inclusive. Timestamps have no timezone, so they are treated as the source's local wall-clock convention; no invented UTC conversion.
- Preserve raw files byte-for-byte, source row IDs, duplicate relationships, issue treatments and source checksums.

## FX publication policy

| Problem | Strict view | Separate scenario |
|---|---|---|
| April INR = 73.828 | Withhold affected segment USD total | Reciprocal 1 / 73.828 |
| March EUR has 1.070357 and 1.086412 | Withhold affected segment USD total | Lower source candidate 1.070357 |
| May BRL missing | Withhold full Vehicle USD total | April rate 0.188053 carried forward |

The scenarios are reproducible assumptions, not fabricated approved source data. March eMobility margin is still computable: its single EUR rate cancels in the ratio. March dollar amounts remain unresolved. Missing FX never turns a partial segment subtotal into an apparently complete total.

## Target model

| Table | Grain | Rows |
|---|---|---:|
| fact_gl_lines | One canonical journal line | 11,229 |
| fact_journals | One journal | 3,929 |
| dim_accounts | One normalized GL account | 30 |
| dim_companies | One legal entity | 10 |
| dim_cost_centers | One cost center | 60 |
| monthly_trial_balance | One company, period and currency | 60 |
| gross_margin | One segment and period | 30 |
| close_quality | One period | 6 |

Additional tables retain issue events, duplicate copies, FX review and issue counts. An issue can overlap another on the same source row; do not add issue counts to estimate rejected rows. There are no silent financial-row rejections.

The run rebuilds target tables in a transaction, uses unique fact indexes and writes stable-order CSVs. It is a small assessment pipeline, not a production accounting consolidation engine. A production deployment would add approved mapping/rate versioning, an ingestion watermark, access control, orchestration, monitoring and integration tests against ERP extracts.

The three FX exception keys and scenario choices are explicit configuration in the Python code for this pinned assessment extract. If Treasury supplies revised source rates, update that reviewed configuration; this implementation is not a general production FX anomaly detector.

## Source and disclosure

Source: [aniketr201/case-c-gl-margin-analysis](https://github.com/aniketr201/case-c-gl-margin-analysis), commit `a33aede32cab785a23c4d7eaa3e332e181e23c65`. The five CSVs and data dictionary are supplied fictional assessment data. No external live market FX is substituted.

ChatGPT assisted with source inspection, Python and workbook generation, analysis and test execution. See the workbook's AI Declaration for the workflow and the candidate fields requiring personal completion.

The repository brief requests a ZIP; the college email requests a GitHub link in its form. This repository provides the GitHub submission route and the same complete solution folder for ZIP download. No email or submission form was sent automatically.
