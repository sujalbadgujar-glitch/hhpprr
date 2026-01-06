"""Main orchestrator service for generating health review reports."""

from typing import Tuple, Optional
import pandas as pd
import time
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

from core.adapters.jira.service import JiraService
from core.adapters.jira.screenshot import JiraScreenshotService
from core.adapters.pagerduty.service import PagerDutyService
from core.adapters.pagerduty.screenshot import PagerDutyScreenshotService
from core.adapters.datadog.screenshot import DatadogScreenshotService
from core.services.report_service import ReportService
from core.services.screenshot_manager import ScreenshotManager
from core.utils import get_month_date_range, get_date_range_180_days_back
from config.settings import get_settings


class HPROrchestrator:
    """Orchestrates the health review report generation workflow."""
    
    def __init__(self, settings=None):
        """
        Initialize orchestrator.
        
        Args:
            settings: Settings instance (defaults to global settings)
        """
        self.settings = settings or get_settings()
        self.screenshot_manager = ScreenshotManager(settings=self.settings)
        self.jira_service = JiraService()
        self.jira_screenshot = JiraScreenshotService()
        self.pagerduty_service = PagerDutyService()
        self.pagerduty_screenshot = PagerDutyScreenshotService()
        self.datadog_screenshot = DatadogScreenshotService()
        self.report_service = ReportService()
    
    
    def generate_report(self, month: int, year: int) -> str:
        """
        Generate complete health review report for a given month and year.
        
        Args:
            month: Month number (1-12)
            year: Year (e.g., 2025)
        
        Returns:
            Path to generated HTML report
        """
        print(f"--- Generating HPR for {month}/{year} ---")
        
        # Calculate date ranges
        start_date_1m, end_date_1m = get_month_date_range(month, year)
        start_date_180d, end_date_180d = get_date_range_180_days_back(end_date_1m)
        
        print(f"   📅 Scope 1 (1 Month):   {start_date_1m} to {end_date_1m}")
        print(f"   📅 Scope 2 (180 Days):  {start_date_180d} to {end_date_180d}")
        
        # Open browser once - it will stay open for all screenshots
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=self.settings.playwright_headless,
                channel="chrome"
            )
            context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = context.new_page()
            
            try:
                # 1. Fetch Jira Data
                df_ndp, df_odp, df_no_label = self.jira_service.fetch_prod_issues(start_date_1m, end_date_1m)
                df_help = self.jira_service.fetch_help_tickets(start_date_1m, end_date_1m)
                
                # 2. Take Jira Screenshots
                jira_graph1 = None
                jira_graph2 = None
                if self.screenshot_manager.should_capture_jira_screenshots():
                    try:
                        print("📸 Taking screenshots of Jira Analytics graphs...")
                        dashboard_id = self.screenshot_manager.get_jira_dashboard_id()
                        jira_screenshots = self.jira_screenshot.screenshot_dashboard(dashboard_id=dashboard_id, page=page)
                        
                        config = self.screenshot_manager.screenshot_config.jira
                        if len(jira_screenshots) >= 1 and config.customer_bugs_enabled:
                            jira_graph1 = jira_screenshots[0]
                        if len(jira_screenshots) >= 2 and config.sla_breached_enabled:
                            jira_graph2 = jira_screenshots[1]
                    except Exception as e:
                        print(f"❌ Jira Analytics Screenshot Error: {e}")
                        import traceback
                        traceback.print_exc()
                else:
                    print("⏭️  Skipping Jira screenshots (disabled in config)")
                
                # 3. Fetch PagerDuty Data
                pd_graph_1m = None
                pd_metrics_1m = {}
                pd_graph_180d = None
                pd_metrics_180d = {}
                pd_table_df = pd.DataFrame()
                
                if self.screenshot_manager.should_capture_pagerduty_screenshots():
                    try:
                        pd_config = self.screenshot_manager.get_pagerduty_config()
                        pd_screenshot_config = self.screenshot_manager.screenshot_config.pagerduty
                        
                        # Prepare batch screenshot configs
                        screenshot_configs = []
                        
                        # Current Month
                        if pd_screenshot_config.current_month_enabled:
                            print("📊 Fetching PagerDuty data for current month...")
                            pd_metrics_1m_obj = self.pagerduty_service.calculate_metrics(start_date_1m, end_date_1m)
                            pd_metrics_1m = pd_metrics_1m_obj.to_dict()
                            
                            screenshot_configs.append({
                                'start_date': pd.to_datetime(start_date_1m).strftime('%b %d, %Y'),
                                'end_date': pd.to_datetime(end_date_1m).strftime('%b %d, %Y'),
                                'filename': str(self.settings.pagerduty_screenshots_dir / "pd_graph_1m.png"),
                                'report_url': pd_config['report_url'],
                                'escalation_policy': pd_config['escalation_policy'],
                                'team': pd_config['team'],
                                'urgency': pd_config['urgency']
                            })
                        else:
                            pd_metrics_1m = {}
                        
                        # Last 180 Days
                        if pd_screenshot_config.last_180_days_enabled:
                            print("📊 Fetching PagerDuty data for last 180 days...")
                            pd_metrics_180d_obj = self.pagerduty_service.calculate_metrics(start_date_180d, end_date_180d)
                            pd_metrics_180d = pd_metrics_180d_obj.to_dict()
                            
                            screenshot_configs.append({
                                'start_date': pd.to_datetime(start_date_180d).strftime('%b %d, %Y'),
                                'end_date': pd.to_datetime(end_date_180d).strftime('%b %d, %Y'),
                                'filename': str(self.settings.pagerduty_screenshots_dir / "pd_graph_180d.png"),
                                'report_url': pd_config['report_url'],
                                'escalation_policy': pd_config['escalation_policy'],
                                'team': pd_config['team'],
                                'urgency': pd_config['urgency']
                            })
                        else:
                            pd_metrics_180d = {}
                        
                        # Take all screenshots in one browser session
                        if screenshot_configs:
                            print("📸 Taking PagerDuty screenshots in one browser session...")
                            pd_screenshots = self.pagerduty_screenshot.screenshot_analytics_batch(screenshot_configs, page=page)
                            
                            # Map results back to variables
                            pd_graph_1m = None
                            pd_graph_180d = None
                            for screenshot_path in pd_screenshots:
                                if "pd_graph_1m.png" in screenshot_path:
                                    pd_graph_1m = screenshot_path
                                elif "pd_graph_180d.png" in screenshot_path:
                                    pd_graph_180d = screenshot_path
                        else:
                            pd_graph_1m = None
                            pd_graph_180d = None
                        
                        # Detail Table (always fetch if PagerDuty is enabled)
                        pd_table_df = self.pagerduty_service.fetch_alert_table(start_date_1m, end_date_1m)
                        
                    except Exception as e:
                        print(f"❌ PagerDuty Error: {e}")
                        import traceback
                        traceback.print_exc()
                else:
                    print("⏭️  Skipping PagerDuty screenshots (disabled in config)")
                
                # 4. Take Datadog Screenshots (optional)
                datadog_screenshots = []
                if self.screenshot_manager.should_capture_datadog_screenshots():
                    try:
                        print("📸 Taking screenshots of Datadog dashboards...")
                        screenshots = self.screenshot_manager.get_datadog_screenshots()
                        
                        # Use batch method to take all screenshots in one browser session
                        datadog_screenshots = self.datadog_screenshot.screenshot_all_datadog_content(
                            screenshots=screenshots,
                            month=month,
                            year=year,
                            page=page
                        )
                        
                        print(f"   ✅ Captured {len(datadog_screenshots)} Datadog screenshots")
                    except Exception as e:
                        print(f"❌ Datadog Screenshot Error: {e}")
                        import traceback
                        traceback.print_exc()
                else:
                    print("⏭️  Skipping Datadog screenshots (disabled in config)")
                
                # 5. Generate Report
                file_path = self.report_service.generate_html_report(
                df_ndp, df_odp, df_no_label, df_help,
                pd_graph_1m, pd_metrics_1m,
                pd_graph_180d, pd_metrics_180d,
                pd_table_df,
                month, year,
                jira_graph1, jira_graph2,
                screenshot_manager=self.screenshot_manager,
                datadog_screenshots=datadog_screenshots if datadog_screenshots else None
            )
            
                print(f"\n✅ SUCCESS! Report saved to: {file_path}")
                return file_path
                
            except Exception as e:
                print(f"❌ Critical Error: {e}")
                import traceback
                traceback.print_exc()
                raise
            finally:
                # Close browser only after all screenshots and report generation are complete
                print("\n   🔒 Closing browser...")
                browser.close()

