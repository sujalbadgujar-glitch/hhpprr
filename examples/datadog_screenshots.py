"""Example: How to capture Datadog dashboard screenshots."""

from core.adapters.datadog.screenshot import DatadogScreenshotService
from config.settings import get_settings


def example_single_dashboard():
    """Example: Capture a single Datadog dashboard screenshot."""
    
    settings = get_settings()
    screenshot_service = DatadogScreenshotService()
    
    # Capture Secor dashboard
    result = screenshot_service.screenshot_dashboard(
        dashboard_id="bbg-w2b-zmn",
        filename=str(settings.datadog_screenshots_dir / "secor_dashboard.png")
    )
    
    if result:
        print(f"✅ Screenshot saved: {result}")
    else:
        print("❌ Failed to capture screenshot")


def example_multiple_dashboards():
    """Example: Capture multiple Datadog dashboard screenshots."""
    
    settings = get_settings()
    screenshot_service = DatadogScreenshotService()
    
    # Capture multiple dashboards
    dashboard_ids = [
        "bbg-w2b-zmn",  # Secor
        "brw-j8m-ykj",  # Airflow
        "b9p-2f6-udw"   # Snowflake
    ]
    
    screenshots = screenshot_service.screenshot_multiple_dashboards(dashboard_ids)
    
    print(f"✅ Captured {len(screenshots)} screenshots:")
    for screenshot in screenshots:
        print(f"   - {screenshot}")


def example_using_settings():
    """Example: Use dashboard IDs from settings."""
    
    settings = get_settings()
    screenshot_service = DatadogScreenshotService()
    
    # Use dashboard IDs from settings
    screenshots = screenshot_service.screenshot_multiple_dashboards(
        settings.datadog_dashboard_ids
    )
    
    print(f"✅ Captured {len(screenshots)} screenshots from configured dashboards")


if __name__ == "__main__":
    print("=" * 70)
    print("Datadog Screenshot Examples")
    print("=" * 70)
    print()
    
    # Uncomment the example you want to run:
    # example_single_dashboard()
    # example_multiple_dashboards()
    # example_using_settings()
    
    print("\n💡 Tip: Configure DD_DASHBOARD_IDS in your .env file")
    print("💡 Tip: You'll need to log in to Datadog when prompted")
