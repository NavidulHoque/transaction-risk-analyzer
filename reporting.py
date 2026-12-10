"""Create the summary text and export the screening results."""

from pathlib import Path

import pandas as pd

from config import REQUIRED_COLUMNS

RESULT_COLUMNS = [
    "risk_score",
    "review_priority",
    "triggered_rules",
    "flagged",
    "screening_status",
    "data_quality_issues",
]


class ExportError(Exception):
    """Raised when the results cannot be saved safely."""

def export_results(
    screened: pd.DataFrame,
    output_path: str,
    input_path: str | None = None,
) -> Path:
    """Export original fields and analysis results without overwriting input."""

    if input_path is not None and output_path == input_path:
        raise ExportError("The results file must be different from the input file.")

    try:
        screened[[*REQUIRED_COLUMNS, *RESULT_COLUMNS]].to_csv(output_path, index=False)
    except OSError as error:
        raise ExportError(f"Could not write '{output_path}': {error}") from error

    return Path(output_path)
