"""Configuration and schema constants for the Financial Transaction Risk & Review Analyzer.

Schema constants describe what a valid input file looks like.
RiskConfig holds the tunable screening settings (thresholds, weights, priority bands).
"""

from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Schema constants (spec sections 6.1 and 6.2)
# Tuples are used instead of lists because they cannot be modified by accident.
# ---------------------------------------------------------------------------
REQUIRED_COLUMNS = (
    "transaction_id",
    "transaction_date",
    "customer_id",
    "amount_bdt",
    "payment_method",
    "failed_attempts",
    "account_age_days",
    "identity_status",
    "review_status",
)

PAYMENT_METHODS = ("Card", "Mobile Banking", "Bank Transfer")
IDENTITY_STATUSES = ("Verified", "Pending", "Missing")

# A blank review_status is also allowed by the spec (outcome unknown).
# It is intentionally not listed here; the validator will treat blank as a
# permitted "unknown" value explicitly.
REVIEW_STATUSES = (
    "Not Reviewed",
    "Confirmed Suspicious",
    "Confirmed Legitimate",
    "Inconclusive",
)

DATE_FORMAT = "%Y-%m-%d"  # YYYY-MM-DD

# Review outcomes that count as a "known" historical outcome (FR-08).
# "Not Reviewed" and a blank value mean the outcome is not known.
KNOWN_OUTCOMES = ("Confirmed Suspicious", "Confirmed Legitimate", "Inconclusive")

# Review-priority labels, from lowest to highest (FR-05).
PRIORITY_LABELS = (
    "Low Priority",
    "Moderate Priority",
    "High Priority",
    "Very High Priority",
)

# ---------------------------------------------------------------------------
# Screening status values (data-quality policy, spec section 6.3)
# No record is ever deleted: every input row appears in the output.
# ---------------------------------------------------------------------------
STATUS_VALID = "Valid"  # no data-quality problems; will be scored
STATUS_WARNING = "Warning"  # retained and scored, with a data-quality note
STATUS_EXCLUDED = "Excluded from Scoring"  # retained in the output but not scored


# ---------------------------------------------------------------------------
# Screening configuration (spec sections 7 and 8)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class RiskConfig:
    """Thresholds, weights and priority bands for rule-based screening.

    IMPORTANT: every value below is an experimental assumption chosen to
    demonstrate the application. None of them is an industry standard or a
    validated risk threshold.

    Why each rule exists (illustrative reasoning):
    - High amount: unusually large transactions can deserve a closer look.
    - Failed attempts: repeated failures may indicate guessing or misuse.
    - New account: little history makes behaviour harder to judge.
    - Identity issue: unverified identity weakens confidence in the customer.

    Priority bands: a score below `moderate_min_score` is Low Priority;
    each higher band starts at its own minimum score.
    """

    # Rule thresholds
    amount_threshold: int = 100_000  # triggers when amount_bdt > this
    failed_attempts_threshold: int = 3  # triggers when failed_attempts >= this
    new_account_days: int = 30  # triggers when account_age_days < this

    # Rule weights (risk score = sum of weights of triggered rules)
    weight_high_amount: int = 2
    weight_failed_attempts: int = 2
    weight_new_account: int = 1
    weight_identity_issue: int = 2

    # A transaction is "flagged" when its score reaches this value
    flag_min_score: int = 1

    # Priority bands (minimum score for each band)
    moderate_min_score: int = 2
    high_min_score: int = 4
    very_high_min_score: int = 6
