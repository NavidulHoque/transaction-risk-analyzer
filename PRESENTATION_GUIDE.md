# Presentation Guide: Transaction Risk & Review Analyzer

## 1. Short project introduction

“My project is a rule-based transaction risk screening tool. It checks transaction data for quality issues, applies four predefined risk indicators to valid records, calculates a risk score, and creates a prioritized list for a human reviewer. It supports review; it does not decide that a transaction is fraud.”

## 2. Explain the program in five steps

1. **Load:** Pandas reads the CSV file. All values are initially read as text so the validator can check the original values.
2. **Validate:** `TransactionValidator` checks missing values, regex formats, real dates and duplicate transaction IDs. Every row is kept. A row with any issue is marked Invalid.
3. **Screen:** `TransactionRiskAnalyzer` applies four conditions to valid rows. Each triggered condition adds its weight to the transaction's score.
4. **Prioritize:** The score is converted into Low, Moderate, High or Very High Priority. Flagged rows are sorted so the highest score is reviewed first.
5. **Report:** The program displays summary statistics and exports a CSV containing the original data and the screening results.

## 3. Explain the OOP classes

### `ScreeningApp`

This class controls the menu and remembers the data loaded and screened during the current run. It calls the validator, analyzer and reporting functions in the correct order.

### `TransactionValidator`

This class is responsible for checking whether transaction records are complete and correctly formatted. Its `validate()` method returns a new DataFrame with two extra columns: `data_quality_issues` and `screening_status`.

### `TransactionRiskAnalyzer`

This class is responsible for applying the four risk conditions. Its `screen()` method adds the score, priority, reasons and flag. Its `prioritize()` method returns flagged transactions in review order.

**Why use classes?** Each class groups related tasks together. This keeps the program organized and makes it easier to understand, reuse and maintain. Small one-off tasks remain regular functions instead of being placed in extra classes.

## 4. Explain regex with simple examples

Regex means regular expression. It is a pattern used to check whether text follows a required format.

| Pattern | Meaning | Example that matches |
|---|---|---|
| `TXN\d{4,}` | TXN followed by at least four digits | `TXN1001` |
| `CUST\d{3,}` | CUST followed by at least three digits | `CUST001` |
| `\d+(\.\d{1,2})?` | Digits, optionally followed by a decimal point and one or two digits | `2500`, `2500.50` |
| `\d{4}-\d{2}-\d{2}` | Four digits, hyphen, two digits, hyphen, two digits | `2026-03-15` |

`str.fullmatch()` checks the whole value, not just a part of it. For example, `TXN1001ABC` does not match `TXN\d{4,}`.

Regex checks the date format, but not whether the date is possible. The program also parses dates, so `2026-02-30` is rejected even though its shape looks correct.

## 5. Explain the risk score with an example

Suppose a valid transaction has:

- Amount: BDT 150,000 → large amount rule adds 2.
- Failed attempts: 3 → failed-attempts rule adds 2.
- Account age: 20 days → new-account rule adds 1.
- Identity status: Verified → identity rule adds 0.

Total risk score = 2 + 2 + 1 + 0 = **5**, which means **High Priority**. The transaction is flagged because at least one rule was triggered.

## 6. Likely presentation questions

**Q: Is this an AI or machine-learning model?**  
A: No. It is a rule-based program. The conditions and weights are defined in advance by the developer.

**Q: Does a flagged transaction mean fraud?**  
A: No. It means the transaction meets one or more conditions and should be reviewed by a person.

**Q: Why use regex?**  
A: Regex checks whether IDs, dates and numeric fields follow the expected text format. It helps catch typing errors before analysis.

**Q: Why keep invalid rows?**  
A: Keeping them preserves the input record and makes data-quality problems visible. Invalid rows are not included in risk scoring.

**Q: Why use Pandas?**  
A: Pandas makes it easier to read tabular data, check columns, compare values, calculate scores and export results.

**Q: Why use OOP?**  
A: Classes group related data-processing tasks. The validator handles validation, the analyzer handles risk screening, and the app coordinates the workflow.

**Q: Why these thresholds and weights?**  
A: They are illustrative assumptions selected for this academic demonstration. A real organization would need to set and validate them using its own policies and transaction history.

**Q: What happens to an invalid transaction?**  
A: It remains in the output with its validation issues and Invalid status, but its risk score and priority are left blank.

**Q: What would you improve next?**  
A: I would build a Power BI dashboard, analyse patterns in the results, and later evaluate the rules against reliable human review outcomes.

## 7. Important limitation to state clearly

“The project uses fictional data and illustrative rules. It has not been tested on real financial transactions, and its ability to detect fraud has not been measured. It is only a demonstration of data validation, rule-based scoring and review prioritization.”
