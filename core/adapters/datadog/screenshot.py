"""Datadog dashboard screenshot service using Playwright."""

import os
import time
import platform
from pathlib import Path
from typing import List, Optional
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError, Browser, Page

from datetime import datetime, timedelta
import pandas as pd
from core.adapters.datadog.client import DatadogClient
from core.utils import get_month_date_range, get_date_range_6_months_back, format_datadog_time_range, date_to_timestamp
from config.settings import get_settings
from core.services.screenshot_manager import DatadogScreenshotItem


class DatadogScreenshotService:
    """Service for taking screenshots of Datadog dashboards using Playwright."""
    
    def __init__(self, client: DatadogClient = None, settings=None):
        """
        Initialize Datadog screenshot service.
        
        Args:
            client: DatadogClient instance (creates new one if not provided)
            settings: Settings instance (defaults to global settings)
        """
        self.settings = settings or get_settings()
        self.client = client or DatadogClient(self.settings)
        self._browser: Optional[Browser] = None
        self._page: Optional[Page] = None
        self._logged_in = False
    
    def _ensure_logged_in(self, page: Page) -> bool:
        """
        Ensure user is logged in to Datadog. Reuses existing session if already logged in.
        Navigates to APM home first, then clicks "Sign in with Google" if needed.
        
        Args:
            page: Playwright page object
        
        Returns:
            True if logged in, False otherwise
        """
        if self._logged_in:
            return True
        
        # Navigate to APM home page first
        print("   🔐 Navigating to Datadog APM home...")
        max_retries = 2
        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    print(f"   Retry {attempt + 1}/{max_retries}...")
                page.goto("https://app.datadoghq.com/apm/home", wait_until='domcontentloaded', timeout=90000)
                page.wait_for_timeout(3000)
                break
            except Exception as e:
                if attempt < max_retries - 1:
                    print(f"   ⚠️  Navigation failed: {str(e)[:80]}")
                    print(f"   Retrying in 3 seconds...")
                    page.wait_for_timeout(3000)
                else:
                    print(f"   ⚠️  Could not reach APM home page after {max_retries} attempts")
                    return False
        
        # Check if login is required
        if self._needs_login(page):
            print("   🔐 Login required. Clicking 'Sign in with Google'...")
            login_success = self._login_with_google(page)
            if not login_success:
                print("   ⚠️  Google login failed or incomplete.")
                print("   👉 Please complete login manually in the browser")
                input("👉 Press Enter once you're logged in and see the Datadog home page...")
                self._logged_in = True
                return True
            else:
                self._logged_in = True
                return True
        else:
            # Already logged in
            print("   ✅ Already logged in to Datadog")
            self._logged_in = True
            return True
    
    def screenshot_all_datadog_content(
        self,
        screenshots: List[DatadogScreenshotItem],
        month: int,
        year: int,
        page=None
    ) -> List[str]:
        """
        Take screenshots of all Datadog content using a single browser session.
        Browser is only closed after all screenshots are complete.
        
        Args:
            screenshots: List of DatadogScreenshotItem instances (unified structure)
            month: Month number (1-12)
            year: Year (e.g., 2025)
            page: Optional Playwright page object to use (if None, creates new browser)
        
        Returns:
            List of saved screenshot file paths
        """
        all_screenshots = []
        should_close_browser = False
        playwright_context = None
        
        # Use provided page or create new browser
        if page is None:
            should_close_browser = True
            playwright_context = sync_playwright()
            p = playwright_context.__enter__()
            self._browser = p.chromium.launch(
                headless=False,
                channel="chrome"
            )
            
            # Load Google login state if available
            google_state_file = "google_login_state.json"
            if os.path.exists(google_state_file):
                print("   🍪 Loading Google login state...")
                context = self._browser.new_context(
                    storage_state=google_state_file,
                    viewport={'width': 1920, 'height': 1080}
                )
            else:
                context = self._browser.new_context(viewport={'width': 1920, 'height': 1080})
            
            self._page = context.new_page()
        else:
            self._page = page
            # Reset login flag when using provided page to ensure we check login
            self._logged_in = False
        
        try:
            # Login once at the start (with retry logic) - always check login
            try:
                print("   🔐 Ensuring Datadog login...")
                login_success = self._ensure_logged_in(self._page)
                if not login_success:
                    print("   ⚠️  Login check failed, but proceeding to try screenshots anyway...")
            except Exception as login_error:
                print(f"   ⚠️  Login check error: {str(login_error)[:100]}")
                print("   Proceeding to try screenshots anyway (may already be logged in)...")
            
            # Process each screenshot item
            for item in screenshots:
                if item.x_path:
                    # Widget screenshot
                    print(f"\n📸 Processing widget: {item.x_path[:50]}...")
                    if item.time_frames:
                        # Multiple time frames
                        item_screenshots = self._screenshot_widget_with_time_frames(
                            item=item,
                            month=month,
                            year=year
                        )
                        all_screenshots.extend(item_screenshots)
                    else:
                        # Single screenshot
                        _, end_date = get_month_date_range(month, year)
                        filename = item.filename or "widget.png"
                        filename_path = str(self.settings.datadog_screenshots_dir / filename)
                        result = self._screenshot_widget_internal(
                            dashboard_url=item.url,
                            widget_xpath=item.x_path,
                            start_date=get_month_date_range(month, year)[0],
                            end_date=end_date,
                            filename=filename_path
                        )
                        if result:
                            all_screenshots.append(result)
                else:
                    # Full dashboard screenshot
                    print(f"\n📸 Processing dashboard: {item.url[:60]}...")
                    filename = item.filename or "dashboard.png"
                    filename_path = str(self.settings.datadog_screenshots_dir / filename)
                    result = self._screenshot_dashboard_internal(
                        dashboard_url=item.url,
                        filename=filename_path,
                        wait_time=5000
                    )
                    if result:
                        all_screenshots.append(result)
            
        except Exception as e:
            print(f"   ❌ Error during screenshot process: {e}")
            import traceback
            traceback.print_exc()
        finally:
            # Only close browser if we created it
            if should_close_browser:
                print("\n   ⏸️  All screenshots complete. Browser will close in 5 seconds...")
                self._page.wait_for_timeout(5000)
                self._browser.close()
                playwright_context.__exit__(None, None, None)
            self._browser = None
            self._page = None
            self._logged_in = False
        
        return all_screenshots
    
    def _screenshot_widget_with_time_frames(
        self,
        item: DatadogScreenshotItem,
        month: int,
        year: int
    ) -> List[str]:
        """Take screenshots of a widget for each time frame."""
        saved_files = []
        _, end_date = get_month_date_range(month, year)
        
        for months in item.time_frames:
            # Calculate date range
            if months == 1:
                start_date, end_date_range = get_month_date_range(month, year)
                suffix = "1m"
            elif months == 6:
                start_date, end_date_range = get_date_range_6_months_back(end_date)
                suffix = "6m"
            else:
                dt_end = pd.to_datetime(end_date)
                dt_start = dt_end - timedelta(days=months * 30)
                start_date = dt_start.strftime('%Y-%m-%d')
                end_date_range = end_date
                suffix = f"{months}m"
            
            # Generate filename (only use suffix, no month/year)
            filename_template = item.filename or "widget_{suffix}.png"
            filename = filename_template.format(suffix=suffix)
            filename_path = str(self.settings.datadog_screenshots_dir / filename)
            
            print(f"   📷 Time frame: {months} month(s) -> {filename}")
            result = self._screenshot_widget_internal(
                dashboard_url=item.url,
                widget_xpath=item.x_path,
                start_date=start_date,
                end_date=end_date_range,
                filename=filename_path
            )
            if result:
                saved_files.append(result)
        
        return saved_files
    
    def _screenshot_dashboard_internal(
        self,
        dashboard_url: str,
        filename: str,
        wait_time: int = 5000
    ) -> Optional[str]:
        """Internal method to take dashboard screenshot (assumes already logged in)."""
        print(f"   📷 Taking screenshot: {filename}")
        
        try:
            # Navigate with retry
            max_retries = 2
            for attempt in range(max_retries):
                try:
                    self._page.goto(dashboard_url, wait_until='domcontentloaded', timeout=90000)
                    self._page.wait_for_timeout(3000)
                    self._page.wait_for_timeout(wait_time)
                    break
                except Exception as nav_error:
                    if attempt < max_retries - 1:
                        print(f"   ⚠️  Navigation attempt {attempt + 1} failed, retrying...")
                        self._page.wait_for_timeout(3000)
                    else:
                        raise
            
            self._page.screenshot(path=filename, full_page=True)
            print(f"   ✅ Saved: {filename}")
            return filename
        except Exception as e:
            print(f"   ❌ Error: {e}")
            return None
    
    def _screenshot_widget_internal(
        self,
        dashboard_url: str,
        widget_xpath: str,
        start_date: str,
        end_date: str,
        filename: str
    ) -> Optional[str]:
        """Internal method to take widget screenshot (assumes already logged in)."""
        try:
            # Convert dates to timestamps
            from_ts = date_to_timestamp(start_date)
            to_ts = date_to_timestamp(end_date)
            
            # Parse URL and preserve all existing parameters, only update timestamps
            from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
            
            parsed_url = urlparse(dashboard_url)
            query_params = parse_qs(parsed_url.query)
            
            # Only update timestamp parameters, preserve everything else
            query_params['from_ts'] = [str(from_ts)]
            query_params['to_ts'] = [str(to_ts)]
            
            # Ensure these parameters exist (add if not present)
            if 'fromUser' not in query_params:
                query_params['fromUser'] = ['true']
            if 'refresh_mode' not in query_params:
                query_params['refresh_mode'] = ['sliding']
            if 'live' not in query_params:
                query_params['live'] = ['true']
            
            # Reconstruct URL preserving all parameters
            new_query = urlencode(query_params, doseq=True)
            dashboard_url_with_time = urlunparse((
                parsed_url.scheme,
                parsed_url.netloc,
                parsed_url.path,
                parsed_url.params,
                new_query,
                parsed_url.fragment
            ))
            
            print(f"      Setting time range: {start_date} to {end_date}")
            print(f"      Timestamps: from_ts={from_ts}, to_ts={to_ts}")
            print(f"      URL: {dashboard_url_with_time[:120]}...")

            # Navigate to dashboard with updated timestamp parameters (with retry)
            max_retries = 2
            for attempt in range(max_retries):
                try:
                    self._page.goto(dashboard_url_with_time, wait_until='domcontentloaded', timeout=90000)
                    self._page.wait_for_timeout(5000)  # Wait for dashboard to load with new time range
                    break
                except Exception as nav_error:
                    if attempt < max_retries - 1:
                        print(f"      ⚠️  Navigation attempt {attempt + 1} failed, retrying...")
                        self._page.wait_for_timeout(3000)
                    else:
                        print(f"      ❌ Navigation failed after {max_retries} attempts")
                        raise
            
            # Wait for widget and screenshot
            widget = self._page.locator(f"xpath={widget_xpath}")
            try:
                widget.wait_for(state="visible", timeout=10000)
            except PlaywrightTimeoutError:
                print(f"      ⚠️  Widget not found")
                return None
            
            self._page.wait_for_timeout(2000)
            widget.screenshot(path=filename)
            print(f"      ✅ Saved: {filename}")
            return filename
            
        except Exception as e:
            print(f"      ❌ Error: {e}")
            return None
    
    # Legacy methods for backward compatibility (create new browser session each time)
    def screenshot_dashboard(
        self,
        dashboard_id: str,
        filename: Optional[str] = None,
        wait_time: int = 5000
    ) -> Optional[str]:
        """Legacy method - creates new browser session."""
        if filename is None:
            filename = str(self.settings.datadog_screenshots_dir / f"dashboard_{dashboard_id}.png")
        
        dashboard_url = f"{self.client.base_url}/dashboard/{dashboard_id}"
        print(f"📸 Taking screenshot of Datadog dashboard: {dashboard_id}")
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False, channel="chrome")
            context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = context.new_page()
            
            try:
                if not self._ensure_logged_in(page):
                    return None
                
                page.goto(dashboard_url, wait_until='domcontentloaded', timeout=60000)
                page.wait_for_timeout(3000 + wait_time)
                page.screenshot(path=filename, full_page=True)
                print(f"   ✅ Screenshot saved to {filename}")
                return filename
            except Exception as e:
                print(f"   ❌ Error: {e}")
                return None
            finally:
                page.wait_for_timeout(5000)
                browser.close()
    
    def screenshot_widget_with_time_range(
        self,
        dashboard_url: str,
        widget_xpath: str,
        time_input_xpath: str,
        start_date: str,
        end_date: str,
        filename: Optional[str] = None,
        month: Optional[int] = None,
        year: Optional[int] = None
    ) -> Optional[str]:
        """Legacy method - creates new browser session."""
        if filename is None:
            suffix = f"_{month}_{year}" if month and year else ""
            filename = str(self.settings.datadog_screenshots_dir / f"secor_widget{suffix}.png")
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False, channel="chrome")
            context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = context.new_page()
            
            try:
                if not self._ensure_logged_in(page):
                    return None
                
                return self._screenshot_widget_internal(
                    dashboard_url, widget_xpath, time_input_xpath,
                    start_date, end_date, filename
                )
            except Exception as e:
                print(f"   ❌ Error: {e}")
                return None
            finally:
                page.wait_for_timeout(5000)
                browser.close()
    
    def screenshot_dashboard_widgets(
        self,
        dashboard_config,
        month: int,
        year: int
    ) -> List[str]:
        """Legacy method - creates new browser session."""
        # This will be called per dashboard, but we want to batch them
        # For now, use the internal method with a new session
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False, channel="chrome")
            context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = context.new_page()
            self._page = page  # Temporarily set for internal methods
            
            try:
                if not self._ensure_logged_in(page):
                    return []
                
                return self._screenshot_dashboard_widgets_internal(dashboard_config, month, year)
            except Exception as e:
                print(f"   ❌ Error: {e}")
                return []
            finally:
                page.wait_for_timeout(5000)
                browser.close()
                self._page = None
    
    def _needs_login(self, page) -> bool:
        """Check if login is required."""
        current_url = page.url.lower()
        if "login" in current_url or "signin" in current_url:
            return True
        
        login_selectors = [
            "input[type='email']",
            "input[name='email']",
            "button:has-text('Sign in with Google')",
            "//*[@id='react-app']/div/div[2]/div[2]/div[2]/form/button"
        ]
        
        for selector in login_selectors:
            try:
                if selector.startswith("//"):
                    if page.locator(f"xpath={selector}").count() > 0:
                        return True
                else:
                    if page.locator(selector).count() > 0:
                        return True
            except:
                continue
        
        return False
    
    def _login_with_google(self, page) -> bool:
        """Handle Google login flow for Datadog."""
        try:
            print("   Looking for 'Sign in with Google' button...")
            # Try multiple selectors to find the Google sign-in button
            google_signin_button = None
            
            # Try by text first (most reliable)
            google_signin_button = page.locator("button:has-text('Sign in with Google')")
            if google_signin_button.count() == 0:
                # Try by XPath
                google_signin_button = page.locator("xpath=//*[@id='react-app']/div/div[2]/div[2]/div[2]/form/button")
            if google_signin_button.count() == 0:
                # Try any button containing "Google"
                google_signin_button = page.locator("button:has-text('Google')")
            if google_signin_button.count() == 0:
                # Try link
                google_signin_button = page.locator("a:has-text('Sign in with Google')")
            
            if google_signin_button.count() == 0:
                print("   ⚠️  Google sign-in button not found")
                print("   Current URL:", page.url)
                print("   👉 Please click 'Sign in with Google' manually")
                input("👉 Press Enter after clicking 'Sign in with Google'...")
            else:
                print("   ✅ Found 'Sign in with Google' button, clicking...")
                google_signin_button.first.click()
                page.wait_for_timeout(3000)
            
            print("   Step 2: Waiting for Google sign-in page...")
            page.wait_for_timeout(2000)
            
            if "accounts.google.com" not in page.url:
                try:
                    page.wait_for_url("**/accounts.google.com/**", timeout=10000)
                except PlaywrightTimeoutError:
                    print("   ⚠️  Did not navigate to Google sign-in page")
                    return False
            
            print("   Filling email...")
            email_input = page.locator("xpath=//*[@id='yDmH0d']/c-wiz/main/div[2]/div/div/div[1]/form/span/section/div/div/div[1]/div[1]//input")
            if email_input.count() == 0:
                email_input = page.locator("input[type='email']")
            if email_input.count() == 0:
                email_input = page.locator("#identifierId")
            
            if email_input.count() == 0:
                print("   ⚠️  Email input field not found")
                return False
            
            if not self.settings.datadog_google_email:
                print("   ⚠️  DATADOG_GOOGLE_EMAIL not set in .env file")
                return False
            
            email_input.fill(self.settings.datadog_google_email)
            page.wait_for_timeout(1000)
            
            print("   Clicking Next after email...")
            next_button = page.locator("xpath=//*[@id='identifierNext']/div/button/div[3]")
            if next_button.count() == 0:
                next_button = page.locator("#identifierNext")
            
            if next_button.count() == 0:
                print("   ⚠️  Next button not found after email")
                return False
            
            next_button.click()
            page.wait_for_timeout(3000)
            
            print("   Step 3: Filling password...")
            password_input = page.locator("xpath=//*[@id='password']/div[1]/div/div[1]/input")
            if password_input.count() == 0:
                password_input = page.locator("input[type='password']")
            if password_input.count() == 0:
                password_input = page.locator("#password input")
            
            if password_input.count() == 0:
                print("   ⚠️  Password input field not found")
                return False
            
            if not self.settings.datadog_google_password:
                print("   ⚠️  DATADOG_GOOGLE_PASSWORD not set in .env file")
                return False
            
            password_input.fill(self.settings.datadog_google_password)
            page.wait_for_timeout(1000)
            
            print("   Clicking Next after password...")
            password_next_button = page.locator("button:has-text('Next')")
            if password_next_button.count() == 0:
                password_next_button = page.locator("#passwordNext")
            
            if password_next_button.count() > 0:
                password_next_button.click()
                print("   ⏳ Waiting for navigation after password submission...")
                page.wait_for_timeout(3000)
            
            print("   Step 4: Waiting for 2FA verification...")
            print("   👉 Please complete 2FA verification in the browser window")
            print("   ⏳ Waiting for Datadog home page (app.datadoghq.com)...")
            print("   ⏳ Checking login status every 5 seconds...")
            
            max_wait_time = 300
            check_interval = 5
            elapsed_time = 0
            
            while elapsed_time < max_wait_time:
                time.sleep(check_interval)
                elapsed_time += check_interval
                
                current_url = page.url.lower()
                
                # Check if we're on Datadog (not on Google anymore)
                if "accounts.google.com" not in current_url and "app.datadoghq.com" in current_url:
                    print(f"   ✅ Detected Datadog page! (took {elapsed_time} seconds)")
                    print(f"   ✅ Login successful! Proceeding...")
                    page.wait_for_timeout(2000)
                    return True
                
                # Check for errors
                error_selectors = [
                    "div:has-text('Wrong password')",
                    "div:has-text('Couldn't sign you in')"
                ]
                for error_selector in error_selectors:
                    try:
                        if page.locator(error_selector).count() > 0:
                            print(f"   ❌ Login error detected")
                            return False
                    except:
                        pass
                
                if elapsed_time % 15 == 0:
                    print(f"   ⏳ Still waiting... ({elapsed_time}s / {max_wait_time}s)")
                    print(f"      Current URL: {current_url[:80]}...")
            
            print(f"   ⚠️  Timeout waiting for login ({max_wait_time}s)")
            return False
            
        except Exception as e:
            print(f"   ❌ Error during Google login: {e}")
            import traceback
            traceback.print_exc()
            return False
