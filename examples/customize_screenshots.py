"""Example: How to customize which screenshots to include in the HPR report.

NOTE: This example is deprecated. Use customize_screenshots_centralized.py instead,
which uses the new ScreenshotManager with config/screenshots.yaml.

This file is kept for reference but should be updated to use the centralized config.
"""

from core.services.orchestrator import HPROrchestrator
from config.settings import get_settings


def example_custom_screenshots():
    """Example of generating a report with custom screenshot selection.
    
    NOTE: Screenshot configuration is now managed via config/screenshots.yaml.
    Edit that file to customize which screenshots are captured.
    """
    
    # Generate report - screenshot config is loaded automatically from config/screenshots.yaml
    settings = get_settings()
    orchestrator = HPROrchestrator(settings)
    
    report_path = orchestrator.generate_report(month=12, year=2025)
    
    print(f"Report generated: {report_path}")
    print("\n💡 To customize screenshots, edit: config/screenshots.yaml")
    print("📖 See: config/SCREENSHOT_CONFIG.md for details")


if __name__ == "__main__":
    example_custom_screenshots()

