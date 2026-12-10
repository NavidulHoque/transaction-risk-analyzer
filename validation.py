"""Validate transaction data while keeping every original record."""

import pandas as pd

from config import (
    DATE_FORMAT,
    FIELD_FORMATS,
    OPTIONAL_FIELDS,
    STATUS_INVALID,
    STATUS_VALID,
)

class TransactionValidator:
    """Check required values, regex formats, real dates and duplicate IDs."""

    def validate(self, table: pd.DataFrame) -> pd.DataFrame:
        """Return a copy with data_quality_issues and screening_status columns."""
        # Start with an empty list of problems for each original row index.
        problems = {index_row: [] for index_row in table.index}

        # 1. Check missing values and regex formats.
        for column, pattern in FIELD_FORMATS.items():
            values = table[column].str.strip()
            blank_rows = values == ""
            wrong_format_rows = ~values.str.fullmatch(pattern)

            for index_row in table.index:
                if blank_rows.loc[index_row]:
                    if column not in OPTIONAL_FIELDS:
                        problems[index_row].append(f"{column} is missing")

                elif wrong_format_rows.loc[index_row]:
                    problems[index_row].append(
                        f"{column} has an invalid format or value"
                    )

            # 2. Check whether transaction dates are real calendar dates.
            if column == "transaction_date":
                # Use pd.to_datetime with errors="coerce" to identify impossible dates.
                real_dates = pd.to_datetime(
                    values,
                    format=DATE_FORMAT,
                    errors="coerce",
                )
                
                is_impossible_dates = real_dates.isna()

                for index_row in table.index[is_impossible_dates]:
                    problems[index_row].append(
                        "transaction_date is not a real calendar date"
                    )

        # 3. Mark every row that shares a nonblank transaction ID as a duplicate.
        transaction_ids = table["transaction_id"].str.strip()
        duplicate_rows = transaction_ids.duplicated(keep=False) & (transaction_ids != "")

        for index_row in table.index[duplicate_rows]:
            problems[index_row].append("transaction_id is duplicated")

        # Add the validation results without deleting or changing original records.
        result = table.copy()
        result["data_quality_issues"] = [
            "; ".join(problems[index_row]) for index_row in table.index
        ]
        result["screening_status"] = [
            STATUS_INVALID if problems[index_row] else STATUS_VALID
            for index_row in table.index
        ]
        return result
