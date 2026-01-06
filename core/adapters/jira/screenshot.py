"""Jira dashboard screenshot service."""

import os
from typing import List, Optional
from playwright.sync_api import sync_playwright
from config.settings import get_settings


class JiraScreenshotService:
    """Service for taking screenshots of Jira dashboards."""
    
    def __init__(self, settings=None):
        """
        Initialize screenshot service.
        
        Args:
            settings: Settings instance (defaults to global settings)
        """
        self.settings = settings or get_settings()
    
    def screenshot_dashboard(self, dashboard_id: str = None, page=None) -> List[str]:
        """
        Take screenshots of Jira Analytics dashboard graphs.
        
        Args:
            dashboard_id: Dashboard ID (defaults to settings value)
            page: Optional Playwright page object to use (if None, creates new browser)
        
        Returns:
            List of screenshot file paths
        """
        if dashboard_id is None:
            dashboard_id = self.settings.jira_dashboard_id
        
        print("📸 Taking screenshots of Jira Analytics graphs...")
        dashboard_url = f"{self.settings.jira_url}/jira/dashboards/{dashboard_id}"
        print(f"   URL: {dashboard_url}")
        
        captured_images = []
        should_close_browser = False
        browser = None
        playwright_context = None
        
        # Use provided page or create new browser
        if page is None:
            should_close_browser = True
            playwright_context = sync_playwright()
            p = playwright_context.__enter__()
            browser = p.chromium.launch(
                headless=self.settings.playwright_headless,
                channel="chrome"
            )
            context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = context.new_page()
        
        try:
            # Navigate to dashboard
            print("   Navigating to dashboard...")
            page.goto(dashboard_url, wait_until='domcontentloaded', timeout=60000)
            page.wait_for_timeout(3000)
            
            # Check current URL to see if we're on login page
            current_url = page.url.lower()
            print(f"   Current URL: {current_url[:80]}...")
            
            # Check if login is required
            needs_login = "login" in current_url or "atlassian" in current_url or "id.atlassian.com" in current_url
            
            login_selectors = [
                "input[type='email']",
                "input[name='email']", 
                "input[id='username']",
                "input[id='login-form-username']",
                "input[placeholder*='email' i]",
                "input[placeholder*='username' i]",
                "#username",
                "input[data-testid='username']"
            ]
            
            email_input = None
            if not needs_login:
                # Check if login fields are present on the page
                for selector in login_selectors:
                    try:
                        locator = page.locator(selector)
                        if locator.count() > 0:
                            locator.first.wait_for(state='visible', timeout=2000)
                            email_input = locator.first
                            needs_login = True
                            print(f"   Found email input with selector: {selector}")
                            break
                    except Exception:
                        continue
            
            if needs_login:
                print("   🔐 Login required. Attempting to log in...")
                email = self.settings.jira_email
                password = self.settings.jira_password
                
                if not email or not password:
                    print("   ❌ JIRA_EMAIL and JIRA_PASSWORD not found in .env file")
                    print("   Please add them to your .env file:")
                    print("   JIRA_EMAIL=your-email@example.com")
                    print("   JIRA_PASSWORD=your-password")
                    if should_close_browser and browser:
                        browser.close()
                    return []
                
                # Fill in email/username
                email_filled = False
                if email_input:
                    try:
                        email_input.scroll_into_view_if_needed()
                        email_input.click(click_count=3)  # Triple click to select all
                        page.wait_for_timeout(200)
                        email_input.fill(email)
                        page.wait_for_timeout(500)
                        # Verify it was filled
                        value = email_input.input_value()
                        if value:
                            print(f"   ✅ Entered email: {email[:3]}***")
                            email_filled = True
                        else:
                            # Try typing instead
                            email_input.type(email, delay=50)
                            page.wait_for_timeout(500)
                            email_filled = True
                    except Exception as e:
                        print(f"   ⚠️ Error with email_input object: {e}")
                
                if not email_filled:
                    # Fallback: try all selectors again
                    for selector in login_selectors:
                        try:
                            locator = page.locator(selector).first
                            locator.wait_for(state='visible', timeout=3000)
                            locator.scroll_into_view_if_needed()
                            locator.click(click_count=3)
                            page.wait_for_timeout(200)
                            locator.fill(email)
                            page.wait_for_timeout(500)
                            # Verify
                            value = locator.input_value()
                            if value:
                                print(f"   ✅ Entered email using fallback: {selector}")
                                email_filled = True
                                break
                        except Exception as e:
                            print(f"   ⚠️ Failed with {selector}: {e}")
                            continue
                
                if not email_filled:
                    print("   ❌ Could not fill email field. Please check the selectors.")
                
                # Click continue/next button if present (Atlassian login flow)
                continue_buttons = [
                    "button:has-text('Continue')",
                    "button:has-text('Next')",
                    "button[id='login-submit']",
                    "input[id='login-submit']",
                    "button[type='submit']:has-text('Continue')",
                    "button[type='submit']:has-text('Next')"
                ]
                for btn_selector in continue_buttons:
                    try:
                        btn = page.locator(btn_selector).first
                        if btn.is_visible():
                            btn.click()
                            print(f"   ✅ Clicked continue button")
                            page.wait_for_timeout(3000)  # Wait for password field to appear
                            break
                    except Exception:
                        continue
                
                # Fill in password - wait for it to appear
                page.wait_for_timeout(2000)  # Wait for password field to appear after clicking continue
                password_selectors = [
                    "input[type='password']",
                    "input[id='password']",
                    "input[name='password']",
                    "#password",
                    "input[placeholder*='password' i]",
                    "input[data-testid='password']"
                ]
                password_filled = False
                for selector in password_selectors:
                    try:
                        pwd_input = page.locator(selector).first
                        pwd_input.wait_for(state='visible', timeout=5000)
                        pwd_input.scroll_into_view_if_needed()
                        pwd_input.click(click_count=3)
                        page.wait_for_timeout(200)
                        pwd_input.fill(password)
                        page.wait_for_timeout(500)
                        # Verify
                        value = pwd_input.input_value()
                        if value:
                            print("   ✅ Entered password")
                            password_filled = True
                            break
                        else:
                            # Try typing instead
                            pwd_input.type(password, delay=50)
                            page.wait_for_timeout(500)
                            password_filled = True
                            break
                    except Exception as e:
                        print(f"   ⚠️ Failed password selector {selector}: {e}")
                        continue
                
                if not password_filled:
                    print("   ⚠️ Could not find password field, trying keyboard input...")
                    # Try typing password directly (focus should be on password field)
                    try:
                        page.keyboard.type(password, delay=50)
                        page.wait_for_timeout(500)
                        password_filled = True
                    except Exception as e:
                        print(f"   ❌ Keyboard input also failed: {e}")
                
                # Click login/submit button
                submit_buttons = [
                    "button:has-text('Log in')",
                    "button:has-text('Sign in')",
                    "button[id='login-submit']",
                    "input[id='login-submit']",
                    "button[type='submit']",
                    "button[type='submit']:has-text('Log in')",
                    "button[type='submit']:has-text('Sign in')"
                ]
                for btn_selector in submit_buttons:
                    try:
                        btn = page.locator(btn_selector).first
                        if btn.is_visible():
                            btn.click()
                            print("   ✅ Clicked login button")
                            page.wait_for_timeout(5000)
                            break
                    except Exception:
                        continue
                
                print("   ✅ Login submitted, waiting for redirect...")
                # Wait for navigation to dashboard after login
                try:
                    page.wait_for_url(f"**/dashboards/{dashboard_id}**", timeout=60000)
                    print("   ✅ Navigated to dashboard")
                except Exception as e:
                    print(f"   ⚠️ URL wait timeout, checking current URL: {page.url}")
                    # If URL wait fails, at least wait for page load
                    page.wait_for_load_state('load', timeout=30000)
            
            # Wait for dashboard content to appear (runs whether login was needed or not)
            print("   Waiting for dashboard to load...")
            dashboard_loaded = False
            dashboard_selectors = [
                "#dashboard-content",
                "[data-testid='dashboard-content']",
                ".dashboard-content",
                "div[id='13291']",  # Dashboard gadget container
                "div[class*='dashboard']",
            ]
            
            print("   🔍 Checking for dashboard elements...")
            for selector in dashboard_selectors:
                try:
                    print(f"   Trying selector: {selector}")
                    page.wait_for_selector(selector, timeout=5000, state='visible')
                    print(f"   ✅ Dashboard container loaded (found: {selector})")
                    dashboard_loaded = True
                    break
                except Exception as e:
                    print(f"   ⚠️ Selector {selector} not found: {type(e).__name__}")
                    continue
            
            if not dashboard_loaded:
                print("   ⚠️ Dashboard elements not found, proceeding anyway...")
                print(f"   Current URL: {page.url}")
                print(f"   Page title: {page.title()}")
            
            # Wait for the iframe to load and get frame locator
            print("   🔍 Waiting for dashboard iframe to load...")
            iframe_loaded = False
            iframe_selectors = [
                "iframe[id*='eazybi']",
                "iframe[class='ap-iframe']",
                "iframe[name*='dashboard-gadget']",
                "iframe"
            ]
            
            iframe_frame_locator = None
            for selector in iframe_selectors:
                try:
                    iframe_locator = page.locator(selector)
                    if iframe_locator.count() > 0:
                        # Use frame_locator() to get a FrameLocator for interacting with iframe content
                        iframe_frame_locator = page.frame_locator(selector)
                        print(f"   ✅ Found iframe with selector: {selector}")
                        # Wait for iframe to be attached and loaded
                        page.wait_for_timeout(2000)
                        iframe_loaded = True
                        break
                except Exception as e:
                    print(f"   ⚠️ Iframe selector {selector} not found: {type(e).__name__}")
                    continue
            
            if not iframe_loaded:
                print("   ⚠️ Dashboard iframe not found, trying to proceed...")
                page.wait_for_timeout(5000)
            
            # Wait for filter buttons to be available (inside iframe)
            print("   🔍 Waiting for filter buttons to load...")
            filter_buttons_loaded = False
            # Use frame_locator if available, otherwise use main page
            target_frame = iframe_frame_locator if iframe_frame_locator else None
            
            try:
                # Wait for dashboard_pages container
                if target_frame:
                    target_frame.locator("#dashboard_pages").wait_for(state='visible', timeout=10000)
                else:
                    page.wait_for_selector("#dashboard_pages", timeout=10000, state='visible')
                print("   ✅ Filter buttons container found")
                
                # Wait a bit more for buttons to be interactive
                page.wait_for_timeout(2000)
                
                # Check if buttons are present
                if target_frame:
                    buttons = target_frame.locator("#dashboard_pages button")
                else:
                    buttons = page.locator("#dashboard_pages button")
                button_count = buttons.count()
                if button_count > 0:
                    print(f"   ✅ Found {button_count} filter buttons")
                    filter_buttons_loaded = True
                    
                    # Print available filters for debugging
                    for i in range(min(button_count, 4)):
                        try:
                            btn = buttons.nth(i)
                            text = btn.locator("span").first.inner_text() if btn.locator("span").count() > 0 else btn.inner_text()
                            dimension = btn.get_attribute("data-dimension") or "N/A"
                            print(f"      Filter {i+1}: {text} (dimension: {dimension})")
                        except:
                            pass
                else:
                    print("   ⚠️ No filter buttons found in #dashboard_pages")
            except Exception as e:
                print(f"   ⚠️ Filter buttons not found: {e}")
                print(f"   Current page context: {'iframe' if target_frame else 'main page'}")
            
            # Give dashboard time to render graphs
            print("   ⏳ Waiting for graphs to render...")
            page.wait_for_timeout(5000)
            print("   ✅ Wait complete")
            
            # Close error dialog if present (check both main page and iframe)
            print("   🔍 Checking for error dialogs...")
            # Check main page
            try:
                close_button = page.locator("dialog.eazy_dialog button.aui-button:has-text('Close')")
                if close_button.count() > 0:
                    close_button.first.click()
                    print("   ✅ Closed error dialog on main page")
                    page.wait_for_timeout(1000)
            except Exception:
                pass
            
            # Check iframe if available
            if target_frame:
                try:
                    close_button = target_frame.locator("dialog.eazy_dialog button.aui-button:has-text('Close')")
                    if close_button.count() > 0:
                        close_button.first.click()
                        print("   ✅ Closed error dialog in iframe")
                        page.wait_for_timeout(1000)
                except Exception:
                    pass
            
            # Set filter to Analytics if needed (inside iframe)
            print("   🔧 Setting filter to Analytics...")
            try:
                search_frame = target_frame if target_frame else page
                
                # Step 1: Find and click "All Streams" button to open dropdown
                print("   🔍 Looking for 'All Streams' filter button...")
                stream_button = None
                
                # Try multiple methods to find the Stream filter button
                # Method 1: Try by text "All Streams"
                stream_button = search_frame.locator("button:has-text('All Streams')")
                if stream_button.count() == 0:
                    # Method 2: Try by data-dimension="Stream"
                    stream_button = search_frame.locator("#dashboard_pages button[data-dimension='Stream']")
                if stream_button.count() == 0:
                    # Method 3: Try XPath for first filter
                    stream_button = search_frame.locator("xpath=//*[@id='dashboard_report_c8']/div[2]/div[2]/div[1]")
                if stream_button.count() == 0:
                    # Method 4: Try any button containing "Stream"
                    stream_button = search_frame.locator("button:has-text('Stream')")
                
                if stream_button.count() > 0:
                    current_text = stream_button.first.inner_text()
                    print(f"   ✅ Found Stream filter button: '{current_text}'")
                    
                    # Check if it's already set to Analytics
                    if "Analytics" in current_text:
                        print("   ℹ️ Analytics filter already selected")
                    else:
                        # Click to open dropdown
                        print("   🖱️ Clicking Stream filter to open dropdown...")
                        stream_button.first.click()
                        page.wait_for_timeout(1500)  # Wait for dropdown to appear
                        
                        # Step 2: Select Analytics option using provided XPath selectors
                        print("   🔍 Looking for Analytics option in dropdown...")
                        analytics_option = None
                        
                        # Try the specific XPath selectors provided
                        analytics_option = search_frame.locator("xpath=//*[@id='page_member_c23109']")
                        if analytics_option.count() == 0:
                            analytics_option = search_frame.locator("xpath=//*[@id='ui-id-3']")
                        if analytics_option.count() == 0:
                            analytics_option = search_frame.locator("xpath=//*[@id='ui-id-1']")
                        if analytics_option.count() == 0:
                            # Fallback: Try by text "Analytics"
                            analytics_option = search_frame.locator("a:has-text('Analytics'), button:has-text('Analytics'), li:has-text('Analytics'), *:has-text('Analytics')")
                        if analytics_option.count() == 0:
                            # Try finding by ID pattern
                            analytics_option = search_frame.locator("[id*='page_member'], [id*='ui-id']")
                            # Check each one for Analytics text
                            for i in range(min(analytics_option.count(), 10)):
                                item = analytics_option.nth(i)
                                try:
                                    item_text = item.inner_text()
                                    if "Analytics" in item_text:
                                        analytics_option = item
                                        break
                                except:
                                    continue
                        
                        if analytics_option and analytics_option.count() > 0:
                            print("   ✅ Found Analytics option, clicking...")
                            analytics_option.first.click()
                            print("   ✅ Selected Analytics from dropdown")
                            page.wait_for_timeout(2000)  # Wait for filter to apply
                        else:
                            print("   ⚠️ Analytics option not found in dropdown")
                            print("   Trying to find any clickable element with 'Analytics' text...")
                            # Last resort: search all visible elements
                            all_elements = search_frame.locator("*:visible")
                            for i in range(min(all_elements.count(), 50)):
                                try:
                                    elem = all_elements.nth(i)
                                    text = elem.inner_text()
                                    if "Analytics" in text and len(text) < 50:  # Short text likely to be a menu item
                                        print(f"   Found potential Analytics element: {text}")
                                        elem.click()
                                        page.wait_for_timeout(2000)
                                        break
                                except:
                                    continue
                else:
                    print("   ⚠️ Stream filter button not found")
                    print("   Trying alternative selectors...")
                    # Try the first filter XPath as fallback
                    first_filter = search_frame.locator("xpath=//*[@id='dashboard_report_c8']/div[2]/div[2]/div[1]")
                    if first_filter.count() > 0:
                        print("   ✅ Found filter using XPath, clicking...")
                        first_filter.first.click()
                        page.wait_for_timeout(1500)
                        # Try to select Analytics
                        analytics_option = search_frame.locator("xpath=//*[@id='page_member_c23109']")
                        if analytics_option.count() == 0:
                            analytics_option = search_frame.locator("xpath=//*[@id='ui-id-3']")
                        if analytics_option.count() == 0:
                            analytics_option = search_frame.locator("xpath=//*[@id='ui-id-1']")
                        if analytics_option.count() > 0:
                            analytics_option.first.click()
                            print("   ✅ Selected Analytics")
                            page.wait_for_timeout(2000)
                        
            except Exception as e:
                print(f"   ⚠️ Error setting filter: {e}")
                import traceback
                print(f"   Traceback: {traceback.format_exc()}")
            
            # Take screenshots of graphs
            print("   📸 Starting screenshot capture...")
            target_graphs = [
                ("Customer reported bugs by severity", "jira_customer_bugs_by_severity.png"),
                ("SLA breached customer bugs", "jira_sla_breached_customer_bugs.png")
            ]
            
            # Use iframe context for finding graphs (they're inside the iframe)
            graph_search_frame = target_frame if target_frame else None
            
            # First, let's see what SVGs are available on the page
            print("   🔍 Scanning for available charts/graphs on page...")
            try:
                if graph_search_frame:
                    all_svgs = graph_search_frame.locator("svg").all()
                else:
                    all_svgs = page.locator("svg").all()
                print(f"   Found {len(all_svgs)} SVG elements on the page")
                if len(all_svgs) > 0:
                    # Print first few SVG aria-labels or titles
                    for i, svg in enumerate(all_svgs[:5]):
                        try:
                            aria_label = svg.get_attribute("aria-label") or "No aria-label"
                            print(f"   SVG {i+1}: {aria_label[:80]}")
                        except:
                            pass
            except Exception as e:
                print(f"   ⚠️ Could not scan for SVGs: {e}")
            
            for graph_title, filename in target_graphs:
                try:
                    print(f"\n   📊 Capturing: {graph_title}")
                    svg = None
                    search_frame = graph_search_frame if graph_search_frame else page
                    
                    # Method 1: Try to find SVG by aria-label
                    print(f"      Trying aria-label selector...")
                    svg = search_frame.locator(f"svg[aria-label='{graph_title}']")
                    if svg.count() > 0:
                        print(f"      ✅ Found by aria-label")
                    else:
                        # Method 2: Find by text and locate nearby SVG
                        print(f"      Trying text-based search...")
                        title_elem = search_frame.locator(f"text='{graph_title}'")
                        if title_elem.count() > 0:
                            print(f"      Found text element, looking for nearby SVG...")
                            parent = title_elem.first.locator("xpath=ancestor::div[contains(@class, 'gadget') or contains(@class, 'dashboard')]")
                            if parent.count() > 0:
                                svg = parent.first.locator("svg.highcharts-root, svg").first
                                if svg.count() > 0:
                                    print(f"      ✅ Found SVG near text")
                        
                        # Method 3: Try partial text match using regex
                        if svg is None or svg.count() == 0:
                            print(f"      Trying partial text match...")
                            first_word = graph_title.split()[0]
                            # Use text with regex for partial matching
                            title_elem = search_frame.locator(f"text=/.*{first_word}.*/i")
                            if title_elem.count() > 0:
                                parent = title_elem.first.locator("xpath=ancestor::div[contains(@class, 'gadget') or contains(@class, 'dashboard')]")
                                if parent.count() > 0:
                                    svg = parent.first.locator("svg.highcharts-root, svg").first
                                    if svg.count() > 0:
                                        print(f"      ✅ Found SVG with partial match")
                    
                    if svg and svg.count() > 0:
                        print(f"      Scrolling to graph...")
                        svg.first.scroll_into_view_if_needed()
                        page.wait_for_timeout(2000)
                        print(f"      Taking screenshot...")
                        # Save to jira subdirectory
                        screenshot_path = self.settings.jira_screenshots_dir / filename
                        svg.first.screenshot(path=str(screenshot_path))
                        captured_images.append(str(screenshot_path))
                        print(f"   ✅ Saved {screenshot_path}")
                    else:
                        print(f"   ⚠️ Could not find graph: {graph_title}")
                        print(f"      Tried: aria-label, text search, partial match")
                        
                except Exception as e:
                    print(f"   ❌ Error capturing {graph_title}: {e}")
                    import traceback
                    print(f"   Traceback: {traceback.format_exc()}")
            
            print(f"\n   ✅ Screenshot capture complete. Captured {len(captured_images)} images.")
            
        finally:
            # Only close browser if we created it
            if should_close_browser and browser:
                print("   🔒 Closing browser...")
                browser.close()
                if playwright_context:
                    playwright_context.__exit__(None, None, None)
        
        return captured_images
    
    def _needs_login(self, page) -> bool:
        """Check if login is required."""
        current_url = page.url.lower()
        needs_login = "login" in current_url or "atlassian" in current_url or "id.atlassian.com" in current_url
        
        login_selectors = [
            "input[type='email']",
            "input[name='email']", 
            "input[id='username']",
            "input[id='login-form-username']",
            "input[placeholder*='email' i]",
            "input[placeholder*='username' i]",
            "#username",
            "input[data-testid='username']"
        ]
        
        if not needs_login:
            # Check if login fields are present on the page
            for selector in login_selectors:
                try:
                    locator = page.locator(selector)
                    if locator.count() > 0:
                        needs_login = True
                        break
                except Exception:
                    continue
        
        return needs_login
    
    def _perform_login(self, page):
        """Perform login to Jira."""
        current_url = page.url.lower()
        needs_login = "login" in current_url or "atlassian" in current_url or "id.atlassian.com" in current_url
        
        login_selectors = [
            "input[type='email']",
            "input[name='email']", 
            "input[id='username']",
            "input[id='login-form-username']",
            "input[placeholder*='email' i]",
            "input[placeholder*='username' i]",
            "#username",
            "input[data-testid='username']"
        ]
        
        email_input = None
        if not needs_login:
            # Check if login fields are present on the page
            for selector in login_selectors:
                try:
                    locator = page.locator(selector)
                    if locator.count() > 0:
                        locator.first.wait_for(state='visible', timeout=2000)
                        email_input = locator.first
                        needs_login = True
                        print(f"   Found email input with selector: {selector}")
                        break
                except Exception:
                    continue
        
        if needs_login:
            print("   🔐 Login required. Attempting to log in...")
            email = self.settings.jira_email
            password = self.settings.jira_password
            
            if not email or not password:
                print("   ❌ JIRA_EMAIL and JIRA_PASSWORD not found in .env file")
                print("   Please add them to your .env file:")
                print("   JIRA_EMAIL=your-email@example.com")
                print("   JIRA_PASSWORD=your-password")
                input("👉 Please log in manually and press Enter...")
                return
            
            # Fill in email/username
            email_filled = False
            if email_input:
                try:
                    email_input.scroll_into_view_if_needed()
                    email_input.click(click_count=3)  # Triple click to select all
                    page.wait_for_timeout(200)
                    email_input.fill(email)
                    page.wait_for_timeout(500)
                    # Verify it was filled
                    value = email_input.input_value()
                    if value:
                        print(f"   ✅ Entered email: {email[:3]}***")
                        email_filled = True
                    else:
                        # Try typing instead
                        email_input.type(email, delay=50)
                        page.wait_for_timeout(500)
                        email_filled = True
                except Exception as e:
                    print(f"   ⚠️ Error with email_input object: {e}")
            
            if not email_filled:
                # Fallback: try all selectors again
                for selector in login_selectors:
                    try:
                        locator = page.locator(selector).first
                        locator.wait_for(state='visible', timeout=3000)
                        locator.scroll_into_view_if_needed()
                        locator.click(click_count=3)
                        page.wait_for_timeout(200)
                        locator.fill(email)
                        page.wait_for_timeout(500)
                        # Verify
                        value = locator.input_value()
                        if value:
                            print(f"   ✅ Entered email using fallback: {selector}")
                            email_filled = True
                            break
                    except Exception as e:
                        print(f"   ⚠️ Failed with {selector}: {e}")
                        continue
            
            if not email_filled:
                print("   ❌ Could not fill email field. Please check the selectors.")
            
            # Click continue/next button if present (Atlassian login flow)
            continue_buttons = [
                "button:has-text('Continue')",
                "button:has-text('Next')",
                "button[id='login-submit']",
                "input[id='login-submit']",
                "button[type='submit']:has-text('Continue')",
                "button[type='submit']:has-text('Next')"
            ]
            for btn_selector in continue_buttons:
                try:
                    btn = page.locator(btn_selector).first
                    if btn.is_visible():
                        btn.click()
                        print(f"   ✅ Clicked continue button")
                        page.wait_for_timeout(3000)  # Wait for password field to appear
                        break
                except Exception:
                    continue
            
            # Fill in password - wait for it to appear
            page.wait_for_timeout(2000)  # Wait for password field to appear after clicking continue
            password_selectors = [
                "input[type='password']",
                "input[id='password']",
                "input[name='password']",
                "#password",
                "input[placeholder*='password' i]",
                "input[data-testid='password']"
            ]
            password_filled = False
            for selector in password_selectors:
                try:
                    pwd_input = page.locator(selector).first
                    pwd_input.wait_for(state='visible', timeout=5000)
                    pwd_input.scroll_into_view_if_needed()
                    pwd_input.click(click_count=3)
                    page.wait_for_timeout(200)
                    pwd_input.fill(password)
                    page.wait_for_timeout(500)
                    # Verify
                    value = pwd_input.input_value()
                    if value:
                        print("   ✅ Entered password")
                        password_filled = True
                        break
                    else:
                        # Try typing instead
                        pwd_input.type(password, delay=50)
                        page.wait_for_timeout(500)
                        password_filled = True
                        break
                except Exception as e:
                    print(f"   ⚠️ Failed password selector {selector}: {e}")
                    continue
            
            if not password_filled:
                print("   ⚠️ Could not find password field, trying keyboard input...")
                # Try typing password directly (focus should be on password field)
                try:
                    page.keyboard.type(password, delay=50)
                    page.wait_for_timeout(500)
                    password_filled = True
                except Exception as e:
                    print(f"   ❌ Keyboard input also failed: {e}")
            
            # Click login/submit button
            submit_buttons = [
                "button:has-text('Log in')",
                "button:has-text('Sign in')",
                "button[id='login-submit']",
                "input[id='login-submit']",
                "button[type='submit']",
                "button[type='submit']:has-text('Log in')",
                "button[type='submit']:has-text('Sign in')"
            ]
            for btn_selector in submit_buttons:
                try:
                    btn = page.locator(btn_selector).first
                    if btn.is_visible():
                        btn.click()
                        print("   ✅ Clicked login button")
                        page.wait_for_timeout(5000)
                        break
                except Exception:
                    continue
            
            print("   ✅ Login submitted, waiting for redirect...")
            # Wait for navigation to dashboard after login
    
    def _wait_for_dashboard(self, page):
        """Wait for dashboard to load."""
        print("   Waiting for dashboard to load...")
        dashboard_selectors = [
            "#dashboard-content", "[data-testid='dashboard-content']",
            ".dashboard-content", "div[class*='dashboard']"
        ]
        
        for selector in dashboard_selectors:
            try:
                page.wait_for_selector(selector, timeout=5000, state='visible')
                print(f"   ✅ Dashboard loaded")
                break
            except:
                continue
        
        # Wait for iframe
        page.wait_for_timeout(2000)
        iframe_selectors = [
            "iframe[id*='eazybi']", "iframe[class='ap-iframe']",
            "iframe[name*='dashboard-gadget']", "iframe"
        ]
        
        for selector in iframe_selectors:
            try:
                if page.locator(selector).count() > 0:
                    page.wait_for_timeout(2000)
                    break
            except:
                continue
    
    def _set_analytics_filter(self, page):
        """Set dashboard filter to Analytics."""
        print("   🔧 Setting filter to Analytics...")
        try:
            # Wait for the page to fully load
            page.wait_for_timeout(3000)
            
            # Step 1: Find "All Streams" button using multiple selector strategies
            print("   🔍 Looking for 'All Streams' filter button...")
            stream_button = None
            
            # Try multiple methods to find the Stream filter button
            stream_button = page.locator("button:has-text('All Streams')")
            if stream_button.count() == 0:
                stream_button = page.locator("#dashboard_pages button[data-dimension='Stream']")
            if stream_button.count() == 0:
                stream_button = page.locator("xpath=//*[@id='dashboard_report_c8']/div[2]/div[2]/div[1]")
            if stream_button.count() == 0:
                stream_button = page.locator("button:has-text('Stream')")
            
            if stream_button.count() > 0:
                current_text = stream_button.first.inner_text()
                print(f"   ✅ Found Stream filter button: '{current_text}'")
                
                # Check if already set to Analytics
                if "Analytics" in current_text:
                    print("   ℹ️  Analytics filter already selected")
                else:
                    # Click to open dropdown
                    print("   🖱️  Clicking Stream filter to open dropdown...")
                    stream_button.first.click()
                    page.wait_for_timeout(1500)
                    
                    # Step 2: Select Analytics option
                    print("   🔍 Looking for Analytics option in dropdown...")
                    analytics_option = None
                    
                    # Try specific XPath selectors first
                    analytics_option = page.locator("xpath=//*[@id='page_member_c23109']")
                    if analytics_option.count() == 0:
                        analytics_option = page.locator("xpath=//*[@id='ui-id-3']")
                    if analytics_option.count() == 0:
                        analytics_option = page.locator("xpath=//*[@id='ui-id-1']")
                    if analytics_option.count() == 0:
                        # Fallback: Try by text
                        analytics_option = page.locator("a:has-text('Analytics'), button:has-text('Analytics'), li:has-text('Analytics')")
                    
                    if analytics_option.count() > 0:
                        print("   ✅ Found Analytics option, clicking...")
                        analytics_option.first.click()
                        page.wait_for_timeout(2000)
                        print("   ✅ Selected Analytics from dropdown")
                    else:
                        print("   ⚠️  Analytics option not found in dropdown")
            else:
                print("   ⚠️  Stream filter button not found")
        except Exception as e:
            print(f"   ⚠️  Error setting filter: {e}")
            import traceback
            traceback.print_exc()
    
    def _capture_graph(self, page, graph_title: str, filename: str) -> bool:
        """
        Capture a specific graph by title.
        
        Args:
            page: Playwright page object
            graph_title: Title of the graph to capture
            filename: Output filename
        
        Returns:
            True if successful, False otherwise
        """
        try:
            print(f"\n   📊 Capturing: {graph_title}")
            
            # Try to find SVG by aria-label
            svg = page.locator(f"svg[aria-label='{graph_title}']")
            
            if svg.count() == 0:
                # Try text-based search
                title_elem = page.locator(f"text='{graph_title}'")
                if title_elem.count() > 0:
                    parent = title_elem.first.locator("xpath=ancestor::div[contains(@class, 'gadget')]")
                    if parent.count() > 0:
                        svg = parent.first.locator("svg.highcharts-root, svg").first
            
            if svg.count() > 0:
                svg.first.scroll_into_view_if_needed()
                page.wait_for_timeout(2000)
                svg.first.screenshot(path=filename)
                print(f"   ✅ Saved {filename}")
                return True
            else:
                print(f"   ⚠️ Could not find graph: {graph_title}")
                return False
                
        except Exception as e:
            print(f"   ❌ Error capturing {graph_title}: {e}")
            return False

