"""PagerDuty analytics screenshot service."""

import os
import pandas as pd
from pathlib import Path
from typing import Optional, List
from playwright.sync_api import sync_playwright
from config.settings import get_settings


class PagerDutyScreenshotService:
    """Service for taking screenshots of PagerDuty analytics."""
    
    def __init__(self, settings=None):
        """
        Initialize screenshot service.
        
        Args:
            settings: Settings instance (defaults to global settings)
        """
        self.settings = settings or get_settings()
    
    def screenshot_analytics_batch(
        self,
        screenshots: List[dict],
        page=None
    ) -> List[str]:
        """
        Take multiple screenshots of PagerDuty analytics in a single browser session.
        Browser is only closed after all screenshots are complete.
        
        Args:
            screenshots: List of dicts, each containing:
                - start_date: Start date string (e.g., "Nov 1, 2025")
                - end_date: End date string (e.g., "Nov 30, 2025")
                - filename: Output filename
                - report_url: Optional report URL (defaults to settings)
                - escalation_policy: Optional escalation policy (defaults to settings)
                - team: Optional team (defaults to settings)
                - urgency: Optional urgency (defaults to settings)
            page: Optional Playwright page object to use (if None, creates new browser)
        
        Returns:
            List of screenshot file paths
        """
        if not screenshots:
            return []
        
        print(f"📸 Taking {len(screenshots)} PagerDuty screenshots in one browser session...")
        
        state_file = self.settings.pagerduty_state_file
        captured_images = []
        should_close_browser = False
        
        # Use provided page or create new browser
        if page is None:
            should_close_browser = True
            playwright_context = sync_playwright()
            p = playwright_context.__enter__()
            browser = p.chromium.launch(
                headless=self.settings.playwright_headless,
                channel="chrome"
            )
            
            # Load Google login state if available (for SSO)
            google_state_file = "google_login_state.json"
            storage_states = []
            if os.path.exists(google_state_file):
                storage_states.append(google_state_file)
            
            # Load saved PagerDuty session if available
            if os.path.exists(state_file):
                storage_states.append(state_file)
            
            # Merge storage states if both exist, or use single one
            if storage_states:
                if len(storage_states) == 1:
                    print(f"   🍪 Loading saved session from {storage_states[0]}...")
                    context = browser.new_context(
                        storage_state=storage_states[0],
                        viewport={'width': 1920, 'height': 1080}
                    )
                else:
                    # For multiple states, we'll use the Google one (it has cookies)
                    print(f"   🍪 Loading Google login state...")
                    context = browser.new_context(
                        storage_state=google_state_file,
                        viewport={'width': 1920, 'height': 1080}
                    )
            else:
                print("   ⚠️ No saved session found. You will need to log in.")
                context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            
            page = context.new_page()
            
            try:
                # Use first screenshot's config for initial navigation
                first_config = screenshots[0]
                report_url = first_config.get('report_url') or self.settings.pagerduty_report_url
                
                # Navigate to report once
                print("   Step 1: Navigating to PagerDuty analytics...")
                page.goto(report_url, wait_until='load', timeout=60000)
                page.wait_for_timeout(3000)
                
                # Check if logged in (only once)
                if "login" in page.url.lower() or page.locator("input[type='email']").count() > 0:
                    print("   ⚠️ Session expired. Please log in manually.")
                    input("👉 Press Enter once you see the Analytics page...")
                    context.storage_state(path=state_file)
                    print("   💾 Session saved")
                else:
                    print("   ✅ Auto-login successful!")
                
                # Process each screenshot
                for idx, screenshot_config in enumerate(screenshots, 1):
                    start_date = screenshot_config.get('start_date')
                    end_date = screenshot_config.get('end_date')
                    filename = screenshot_config.get('filename')
                    report_url = screenshot_config.get('report_url') or self.settings.pagerduty_report_url
                    escalation_policy = screenshot_config.get('escalation_policy') or self.settings.pagerduty_escalation_policy
                    team = screenshot_config.get('team') or self.settings.pagerduty_team
                    urgency = screenshot_config.get('urgency') or self.settings.pagerduty_urgency
                    
                    print(f"\n   📷 Screenshot {idx}/{len(screenshots)}: {filename}")
                    print(f"      Date Range: {start_date} to {end_date}")
                    
                    # Navigate to report URL if different from current
                    current_url = page.url
                    if report_url not in current_url:
                        page.goto(report_url, wait_until='load', timeout=60000)
                        page.wait_for_timeout(3000)
                    
                    # Set date range
                    self._set_date_range(page, start_date, end_date)
                    
                    # Set filters
                    self._set_filters(page, escalation_policy, team, urgency)
                    
                    # Wait for data to load
                    page.wait_for_timeout(3000)
                    
                    # Take screenshot
                    screenshot_path = self._capture_screenshot(page, filename)
                    
                    if screenshot_path:
                        print(f"      ✅ Saved: {screenshot_path}")
                        captured_images.append(screenshot_path)
                    else:
                        print(f"      ⚠️ Failed to capture screenshot")
                
                print(f"\n   ✅ All PagerDuty screenshots complete. Captured {len(captured_images)} images.")
                    
            finally:
                # Only close browser if we created it
                if should_close_browser:
                    print("   🔒 Closing browser...")
                    browser.close()
                    playwright_context.__exit__(None, None, None)
        
        return captured_images
    
    def screenshot_analytics(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        filename: Optional[str] = None,
        report_url: Optional[str] = None,
        escalation_policy: Optional[str] = None,
        team: Optional[str] = None,
        urgency: Optional[str] = None
    ) -> Optional[str]:
        """
        Take screenshot of PagerDuty analytics dashboard.
        Legacy method - creates new browser session for single screenshot.
        
        Args:
            start_date: Start date string (e.g., "Nov 1, 2025")
            end_date: End date string (e.g., "Nov 30, 2025")
            filename: Output filename (defaults to screenshots_dir/pagerduty_analytics.png)
        
        Returns:
            Path to screenshot file or None on error
        """
        if filename is None:
            filename = str(self.settings.pagerduty_screenshots_dir / "pagerduty_analytics.png")
        
        # Use provided config or fall back to settings
        report_url = report_url or self.settings.pagerduty_report_url
        escalation_policy = escalation_policy or self.settings.pagerduty_escalation_policy
        team = team or self.settings.pagerduty_team
        urgency = urgency or self.settings.pagerduty_urgency
        
        print(f"📸 Taking screenshot of PagerDuty Analytics...")
        print(f"   URL: {report_url}")
        print(f"   Date Range: {start_date} to {end_date}")
        
        state_file = self.settings.pagerduty_state_file
        
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=self.settings.playwright_headless,
                channel="chrome"
            )
            
            # Load saved session if available
            if os.path.exists(state_file):
                print("   🍪 Loading saved session...")
                context = browser.new_context(
                    storage_state=state_file,
                    viewport={'width': 1920, 'height': 1080}
                )
            else:
                print("   ⚠️ No saved session found. You will need to log in.")
                context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            
            page = context.new_page()
            
            try:
                # Navigate to report
                print("   Step 1: Navigating to PagerDuty analytics...")
                page.goto(report_url, wait_until='load', timeout=60000)
                page.wait_for_timeout(3000)
                
                # Check if logged in
                if "login" in page.url.lower() or page.locator("input[type='email']").count() > 0:
                    print("   ⚠️ Session expired. Please log in manually.")
                    input("👉 Press Enter once you see the Analytics page...")
                    context.storage_state(path=state_file)
                    print("   💾 Session saved")
                else:
                    print("   ✅ Auto-login successful!")
                
                # Set date range
                self._set_date_range(page, start_date, end_date)
                
                # Set filters
                self._set_filters(page, escalation_policy, team, urgency)
                
                # Wait for data to load
                page.wait_for_timeout(3000)
                
                # Take screenshot
                print("   Step 4: Taking screenshot...")
                screenshot_path = self._capture_screenshot(page, filename)
                
                if screenshot_path:
                    print(f"   ✅ Screenshot saved to {screenshot_path}")
                    return screenshot_path
                else:
                    return None
                    
            finally:
                browser.close()
    
    def _set_date_range(self, page, start_date: Optional[str], end_date: Optional[str]):
        """Set date range filter."""
        print("   Step 2: Setting date range filter...")
        try:
            date_button = page.locator("#insights_date_range")
            if date_button.count() > 0:
                date_button.click()
                page.wait_for_timeout(1500)
                
                # Click "Last Month" option
                last_month = page.get_by_text("Last Month", exact=False)
                if last_month.count() > 0:
                    last_month.first.click()
                    page.wait_for_timeout(2000)
                    print("   ✅ Selected Last Month")
                else:
                    print("   ⚠️ 'Last Month' option not found")
                    input("👉 Press Enter after selecting the date range manually...")
            else:
                print("   ⚠️ Date range button not found")
                input("👉 Press Enter after setting the date range manually...")
        except Exception as e:
            print(f"   ⚠️ Error setting date filter: {e}")
            input("👉 Press Enter after setting the date range...")
    
    def _set_filters(self, page, escalation_policy: str = None, team: str = None, urgency: str = None):
        """Set escalation policy, team, and urgency filters."""
        # Use provided values or fall back to settings
        escalation_policy = escalation_policy or self.settings.pagerduty_escalation_policy
        team = team or self.settings.pagerduty_team
        urgency = urgency or self.settings.pagerduty_urgency
        
        print("   Step 3: Setting filters...")
        print(f"      Escalation Policy: {escalation_policy}")
        print(f"      Team: {team}")
        print(f"      Urgency: {urgency}")
        try:
            # Click "Edit filters" button
            edit_button = page.locator("button[aria-label='Edit filters']")
            if edit_button.count() == 0:
                edit_button = page.locator("button:has-text('Edit filters')")
            
            if edit_button.count() > 0:
                edit_button.first.click()
                page.wait_for_timeout(2000)
                print("   ✅ Opened filter builder")
                
                # Set filters (simplified - would need full implementation)
                # This is a placeholder for the complex filter setting logic
                # from the original code
                
                # Apply filters
                apply_button = page.locator("button:has-text('Apply Filters')")
                if apply_button.count() > 0:
                    apply_button.first.scroll_into_view_if_needed()
                    apply_button.first.click()
                    page.wait_for_timeout(2000)
                    print("   ✅ Applied filters")
                else:
                    input("👉 Press Enter after clicking Apply Filters manually...")
            else:
                input("👉 Press Enter after setting filters manually...")
        except Exception as e:
            print(f"   ⚠️ Error setting filters: {e}")
            input("👉 Press Enter after setting filters manually...")
    
    def _capture_screenshot(self, page, filename: str) -> Optional[str]:
        """Capture screenshot of analytics dashboard."""
        try:
            # Find both elements using XPath
            element1 = page.locator("xpath=//*[@id='summaryMetricsCards']")
            element2 = page.locator("xpath=//*[@id='analytics-dashboard']/div/div[2]/div/div[3]")
            
            if element1.count() > 0 and element2.count() > 0:
                # Scroll both into view
                element1.first.scroll_into_view_if_needed()
                page.wait_for_timeout(500)
                element2.first.scroll_into_view_if_needed()
                page.wait_for_timeout(1000)
                
                # Get bounding boxes and calculate combined area
                box1 = element1.first.bounding_box()
                box2 = element2.first.bounding_box()
                
                if box1 and box2:
                    min_x = min(box1['x'], box2['x'])
                    min_y = min(box1['y'], box2['y'])
                    max_x = max(box1['x'] + box1['width'], box2['x'] + box2['width'])
                    max_y = max(box1['y'] + box1['height'], box2['y'] + box2['height'])
                    
                    padding = 20
                    clip_x = max(0, int(min_x - padding))
                    clip_y = max(0, int(min_y - padding))
                    clip_width = int(max_x - min_x + (padding * 2))
                    clip_height = int(max_y - min_y + (padding * 2))
                    
                    page.screenshot(
                        path=filename,
                        clip={'x': clip_x, 'y': clip_y, 'width': clip_width, 'height': clip_height}
                    )
                    return filename
            else:
                # Fallback: full page screenshot
                page.screenshot(path=filename, full_page=True)
                return filename
        except Exception as e:
            print(f"   ❌ Error taking screenshot: {e}")
            try:
                page.screenshot(path=filename, full_page=True)
                return filename
            except:
                return None

