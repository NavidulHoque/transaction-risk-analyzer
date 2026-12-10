# Dataset Notes: `transactions.csv`

A hand-crafted, fully fictional test dataset of 38 rows. Every row exists to test one specific behaviour, so expected results can be checked by hand.

## Illustrative rules used to design the data

These are experimental placeholders, not industry standards (see spec sections 7 and 8).

| Rule | Triggers when | Weight |
|---|---|---|
| High amount | `amount_bdt` > 100,000 | 2 |
| Multiple failed attempts | `failed_attempts` >= 3 | 2 |
| New account | `account_age_days` < 30 | 1 |
| Identity issue | `identity_status` is Pending or Missing | 2 |

Maximum possible score: 7. Priority bands: 0-1 Low, 2-3 Moderate, 4-5 High, 6-7 Very High. A transaction is flagged when at least one rule triggers.

## Row guide

Row numbers are data rows, not file lines (the header is file line 1, so data row *n* is file line *n* + 1).

### Group A: clean rows (rows 1-8), expected score 0

| Row | ID | What it tests |
|---|---|---|
| 1 | TXN1001 | Clean baseline, Card |
| 2 | TXN1002 | Clean baseline, Mobile Banking |
| 3 | TXN1003 | Clean baseline, Bank Transfer, 1 failed attempt (below threshold) |
| 4 | TXN1004 | Very small amount, customer CUST004 (reappears in row 22) |
| 5 | TXN1005 | Clean, known outcome: Confirmed Legitimate |
| 6 | TXN1006 | 2 failed attempts (just below threshold); CUST001 again, account age consistent with row 1 |
| 7 | TXN1007 | Clean, old account |
| 8 | TXN1008 | Clean, 75-day account (not new) |

### Group B: single rule (rows 9-14)

| Row | ID | Rule triggered | Expected score |
|---|---|---|---|
| 9 | TXN1009 | High amount only | 2 |
| 10 | TXN1010 | Failed attempts only | 2 |
| 11 | TXN1011 | New account only | 1 |
| 12 | TXN1012 | Identity Pending only | 2 |
| 13 | TXN1013 | Identity Missing only | 2 |
| 14 | TXN1014 | High amount only; known outcome Confirmed Legitimate (a flagged-but-legitimate example) | 2 |

### Group C: combinations (rows 15-19)

| Row | ID | Rules triggered | Expected score |
|---|---|---|---|
| 15 | TXN1015 | High amount + identity Pending | 4 |
| 16 | TXN1016 | Failed attempts + new account | 3 |
| 17 | TXN1017 | High amount + failed attempts + new account; Confirmed Suspicious | 5 |
| 18 | TXN1018 | High amount + failed attempts + identity Missing; Inconclusive | 6 |
| 19 | TXN1019 | All four rules; Confirmed Suspicious | 7 |

### Group D: boundary values (rows 20-25)

| Row | ID | Boundary | Expected |
|---|---|---|---|
| 20 | TXN1020 | Amount exactly 100,000 | No amount rule, score 0 |
| 21 | TXN1021 | Amount 100,001 | Amount rule, score 2 |
| 22 | TXN1022 | Failed attempts = 2 (CUST004, account age consistent with row 4) | No rule, score 0 |
| 23 | TXN1023 | Failed attempts = 3 | Failed-attempts rule, score 2 |
| 24 | TXN1024 | Account age = 30 | No new-account rule, score 0 |
| 25 | TXN1025 | Account age = 29 | New-account rule, score 1 |

### Group E: invalid or problematic rows (rows 26-38)

All 13 are set aside as Invalid: they stay in the output with the reason written down, but they are not scored. Format problems are caught by the regex checks in `config.py`.

| Row | ID | Problem |
|---|---|---|
| 26 | TXN1026 | Duplicate ID (first of two rows sharing TXN1026) |
| 27 | TXN1026 | Duplicate ID (second row, different content) |
| 28 | (blank) | Blank transaction ID |
| 29 | TXN1029 | Negative amount (-2500) |
| 30 | TXN1030 | Non-numeric amount (`12k`) |
| 31 | TXN1031 | Negative failed attempts (-1) |
| 32 | TXN1032 | Non-integer failed attempts (2.5) |
| 33 | TXN1033 | Wrong date format (`15/05/2026`) |
| 34 | TXN1034 | Impossible date (`2026-02-30`) |
| 35 | TXN1035 | Invalid payment method (`Cash`); the blank review_status on this row is allowed by the spec |
| 36 | TXN1036 | Negative account age (-15) |
| 37 | TXN1037 | Invalid identity status (`Unverified`) |
| 38 | TXN1038 | Missing (blank) amount |

## Expected totals (for checking the application later)

- Total records: 38
- Rows with no data-quality problem: 25 (rows 1-25)
- Rows with a data-quality problem: 13 (rows 26-38), including both duplicate rows
- Among the 25 clean rows:
  - Score distribution: 0 -> 11 rows, 1 -> 2, 2 -> 7, 3 -> 1, 4 -> 1, 5 -> 1, 6 -> 1, 7 -> 1
  - Rows with at least one rule triggered: 14
  - Rule frequencies: high amount 7, failed attempts 6, new account 5, identity issue 5
- Known review outcomes: 5 (rows 5, 14, 17, 18, 19)

## Expected screening results (used by the automated tests)

- Valid (scored): 25. Invalid (set aside): 13.
- Flagged for review: 14 (56.0% of the 25 scored records).
- Priority distribution: Low 13, Moderate 8, High 2, Very High 2.
- Review queue order: TXN1019, TXN1018, TXN1017, TXN1015, TXN1016, TXN1014, TXN1009, TXN1021, TXN1013, TXN1012, TXN1023, TXN1010, TXN1025, TXN1011.
- Ties are broken by larger amount first, then transaction ID.
