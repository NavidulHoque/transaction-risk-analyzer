"""Loading of the transaction CSV file with friendly error handling."""

from pathlib import Path

import pandas as pd

from config import REQUIRED_COLUMNS


class DataLoadError(Exception):
    """Raised when the transaction file cannot be read or is structured incorrectly."""


class TransactionLoader:
    """Reads a transaction CSV file into a Pandas DataFrame.

    All values are loaded as raw text so that nothing is silently converted.
    Checking whether values are valid is the validator's job, not the loader's.
    """

    def __init__(self, file_path: str | Path) -> None:
        self._file_path = Path(file_path)

    @property
    def file_path(self) -> Path:
        """The path of the file this loader reads (read-only)."""
        return self._file_path

    def load(self) -> pd.DataFrame:
        """Read the file and return its records as a DataFrame of text values.

        Raises DataLoadError if the file is missing, unreadable, empty,
        malformed, or lacks any required column.
        """
        try:
            df = pd.read_csv(self._file_path, dtype=str, keep_default_na=False)
        except FileNotFoundError as err:
            raise DataLoadError(
                f"File not found: '{self._file_path}'. Check the name and location."
            ) from err
        except PermissionError as err:
            raise DataLoadError(
                f"Permission denied when reading '{self._file_path}'. "
                "Close the file if it is open in another program."
            ) from err
        except UnicodeDecodeError as err:
            raise DataLoadError(
                f"'{self._file_path}' is not a valid UTF-8 text file."
            ) from err
        except pd.errors.EmptyDataError as err:
            raise DataLoadError(f"'{self._file_path}' is empty.") from err
        except pd.errors.ParserError as err:
            raise DataLoadError(
                f"'{self._file_path}' could not be parsed as CSV: {err}"
            ) from err
        except OSError as err:
            # Catch-all for other file-system problems (e.g. the path is a folder).
            raise DataLoadError(f"Could not read '{self._file_path}': {err}") from err

        self._check_required_columns(df)
        return df

    def _check_required_columns(self, df: pd.DataFrame) -> None:
        """Raise DataLoadError if any required column is missing."""
        missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
        if missing:
            raise DataLoadError(
                f"'{self._file_path}' is missing required column(s): "
                f"{', '.join(missing)}."
            )
