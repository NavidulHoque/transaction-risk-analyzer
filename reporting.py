"""Summary statistics and CSV export (FR-08 and FR-09)."""

from pathlib import Path

import pandas as pd

from config import (
    KNOWN_OUTCOMES,
    PRIORITY_LABELS,
    REQUIRED_COLUMNS,
    STATUS_EXCLUDED,
    STATUS_VALID,
    STATUS_WARNING,
)

# Columns added by validation and screening, in export order.
RESULT_COLUMNS = (
    "risk_score",
    "review_priority",
    "triggered_rules",
    "flagged",
    "screening_status",
    "data_quality_issues",
)


class ExportError(Exception):
    """Raised when the results cannot be exported."""

class SummaryReport:
    """Calculates and formats the screening summary for a screened dataset."""

    def __init__(self, screened: pd.DataFrame, rule_names: list[str]) -> None:
        self._df = screened
        self._rule_names = rule_names

    def as_dict(self) -> dict:
        """All summary figures as a dictionary."""
        df = self._df
        status = df["screening_status"]
        scored = status != STATUS_EXCLUDED
        scored_count = int(scored.sum())
        flagged = int(df["flagged"].fillna(False).astype(bool).sum())

        priority_counts = (
            df["review_priority"].value_counts().reindex(PRIORITY_LABELS, fill_value=0)
        )

        triggered = df["triggered_rules"]
        rule_counts = (
            triggered[triggered != ""]
            .str.split("; ")
            .explode()
            .value_counts()
            .reindex(self._rule_names, fill_value=0)
        )

        return {
            "total": len(df),
            "valid": int((status == STATUS_VALID).sum()),
            "warning": int((status == STATUS_WARNING).sum()),
            "invalid": int((status == STATUS_EXCLUDED).sum()),
            "scored": scored_count,
            "unique_scored": int(df.loc[scored, "transaction_id"].nunique()),
            "flagged": flagged,
            "flagged_pct": (flagged / scored_count * 100) if scored_count else 0.0,
            "priority_counts": {k: int(v) for k, v in priority_counts.items()},
            "rule_counts": {k: int(v) for k, v in rule_counts.items()},
            "known_outcomes": int(
                df["review_status"].str.strip().isin(KNOWN_OUTCOMES).sum()
            ),
        }

    def to_text(self) -> str:
        """The summary formatted for display in the console."""
        s = self.as_dict()
        lines = [
            "SCREENING SUMMARY",
            "=" * 50,
            f"Records received:                   {s['total']}",
            f"  Valid:                            {s['valid']}",
            f"  Retained with warnings:           {s['warning']}",
            f"  Invalid (excluded from scoring):  {s['invalid']}",
            f"Records scored:                     {s['scored']}",
            f"Unique transactions processed:      {s['unique_scored']}",
            f"Flagged for review:                 {s['flagged']} ({s['flagged_pct']:.1f}% of scored)",
            "",
            "Review-priority distribution:",
        ]
        lines += [
            f"  {label:<20}{count}" for label, count in s["priority_counts"].items()
        ]
        lines += ["", "Risk indicator frequency:"]
        lines += [f"  {name:<30}{count}" for name, count in s["rule_counts"].items()]
        lines += [
            "",
            f"Records with a known review outcome: {s['known_outcomes']}",
            "",
            "Note: scores and flags come from illustrative rules. A flag does not",
            "establish wrongdoing, and detection performance has not been established.",
        ]
        return "\n".join(lines)


class ResultExporter:
    """Writes screening results to a new CSV file (never the input file)."""

    def __init__(
        self, output_path: str | Path, input_path: str | Path | None = None
    ) -> None:
        self._output_path = Path(output_path)
        self._input_path = Path(input_path) if input_path is not None else None

    @property
    def output_path(self) -> Path:
        return self._output_path

    def export(self, screened: pd.DataFrame) -> Path:
        """Write the original fields plus the screening columns, in input order."""
        if (
            self._input_path is not None
            and self._output_path.resolve() == self._input_path.resolve()
        ):
            raise ExportError("The output file must be different from the input file.")

        columns = [*REQUIRED_COLUMNS, *RESULT_COLUMNS]
        try:
            screened[columns].to_csv(self._output_path, index=False)
        except PermissionError as err:
            raise ExportError(
                f"Cannot write '{self._output_path}'. Close it if it is open in another program."
            ) from err
        except OSError as err:
            raise ExportError(f"Could not write '{self._output_path}': {err}") from err
        return self._output_path
