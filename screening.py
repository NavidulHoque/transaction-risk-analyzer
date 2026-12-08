"""Risk scoring, review-priority assignment and the review queue (FR-03 to FR-07)."""

import numpy as np
import pandas as pd

from config import PRIORITY_LABELS, STATUS_EXCLUDED, RiskConfig
from risk_rules import RiskRule, default_rules


class ScreeningEngine:
    """Applies the screening rules to validated transactions.

    The engine is built from a configuration and a list of rules (composition).
    It never needs to know which concrete rules it holds, because every rule
    answers evaluate() in the same way (polymorphism).
    """

    def __init__(
        self,
        config: RiskConfig | None = None,
        rules: list[RiskRule] | None = None,
    ) -> None:
        self._config = config if config is not None else RiskConfig()
        self._rules = rules if rules is not None else default_rules(self._config)

    @property
    def config(self) -> RiskConfig:
        return self._config

    @property
    def rule_names(self) -> list[str]:
        return [rule.name for rule in self._rules]

    def screen(self, validated: pd.DataFrame) -> pd.DataFrame:
        """Score every record that was not excluded during validation.

        Returns a copy with the extra columns `risk_score`, `review_priority`,
        `triggered_rules` and `flagged`. Excluded records keep blank values
        in these columns: they are retained but never scored.
        """
        result = validated.copy()
        eligible = result[result["screening_status"] != STATUS_EXCLUDED]

        score = pd.Series(0, index=eligible.index)
        reasons: dict = {idx: [] for idx in eligible.index}

        for rule in self._rules:
            triggered = rule.evaluate(eligible)
            score = score + triggered * rule.weight
            for idx in triggered[triggered].index:
                reasons[idx].append(rule.name)

        result["risk_score"] = score.astype("Int64").reindex(result.index)
        result["review_priority"] = (
            self._priorities(score).reindex(result.index).fillna("")
        )
        result["triggered_rules"] = [
            "; ".join(reasons.get(idx, [])) for idx in result.index
        ]
        flagged = score >= self._config.flag_min_score
        result["flagged"] = flagged.astype("boolean").reindex(result.index)
        return result

    def prioritize(self, screened: pd.DataFrame) -> pd.DataFrame:
        """Return the flagged records ordered for review, highest priority first.

        Order: higher risk score first (priority bands follow the score), then
        larger amount first, then transaction ID in alphabetical order.
        """
        is_flagged = screened["flagged"].fillna(False).astype(bool)
        queue = screened[is_flagged].copy()
        queue["_amount"] = pd.to_numeric(queue["amount_bdt"], errors="coerce")
        queue = queue.sort_values(
            ["risk_score", "_amount", "transaction_id"],
            ascending=[False, False, True],
        )
        return queue.drop(columns="_amount")

    def _priorities(self, score: pd.Series) -> pd.Series:
        """Convert scores into priority labels using the configured bands."""
        c = self._config
        bins = [
            -np.inf,
            c.moderate_min_score - 1,
            c.high_min_score - 1,
            c.very_high_min_score - 1,
            np.inf,
        ]
        return pd.cut(score, bins=bins, labels=list(PRIORITY_LABELS)).astype(object)
