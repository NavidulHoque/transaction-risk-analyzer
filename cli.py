"""Menu-driven command-line interface (FR-10)."""

from pathlib import Path

import pandas as pd

from config import STATUS_EXCLUDED, STATUS_VALID, STATUS_WARNING
from data_loader import DataLoadError, TransactionLoader
from reporting import ExportError, ResultExporter, SummaryReport
from screening import ScreeningEngine
from validation import TransactionValidator

MENU = """
=== Financial Transaction Risk & Review Analyzer ===
1. Load and validate transaction data
2. Screen transactions
3. Display prioritized review cases
4. Display summary statistics
5. Export screening results
6. Exit
"""


class ScreeningApp:
    """Runs the menu and keeps track of what has been loaded and screened."""

    def __init__(
        self,
        input_path: str | Path = "transactions.csv",
        output_path: str | Path = "review_results.csv",
    ) -> None:
        self._loader = TransactionLoader(input_path)
        self._validator = TransactionValidator()
        self._engine = ScreeningEngine()
        self._exporter = ResultExporter(output_path, input_path)
        self._validated: pd.DataFrame | None = None
        self._screened: pd.DataFrame | None = None

    def run(self) -> None:
        """Show the menu repeatedly until the user chooses Exit."""
        actions = {
            "1": self._load_and_validate,
            "2": self._screen,
            "3": self._show_review_cases,
            "4": self._show_summary,
            "5": self._export,
        }
        while True:
            print(MENU)
            try:
                choice = input("Choose an option (1-6): ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye.")
                return

            if choice == "6":
                print("Goodbye.")
                return
            action = actions.get(choice)
            if action is None:
                print("Invalid choice. Please enter a number from 1 to 6.")
                continue
            action()

    # ------------------------------------------------------------------
    # Menu actions
    # ------------------------------------------------------------------
    def _load_and_validate(self) -> None:
        try:
            raw = self._loader.load()
        except DataLoadError as err:
            print(f"Error: {err}")
            return

        self._validated = self._validator.validate(raw)
        self._screened = None  # earlier screening results are now out of date
        counts = self._validated["screening_status"].value_counts()
        print(f"Loaded {len(raw)} records from '{self._loader.file_path}'.")
        print(f"  Valid: {counts.get(STATUS_VALID, 0)}")
        print(f"  Retained with warnings: {counts.get(STATUS_WARNING, 0)}")
        print(f"  Excluded from scoring: {counts.get(STATUS_EXCLUDED, 0)}")

    def _screen(self) -> None:
        if self._validated is None:
            print("No data loaded yet. Choose option 1 first.")
            return
        self._screened = self._engine.screen(self._validated)
        flagged = int(self._screened["flagged"].fillna(False).astype(bool).sum())
        print(f"Screening complete. {flagged} transaction(s) flagged for review.")

    def _show_review_cases(self) -> None:
        if self._screened is None:
            print("Nothing screened yet. Choose option 1, then option 2.")
            return
        queue = self._engine.prioritize(self._screened)
        if queue.empty:
            print("No transactions were flagged.")
            return
        print(f"\nREVIEW QUEUE ({len(queue)} flagged, highest priority first)\n")
        for row in queue.itertuples():
            print(
                f"{row.transaction_id}: {row.review_priority} (score {row.risk_score}) - {row.triggered_rules}"
            )

    def _show_summary(self) -> None:
        if self._screened is None:
            print("Nothing screened yet. Choose option 1, then option 2.")
            return
        print()
        print(SummaryReport(self._screened, self._engine.rule_names).to_text())

    def _export(self) -> None:
        if self._screened is None:
            print("Nothing screened yet. Choose option 1, then option 2.")
            return
        try:
            path = self._exporter.export(self._screened)
        except ExportError as err:
            print(f"Error: {err}")
            return
        print(f"Results exported to '{path}'.")
