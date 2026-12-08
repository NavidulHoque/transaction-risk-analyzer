# Financial Transaction Risk & Review Analyzer

A Python application that screens fictional financial transactions, flags those that may deserve human review, explains **why** each was flagged, ranks them into a review queue, and exports the results to CSV.

It supports human decision-making. It never approves, rejects or declares a transaction fraudulent.

> **Portfolio project.** All data is synthetic. The rules, thresholds and weights are illustrative assumptions, not validated financial-sector standards.

## Business problem

Payment providers process large volumes of transactions, and reviewing all of them by hand is slow. Poorly designed rules create too many false positives, while overly strict rules miss suspicious activity. This project demonstrates a systematic approach:

1. Validate transaction data before analysis.
2. Apply transparent, configurable rules.
3. Explain every flag.
4. Prioritise cases for human review.
5. Summarise results and export them for further analysis.

## Features

- Loads transactions from CSV with **Pandas** and reports friendly errors for missing, empty or malformed files.
- Validates required columns, identifiers, duplicates, numeric values, dates and permitted categories.
- Applies four configurable risk rules and calculates an illustrative risk score (sum of the weights of triggered rules).
- Assigns review-priority categories: Low, Moderate, High and Very High.
- Records the reasons behind every flag in plain language.
- Ranks flagged transactions with a documented tie-break.
- Shows summary statistics and exports results to `review_results.csv` without touching the input file.
- Menu-driven command-line interface that guides the user if steps are done out of order.
- 70 automated tests.

## Quick start (Windows PowerShell)

Requires Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Menu options: **1** load and validate, **2** screen, **3** review queue, **4** summary, **5** export, **6** exit. Use them in order the first time.

Run the tests:

```powershell
python -m pytest
```

## Architecture

```
transaction-risk-analyzer/
├── main.py           # entry point
├── cli.py            # ScreeningApp: menu and workflow state
├── config.py         # schema constants and the frozen RiskConfig dataclass
├── data_loader.py    # TransactionLoader and DataLoadError
├── validation.py     # TransactionValidator and Finding
├── risk_rules.py     # RiskRule (abstract) and four concrete rules
├── screening.py      # ScreeningEngine: scoring, priority, review queue
├── reporting.py      # SummaryReport and ResultExporter
├── transactions.csv  # synthetic input (38 hand-crafted rows)
├── dataset_notes.md  # what each row tests, with expected results
└── tests/            # pytest suite
```

Object-oriented design choices:

| Concept | Where |
|---|---|
| Abstraction | `RiskRule` is an abstract base class with an abstract `evaluate()` |
| Inheritance and polymorphism | Four rule subclasses; the engine calls `evaluate()` on each without knowing which it is |
| Composition | `ScreeningEngine` holds a `RiskConfig` and a list of rules; `ScreeningApp` holds the loader, validator, engine and exporter |
| Encapsulation | Internal state is underscore-prefixed and exposed through read-only properties |
| Immutability | `RiskConfig` is a frozen dataclass, so thresholds cannot change mid-run |
| Custom exceptions | `DataLoadError` and `ExportError` give clear, specific failures |

The pipeline is: **load** (raw text) → **validate** (adds `data_quality_issues` and `screening_status`) → **screen** (adds score, priority, triggered rules, flag) → **report / export**.

## Screening rules (experimental assumptions)

| Rule | Triggers when | Weight |
|---|---|---|
| Large transaction amount | `amount_bdt` > 100,000 | 2 |
| Multiple failed attempts | `failed_attempts` >= 3 | 2 |
| New account | `account_age_days` < 30 | 1 |
| Identity verification issue | `identity_status` is Pending or Missing | 2 |

Risk score = sum of the weights of the triggered rules (maximum 7). It is **not** a probability of fraud.

| Score | Review priority |
|---|---|
| 0-1 | Low Priority |
| 2-3 | Moderate Priority |
| 4-5 | High Priority |
| 6-7 | Very High Priority |

A transaction is **flagged** when at least one rule triggers (score >= 1). All values live in `RiskConfig` in `config.py`.

**Review order:** higher score first, then larger amount, then transaction ID alphabetically.

## Data-quality policy

No record is ever deleted. Every input row appears in the output.

| Severity | Outcome | Applies to |
|---|---|---|
| Error | Retained but **excluded from scoring** | blank or duplicate transaction ID, invalid date, invalid amount, failed attempts or account age, invalid identity status |
| Warning | Retained and **scored**, with a note | blank customer ID, invalid payment method, invalid review status |

A blank `review_status` is allowed (outcome unknown). Duplicate IDs are flagged on every affected row, not removed. Invalid values are reported, never silently converted.

## Dataset

`transactions.csv` holds 38 fictional rows built to test specific behaviours: clean records, each rule on its own, rule combinations, boundary values (for example amount exactly 100,000 versus 100,001) and 13 invalid records. `dataset_notes.md` explains every row and the expected results.

## Sample results

Running the full workflow on the included dataset:

```
Records received:                   38
  Valid:                            25
  Retained with warnings:           1
  Invalid (excluded from scoring):  12
Records scored:                     26
Flagged for review:                 14 (53.8% of scored)

Review-priority distribution:
  Low Priority        14
  Moderate Priority   8
  High Priority       2
  Very High Priority  2

Risk indicator frequency:
  Large transaction amount      7
  Multiple failed attempts      6
  New account                   5
  Identity verification issue   5
```

Top of the review queue:

```
TXN1019: Very High Priority (score 7) - Large transaction amount; Multiple failed attempts; New account; Identity verification issue
TXN1018: Very High Priority (score 6) - Large transaction amount; Multiple failed attempts; Identity verification issue
TXN1017: High Priority (score 5) - Large transaction amount; Multiple failed attempts; New account
```

## Output file

`review_results.csv` keeps the original fields and adds: `risk_score`, `review_priority`, `triggered_rules`, `flagged`, `screening_status` and `data_quality_issues`. Excluded records have blank score, priority and rule columns.

## Testing

70 tests cover loading, every validation rule, each screening rule at its boundary, score and priority calculation, explanations, review ordering, summary figures, export contents, overwrite protection and the menu workflow. The real dataset is checked against the expected results in `dataset_notes.md`.

## Limitations

- All records are fictional; results say nothing about real-world fraud-detection accuracy.
- Rules and thresholds are illustrative and have not been validated.
- A flagged transaction does not establish wrongdoing, and an unflagged one is not guaranteed legitimate. A legitimate transaction can trigger rules, and a suspicious one can trigger none.
- Detection performance (precision, recall, false-positive rate) has not been established. The five known review outcomes in the dataset are too few and are synthetic.
- Not for use in consequential financial decisions without validation, governance and human oversight.

## Deviation from the original specification

The specification names Python's built-in `csv` module for the first version. This implementation uses **Pandas** instead, to build data-analysis skills used in the later stages. All other initial-scope requirements are unchanged.

## Roadmap

1. **Power BI:** dashboards on `review_results.csv` for risk overview, indicator frequency and segmentation by payment method and account age. Flag rates must not be labelled as fraud rates.
2. **Statistical analysis and visualisation:** Matplotlib, flagged-rate trends over time, amount distributions.
3. **Evaluation:** obtain or construct defensible labelled data, then measure precision, recall and false-positive rate against the rule-based baseline.
4. **Advanced options:** anomaly detection and machine learning compared with the baseline (avoiding data leakage), PostgreSQL storage and an API.
