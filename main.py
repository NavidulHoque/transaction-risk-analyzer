"""Menu and workflow for the Financial Transaction Risk & Review Analyzer."""

import pandas as pd

from config import STATUS_INVALID, STATUS_VALID
from data_loader import DataLoadError, load_transactions
from reporting import ExportError, export_results
from risk_rules import TransactionRiskAnalyzer
from validation import TransactionValidator

MENU = """
=== Financial Transaction Risk & Review Analyzer ===
1. Load and validate transaction data
2. Screen transactions
3. Display prioritized review cases
4. Export screening results
5. Exit
"""

class ScreeningApp:
    """Coordinate loading, validation, screening, reporting and exporting."""

    def __init__(self, input_path: str = "transactions.csv", output_path: str = "review_results.csv"):
        self.input_path = input_path
        self.output_path = output_path
        self.validator = TransactionValidator()
        self.analyzer = TransactionRiskAnalyzer()
        self.validated_data = None
        self.screened_data = None

    def run(self) -> None:
        """Display the menu until the user chooses to exit."""
        while True:
            print(MENU)
            try:
                choice = input("Choose an option (1-5): ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye.")
                return

            if choice == "1":
                self.load_and_validate()
            elif choice == "2":
                self.screen_transactions()
            elif choice == "3":
                self.show_review_queue()
            elif choice == "4":
                self.export_report()
            elif choice == "5":
                print("Goodbye.")
                return
            else:
                print("Invalid choice. Please enter a number from 1 to 5.")

    def load_and_validate(self) -> None:
        """Load the CSV and mark each row Valid or Invalid."""
        try:
            table = load_transactions(self.input_path)
        except DataLoadError as error:
            print(f"Error: {error}")
            return

        self.validated_data = self.validator.validate(table)
        self.screened_data = None  
        statuses = self.validated_data["screening_status"]

        print(f"Loaded {len(table)} records from '{self.input_path}'.")
        print(f"  Valid: {(statuses == STATUS_VALID).sum()}")
        print(f"  Invalid (set aside, not scored): {(statuses == STATUS_INVALID).sum()}")

    def screen_transactions(self) -> None:
        """Apply the risk rules to valid transactions."""
        if self.validated_data is None:
            print("No data loaded yet. Choose option 1 first.")
            return

        self.screened_data = self.analyzer.screen(self.validated_data)
        flagged_count = int((self.screened_data["flagged"] == "Yes").sum())
        print(f"Screening complete. {flagged_count} transaction(s) flagged for review.")

    def show_review_queue(self) -> None:
        """Display flagged transactions in priority order."""
        if not self.__check_screening():
            return

        queue = self.analyzer.prioritize(self.screened_data)
        if queue.empty:
            print("No transactions were flagged.")
            return

        print(f"\nREVIEW QUEUE ({len(queue)} flagged, most urgent first)\n")
        for case in queue.itertuples():
            print(
                f"{case.transaction_id}: {case.review_priority} (score {case.risk_score}) - {case.triggered_rules}"
            )

    def export_report(self) -> None:
        """Save the final analysis to a separate CSV file."""
        if not self.__check_screening():
            return
        
        try:
            path = export_results(self.screened_data, self.output_path, self.input_path)
        except ExportError as error:
            print(f"Error: {error}")
            return

        print(f"Results exported to '{path}'.")

    def __check_screening(self) -> bool:
        """Check that data has been loaded and screened before later steps."""
        if self.screened_data is None:
            print("Nothing screened yet. Choose option 1, then option 2.")
            return False
        return True


def main() -> None:
    ScreeningApp().run()


if __name__ == "__main__":
    main()
