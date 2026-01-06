"""Main CLI entry point."""

import argparse
import sys
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from core.services.orchestrator import HPROrchestrator
from config.settings import get_settings


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate Health Review Report (HPR)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate report for current month
  hpr-cli
  
  # Generate report for specific month
  hpr-cli --month 10 --year 2025
  
  # Use custom config
  hpr-cli --env .env.production
        """
    )
    
    parser.add_argument(
        "--month",
        type=int,
        default=None,
        help="Month number (1-12). Defaults to current month."
    )
    parser.add_argument(
        "--year",
        type=int,
        default=None,
        help="Year (e.g., 2025). Defaults to current year."
    )
    parser.add_argument(
        "--env",
        type=str,
        default=None,
        help="Path to .env file (defaults to .env in project root)"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    # Get settings
    settings = get_settings(args.env)
    
    # Validate configuration
    if not settings.validate_jira_config():
        print("❌ Error: Missing required Jira configuration.")
        print("   Please set JIRA_URL, JIRA_USER, and JIRA_TOKEN in your .env file")
        sys.exit(1)
    
    if not settings.validate_pagerduty_config():
        print("❌ Error: Missing required PagerDuty configuration.")
        print("   Please set PAGERDUTY_API_KEY in your .env file")
        sys.exit(1)
    
    # Determine month and year
    now = datetime.now()
    month = args.month if args.month is not None else now.month
    year = args.year if args.year is not None else now.year
    
    # Validate month
    if not (1 <= month <= 12):
        print(f"❌ Error: Invalid month {month}. Must be between 1 and 12.")
        sys.exit(1)
    
    # Generate report
    try:
        orchestrator = HPROrchestrator(settings)
        report_path = orchestrator.generate_report(month, year)
        print(f"\n📄 Report available at: {report_path}")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Failed to generate report: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

