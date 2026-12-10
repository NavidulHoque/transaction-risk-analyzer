"""Read transaction records from a CSV file."""

import pandas as pd

from config import REQUIRED_COLUMNS


class DataLoadError(Exception):
    """Raised when the input CSV cannot be loaded."""


def load_transactions(file_path: str) -> pd.DataFrame:
    """Load the CSV as text and check that all required columns exist."""
    try:
        table = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    except FileNotFoundError as error:
        raise DataLoadError(f"File not found: '{file_path}'.") from error
    except pd.errors.EmptyDataError as error:
        raise DataLoadError(f"'{file_path}' is empty.") from error
    except (pd.errors.ParserError, UnicodeDecodeError) as error:
        raise DataLoadError(f"'{file_path}' is not a readable CSV file.") from error
    except OSError as error:
        raise DataLoadError(f"Could not read '{file_path}': {error}") from error

    missing_columns = [column for column in REQUIRED_COLUMNS if column not in table.columns]
    if missing_columns:
        missing = ", ".join(missing_columns)
        raise DataLoadError(f"'{file_path}' is missing required column(s): {missing}.")

    return table
