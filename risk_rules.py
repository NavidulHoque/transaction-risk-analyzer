"""Screening rules (spec FR-03 and section 8).

Every rule inherits from RiskRule and implements evaluate(). The screening
engine treats all rules the same way, so adding a rule means adding one class.
"""

from abc import ABC, abstractmethod

import pandas as pd

from config import RiskConfig

# Identity statuses that count as a verification problem.
IDENTITY_PROBLEM_STATUSES = ("Pending", "Missing")


class RiskRule(ABC):
    """Abstract base class for a screening rule.

    A rule has a readable name (used as the explanation of why a transaction
    was flagged) and a weight (its contribution to the risk score).
    """

    def __init__(self, name: str, weight: int) -> None:
        self._name = name
        self._weight = weight

    @property
    def name(self) -> str:
        return self._name

    @property
    def weight(self) -> int:
        return self._weight

    @abstractmethod
    def evaluate(self, df: pd.DataFrame) -> pd.Series:
        """Return a True/False Series: True where the rule is triggered."""

    @staticmethod
    def _numbers(df: pd.DataFrame, column: str) -> pd.Series:
        """A text column converted to numbers (anything unreadable becomes NaN)."""
        return pd.to_numeric(df[column].str.strip(), errors="coerce")

    def __repr__(self) -> str:
        return f"{type(self).__name__}(name={self._name!r}, weight={self._weight})"


class HighAmountRule(RiskRule):
    """Triggers when the amount is above the configured threshold."""

    def __init__(self, config: RiskConfig) -> None:
        super().__init__("Large transaction amount", config.weight_high_amount)
        self._threshold = config.amount_threshold

    def evaluate(self, df: pd.DataFrame) -> pd.Series:
        return self._numbers(df, "amount_bdt") > self._threshold


class FailedAttemptsRule(RiskRule):
    """Triggers when failed attempts reach the configured threshold."""

    def __init__(self, config: RiskConfig) -> None:
        super().__init__("Multiple failed attempts", config.weight_failed_attempts)
        self._threshold = config.failed_attempts_threshold

    def evaluate(self, df: pd.DataFrame) -> pd.Series:
        return self._numbers(df, "failed_attempts") >= self._threshold


class NewAccountRule(RiskRule):
    """Triggers when the account is younger than the configured number of days."""

    def __init__(self, config: RiskConfig) -> None:
        super().__init__("New account", config.weight_new_account)
        self._max_days = config.new_account_days

    def evaluate(self, df: pd.DataFrame) -> pd.Series:
        return self._numbers(df, "account_age_days") < self._max_days


class IdentityIssueRule(RiskRule):
    """Triggers when identity verification is pending or missing."""

    def __init__(self, config: RiskConfig) -> None:
        super().__init__("Identity verification issue", config.weight_identity_issue)

    def evaluate(self, df: pd.DataFrame) -> pd.Series:
        return df["identity_status"].str.strip().isin(IDENTITY_PROBLEM_STATUSES)


def default_rules(config: RiskConfig) -> list[RiskRule]:
    """The standard set of four rules, built from one configuration."""
    return [
        HighAmountRule(config),
        FailedAttemptsRule(config),
        NewAccountRule(config),
        IdentityIssueRule(config),
    ]
