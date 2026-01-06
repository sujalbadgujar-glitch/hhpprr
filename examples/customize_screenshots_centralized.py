"""Example: Using the centralized screenshot configuration.

This example demonstrates how to use the ScreenshotManager to customize
which screenshots are captured during report generation.
"""

from core.services.screenshot_manager import ScreenshotManager
from config.settings import get_settings


def main():
    """Demonstrate screenshot configuration usage."""
    settings = get_settings()
    manager = ScreenshotManager(settings=settings)
    
    print("📸 Screenshot Configuration Status")
    print("=" * 50)
    
    # Check Jira configuration
    print("\n🔵 Jira Screenshots:")
    print(f"   Enabled: {manager.should_capture_jira_screenshots()}")
    if manager.should_capture_jira_screenshots():
        config = manager.screenshot_config.jira
        print(f"   Dashboard ID: {config.dashboard_id}")
        print(f"   Customer Bugs Graph: {config.customer_bugs_enabled}")
        print(f"   SLA Breached Graph: {config.sla_breached_enabled}")
    
    # Check PagerDuty configuration
    print("\n🔴 PagerDuty Screenshots:")
    print(f"   Enabled: {manager.should_capture_pagerduty_screenshots()}")
    if manager.should_capture_pagerduty_screenshots():
        config = manager.screenshot_config.pagerduty
        print(f"   Current Month: {config.current_month_enabled}")
        print(f"   Last 180 Days: {config.last_180_days_enabled}")
        pd_config = manager.get_pagerduty_config()
        print(f"   Report URL: {pd_config['report_url']}")
        print(f"   Escalation Policy: {pd_config['escalation_policy']}")
        print(f"   Team: {pd_config['team']}")
        print(f"   Urgency: {pd_config['urgency']}")
    
    # Check Datadog configuration
    print("\n🟢 Datadog Screenshots:")
    print(f"   Enabled: {manager.should_capture_datadog_screenshots()}")
    if manager.should_capture_datadog_screenshots():
        enabled_dashboards = manager.get_enabled_datadog_dashboards()
        print(f"   Number of Dashboards: {len(enabled_dashboards)}")
        for dash in enabled_dashboards:
            print(f"   - {dash.name or dash.id}: {dash.filename}")
            print(f"     Wait Time: {dash.wait_time}ms")
    else:
        print("   ⚠️  Datadog screenshots are disabled in config/screenshots.yaml")
        print("   💡 Set 'datadog.enabled: true' to enable")
    
    # Global settings
    print("\n⚙️  Global Settings:")
    print(f"   Screenshots Directory: {manager.screenshot_config.screenshots_dir}")
    print(f"   Playwright Headless: {manager.screenshot_config.playwright_headless}")
    print(f"   Playwright Timeout: {manager.screenshot_config.playwright_timeout}ms")
    
    print("\n" + "=" * 50)
    print("💡 To customize, edit: config/screenshots.yaml")
    print("📖 See: config/SCREENSHOT_CONFIG.md for details")


if __name__ == "__main__":
    main()

