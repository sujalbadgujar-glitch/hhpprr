"""Test script for Datadog screenshot functionality."""

import sys
from pathlib import Path
from datetime import datetime

from core.adapters.datadog.screenshot import DatadogScreenshotService
from core.services.screenshot_manager import ScreenshotManager
from config.settings import get_settings


def test_datadog_screenshots(month: int = None, year: int = None):
    """
    Test Datadog screenshot functionality.
    
    Args:
        month: Month number (1-12), defaults to current month
        year: Year (e.g., 2025), defaults to current year
    """
    # Get current month/year if not provided
    if month is None or year is None:
        now = datetime.now()
        month = month or now.month
        year = year or now.year
    
    print("=" * 60)
    print("🧪 Testing Datadog Screenshot Functionality")
    print("=" * 60)
    print(f"📅 Testing for: {month}/{year}")
    print()
    
    # Initialize services
    settings = get_settings()
    screenshot_manager = ScreenshotManager(settings=settings)
    datadog_service = DatadogScreenshotService(settings=settings)
    
    # Check if Datadog is enabled
    if not screenshot_manager.should_capture_datadog_screenshots():
        print("⚠️  Datadog screenshots are disabled in config/screenshots.yaml")
        print("   Set 'datadog.enabled: true' to enable")
        return
    
    # Get screenshots
    screenshots = screenshot_manager.get_datadog_screenshots()
    
    if not screenshots:
        print("⚠️  No screenshots found in configuration")
        return
    
    print(f"📊 Found {len(screenshots)} screenshot(s)")
    print()
    
    # Show what will be captured
    print("📋 Screenshot Plan:")
    for i, item in enumerate(screenshots, 1):
        if item.x_path:
            print(f"   {i}. Widget: {item.x_path[:60]}...")
            if item.time_frames:
                for months in item.time_frames:
                    suffix = f"{months}m"
                    filename_template = item.filename or "widget_{suffix}.png"
                    filename = filename_template.format(suffix=suffix)
                    print(f"      • {months} month(s): {filename}")
            else:
                filename = item.filename or "widget.png"
                print(f"      • Single screenshot: {filename}")
        else:
            print(f"   {i}. Dashboard: {item.url[:60]}...")
            filename = item.filename or "dashboard.png"
            print(f"      • Full dashboard: {filename}")
    print()
    
    # Take all screenshots in one browser session
    print("🚀 Starting screenshot capture (single browser session)...")
    print("   Browser will stay open until all screenshots are complete")
    print()
    
    all_screenshots = datadog_service.screenshot_all_datadog_content(
        screenshots=screenshots,
        month=month,
        year=year
    )
    
    # Summary
    print("=" * 60)
    print("📊 Test Summary")
    print("=" * 60)
    print(f"Total screenshots captured: {len(all_screenshots)}")
    print()
    
    if all_screenshots:
        print("📁 Screenshot files:")
        for i, screenshot in enumerate(all_screenshots, 1):
            file_path = Path(screenshot)
            if file_path.exists():
                size = file_path.stat().st_size / 1024  # KB
                print(f"   {i}. {file_path.name} ({size:.1f} KB)")
            else:
                print(f"   {i}. {file_path.name} (⚠️  file not found)")
    else:
        print("⚠️  No screenshots were captured")
    
    print()
    print("💡 Screenshots saved to:", settings.datadog_screenshots_dir)


if __name__ == "__main__":
    # Parse command line arguments
    month = None
    year = None
    
    if len(sys.argv) > 1:
        try:
            month = int(sys.argv[1])
        except ValueError:
            print("⚠️  Invalid month. Using current month.")
    
    if len(sys.argv) > 2:
        try:
            year = int(sys.argv[2])
        except ValueError:
            print("⚠️  Invalid year. Using current year.")
    
    test_datadog_screenshots(month, year)

