"""Test script for Jira screenshot functionality."""

import sys
from pathlib import Path

from core.adapters.jira.screenshot import JiraScreenshotService
from core.services.screenshot_manager import ScreenshotManager
from config.settings import get_settings


def test_jira_screenshots():
    """Test Jira screenshot functionality."""
    print("=" * 60)
    print("🧪 Testing Jira Screenshot Functionality")
    print("=" * 60)
    print()
    
    # Initialize services
    settings = get_settings()
    screenshot_manager = ScreenshotManager(settings=settings)
    jira_service = JiraScreenshotService(settings=settings)
    
    # Check if Jira is enabled
    if not screenshot_manager.should_capture_jira_screenshots():
        print("⚠️  Jira screenshots are disabled in config/screenshots.yaml")
        print("   Set 'jira.enabled: true' to enable")
        return
    
    # Get dashboard ID
    config = screenshot_manager.screenshot_config.jira
    dashboard_id = config.dashboard_id
    
    print(f"📊 Dashboard ID: {dashboard_id}")
    print(f"   Customer Bugs Graph: {config.customer_bugs_enabled}")
    print(f"   SLA Breached Graph: {config.sla_breached_enabled}")
    print()
    
    # Take screenshots
    print("🚀 Starting screenshot capture...")
    print()
    
    try:
        screenshots = jira_service.screenshot_dashboard(dashboard_id=dashboard_id)
        
        # Summary
        print("=" * 60)
        print("📊 Test Summary")
        print("=" * 60)
        print(f"Total screenshots captured: {len(screenshots)}")
        print()
        
        if screenshots:
            print("📁 Screenshot files:")
            for i, screenshot in enumerate(screenshots, 1):
                file_path = Path(screenshot)
                if file_path.exists():
                    size = file_path.stat().st_size / 1024  # KB
                    print(f"   {i}. {file_path.name} ({size:.1f} KB)")
                else:
                    print(f"   {i}. {file_path.name} (⚠️  file not found)")
        else:
            print("⚠️  No screenshots were captured")
        
        print()
        print("💡 Screenshots saved to:", settings.jira_screenshots_dir)
        
    except Exception as e:
        print(f"❌ Error during screenshot capture: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    test_jira_screenshots()

