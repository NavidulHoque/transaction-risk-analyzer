"""Project settings: column names, allowed values, regex patterns and risk rules."""

# Every CSV file must contain these columns.
REQUIRED_COLUMNS = [
    "transaction_id",
    "transaction_date",
    "customer_id",
    "amount_bdt",
    "payment_method",
    "failed_attempts",
    "account_age_days",
    "identity_status",
    "review_status",
]

# Values accepted in selected columns.
PAYMENT_METHODS = ["Card", "Mobile Banking", "Bank Transfer"]
IDENTITY_STATUSES = ["Verified", "Pending", "Missing"]
REVIEW_STATUSES = [
    "Not Reviewed",
    "Confirmed Suspicious",
    "Confirmed Legitimate",
    "Inconclusive",
]

DATE_FORMAT = "%Y-%m-%d"

# Regex patterns check the format (shape) of each value.
# re.fullmatch is used, so the entire value must match the pattern.
FIELD_FORMATS = {
    "transaction_id": r"TXN\d{4,}",
    "transaction_date": r"\d{4}-\d{2}-\d{2}",
    "customer_id": r"CUST\d{3,}",
    "amount_bdt": r"\d+(\.\d{1,2})?",
    "payment_method": r"Card|Mobile Banking|Bank Transfer",
    "failed_attempts": r"\d+",
    "account_age_days": r"\d+",
    "identity_status": r"Verified|Pending|Missing",
    "review_status": r"Not Reviewed|Confirmed Suspicious|Confirmed Legitimate|Inconclusive",
}

# review_status may be blank, but a nonblank value must match its regex.
OPTIONAL_FIELDS = ["review_status"]

STATUS_VALID = "Valid"
STATUS_INVALID = "Invalid"

# Risk thresholds and weights. These are illustrative project assumptions.
AMOUNT_THRESHOLD = 100_000
FAILED_ATTEMPTS_THRESHOLD = 3
NEW_ACCOUNT_DAYS = 30

HIGH_AMOUNT_WEIGHT = 2
FAILED_ATTEMPTS_WEIGHT = 2
NEW_ACCOUNT_WEIGHT = 1
IDENTITY_ISSUE_WEIGHT = 2

MODERATE_MIN_SCORE = 2
HIGH_MIN_SCORE = 4
VERY_HIGH_MIN_SCORE = 6

# Rule names are used in the transaction explanations and summary report.
RULE_NAMES = [
    "Large transaction amount",
    "Multiple failed attempts",
    "New account",
    "Identity verification issue",
]
