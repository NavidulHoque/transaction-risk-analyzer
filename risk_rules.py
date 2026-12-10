"""Apply the four risk rules, calculate scores and build the review queue."""

import pandas as pd

from config import (
    AMOUNT_THRESHOLD,
    FAILED_ATTEMPTS_THRESHOLD,
    HIGH_AMOUNT_WEIGHT,
    HIGH_MIN_SCORE,
    IDENTITY_ISSUE_WEIGHT,
    MODERATE_MIN_SCORE,
    NEW_ACCOUNT_DAYS,
    NEW_ACCOUNT_WEIGHT,
    FAILED_ATTEMPTS_WEIGHT,
    VERY_HIGH_MIN_SCORE
)


class TransactionRiskAnalyzer:
    """Screen valid transactions using four transparent, weighted conditions."""

    def screen(self, validated: pd.DataFrame) -> pd.DataFrame:
        """Add score, priority, triggered rules and flag columns to the data."""
        result = validated.copy()

        # Convert numeric text columns to numbers so they can be compared.
        amount = pd.to_numeric(result["amount_bdt"], errors="coerce")
        failed_attempts = pd.to_numeric(result["failed_attempts"], errors="coerce")
        account_age = pd.to_numeric(result["account_age_days"], errors="coerce")

        # The four business rules. Each expression returns True or False per row.
        is_high_amount = (amount > AMOUNT_THRESHOLD) 
        is_many_failed_attempts = (failed_attempts >= FAILED_ATTEMPTS_THRESHOLD) 
        is_new_account = (account_age < NEW_ACCOUNT_DAYS) 
        is_identity_problem = result["identity_status"].isin(["Pending", "Missing"]) 

        # Add the weight of each triggered rule to calculate the risk score.
        scores = (
            is_high_amount.astype(int) * HIGH_AMOUNT_WEIGHT
            + is_many_failed_attempts.astype(int) * FAILED_ATTEMPTS_WEIGHT
            + is_new_account.astype(int) * NEW_ACCOUNT_WEIGHT
            + is_identity_problem.astype(int) * IDENTITY_ISSUE_WEIGHT
        )

        # Record a plain-English reason for every rule that was triggered.
        reasons = []
        for index_row in result.index:
            row_reasons = []
            if is_high_amount.loc[index_row]:
                row_reasons.append("Large transaction amount")
            if is_many_failed_attempts.loc[index_row]:
                row_reasons.append("Multiple failed attempts")
            if is_new_account.loc[index_row]:
                row_reasons.append("New account")
            if is_identity_problem.loc[index_row]:
                row_reasons.append("Identity verification issue")
            reasons.append("; ".join(row_reasons))

        # Invalid records are kept, but their scoring fields remain blank.
        result["risk_score"] = scores.astype("Int64")
        result["triggered_rules"] = reasons
        result["flagged"] = [
            "Yes" if score > 0 else "No"
            for score in scores
        ]
        result["review_priority"] = [
            "Very High Priority" if score >= VERY_HIGH_MIN_SCORE else
            "High Priority" if score >= HIGH_MIN_SCORE else
            "Moderate Priority" if score >= MODERATE_MIN_SCORE else
            "Low Priority"
            for score in scores
        ]
        return result

    def prioritize(self, screened: pd.DataFrame) -> pd.DataFrame:
        """Return flagged transactions: score desc, amount desc, ID ascending."""
        queue = screened[screened["flagged"] == "Yes"].copy()
        queue = queue.sort_values(
            "risk_score",
            ascending=False,
        )
        return queue
