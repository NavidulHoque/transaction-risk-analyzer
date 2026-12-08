"""Data-quality validation of raw transaction records (spec section 6.3, FR-02).

Policy
------
Problems are split into two severities:

- ERROR:   the record is retained in the output but EXCLUDED from scoring.
- WARNING: the record is retained AND scored, with a data-quality note.

Fields used by the screening rules (amount, failed attempts, account age,
identity status) and the record's identity/date produce ERRORS.
Fields that do not affect scoring (customer ID, payment method, review status)
produce WARNINGS. No record is ever deleted, and invalid values are reported
rather than silently converted.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from config import (
    DATE_FORMAT,
    IDENTITY_STATUSES,
    PAYMENT_METHODS,
    REVIEW_STATUSES,
    STATUS_EXCLUDED,
    STATUS_VALID,
    STATUS_WARNING,
)

ERROR = "error"
WARNING = "warning"


@dataclass(frozen=True)
class Finding:
    """One kind of problem, and the rows it affects."""

    mask: pd.Series  # True for every row that has this problem
    message: str
    severity: str


class TransactionValidator:
    """Checks raw (text) transaction records and reports data-quality issues.

    validate() returns a copy of the input with two extra columns:
    `data_quality_issues` and `screening_status`. The original columns are
    left exactly as they were.
    """

    def validate(self, df: pd.DataFrame) -> pd.DataFrame:
        """Run every check and return the annotated copy of the data."""
        findings: list[Finding] = []
        findings += self._check_transaction_id(df)
        findings += self._check_date(df)
        findings += self._check_customer_id(df)
        findings += self._check_amount(df)
        findings += self._check_whole_number(df, "failed_attempts")
        findings += self._check_whole_number(df, "account_age_days")
        findings += self._check_category(df, "payment_method", PAYMENT_METHODS, WARNING)
        findings += self._check_category(
            df, "identity_status", IDENTITY_STATUSES, ERROR
        )
        findings += self._check_category(
            df, "review_status", REVIEW_STATUSES, WARNING, allow_blank=True
        )
        return self._apply_findings(df, findings)

    # ------------------------------------------------------------------
    # Individual checks. Each returns a list of Finding objects.
    # ------------------------------------------------------------------
    @staticmethod
    def _text(df: pd.DataFrame, column: str) -> pd.Series:
        """The column's values as text with surrounding spaces removed."""
        return df[column].str.strip()

    def _check_transaction_id(self, df: pd.DataFrame) -> list[Finding]:
        ids = self._text(df, "transaction_id")
        blank = ids == ""
        # keep=False marks EVERY row that shares an ID, not just the later ones.
        duplicated = ids.duplicated(keep=False) & ~blank
        return [
            Finding(blank, "transaction_id is blank", ERROR),
            Finding(duplicated, "transaction_id is duplicated", ERROR),
        ]

    def _check_date(self, df: pd.DataFrame) -> list[Finding]:
        text = self._text(df, "transaction_date")
        blank = text == ""
        # errors="coerce" turns anything unparseable (wrong format or an
        # impossible date such as 2026-02-30) into NaT instead of raising.
        parsed = pd.to_datetime(text, format=DATE_FORMAT, errors="coerce")
        invalid = parsed.isna() & ~blank
        return [
            Finding(blank, "transaction_date is missing", ERROR),
            Finding(invalid, "transaction_date is not a valid YYYY-MM-DD date", ERROR),
        ]

    def _check_customer_id(self, df: pd.DataFrame) -> list[Finding]:
        blank = self._text(df, "customer_id") == ""
        return [Finding(blank, "customer_id is missing", WARNING)]

    def _check_amount(self, df: pd.DataFrame) -> list[Finding]:
        text = self._text(df, "amount_bdt")
        blank = text == ""
        number = pd.to_numeric(text, errors="coerce")
        # Text such as "inf" converts to infinity; treat it as not a number.
        number = number.where(np.isfinite(number))
        not_a_number = number.isna() & ~blank
        negative = number < 0
        return [
            Finding(blank, "amount_bdt is missing", ERROR),
            Finding(not_a_number, "amount_bdt is not a valid number", ERROR),
            Finding(negative, "amount_bdt is negative", ERROR),
        ]

    def _check_whole_number(self, df: pd.DataFrame, column: str) -> list[Finding]:
        """Check a column that must hold a non-negative whole number."""
        text = self._text(df, column)
        blank = text == ""
        negative = text.str.fullmatch(r"-\d+")
        whole = text.str.fullmatch(r"\d+")
        not_whole = ~blank & ~negative & ~whole
        return [
            Finding(blank, f"{column} is missing", ERROR),
            Finding(negative, f"{column} is negative", ERROR),
            Finding(not_whole, f"{column} is not a whole number", ERROR),
        ]

    def _check_category(
        self,
        df: pd.DataFrame,
        column: str,
        allowed: tuple[str, ...],
        severity: str,
        allow_blank: bool = False,
    ) -> list[Finding]:
        """Check that a column only holds permitted values."""
        text = self._text(df, column)
        blank = text == ""
        not_allowed = ~text.isin(allowed) & ~blank
        findings = [
            Finding(not_allowed, f"{column} is not a permitted value", severity)
        ]
        if not allow_blank:
            findings.append(Finding(blank, f"{column} is missing", severity))
        return findings

    # ------------------------------------------------------------------
    # Combining the findings into output columns
    # ------------------------------------------------------------------
    @staticmethod
    def _apply_findings(df: pd.DataFrame, findings: list[Finding]) -> pd.DataFrame:
        errors: dict = {idx: [] for idx in df.index}
        warnings: dict = {idx: [] for idx in df.index}

        for finding in findings:
            bucket = errors if finding.severity == ERROR else warnings
            for idx in finding.mask[finding.mask].index:
                bucket[idx].append(finding.message)

        result = df.copy()
        result["data_quality_issues"] = [
            "; ".join(errors[idx] + warnings[idx]) for idx in df.index
        ]
        result["screening_status"] = [
            STATUS_EXCLUDED
            if errors[idx]
            else STATUS_WARNING
            if warnings[idx]
            else STATUS_VALID
            for idx in df.index
        ]
        return result
