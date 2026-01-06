"""Centralized screenshot configuration manager."""

import os
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from config.settings import get_settings


@dataclass
class JiraScreenshotConfig:
    """Jira screenshot configuration."""
    enabled: bool = True
    dashboard_id: str = "10193"
    customer_bugs_enabled: bool = True
    sla_breached_enabled: bool = True


@dataclass
class PagerDutyScreenshotConfig:
    """PagerDuty screenshot configuration."""
    enabled: bool = True
    report_url: str = ""
    escalation_policy: str = "Data Platform Escalation Policy"
    team: str = "Data Platform"
    urgency: str = "High"
    current_month_enabled: bool = True
    last_180_days_enabled: bool = True


@dataclass
class DatadogScreenshotItem:
    """Unified screenshot configuration: url, x_path (optional), time_frames (optional), filename (optional)."""
    url: str
    x_path: str = ""  # If provided, screenshot widget; if not, screenshot full dashboard
    time_frames: List[int] = field(default_factory=list)  # If provided, take multiple screenshots; if not, just one
    filename: str = ""  # Optional, auto-generated if not provided


@dataclass
class DatadogScreenshotConfig:
    """Datadog screenshot configuration."""
    enabled: bool = False
    site: str = "datadoghq.com"
    screenshots: List[DatadogScreenshotItem] = field(default_factory=list)  # Unified list of screenshots


@dataclass
class ScreenshotConfig:
    """Complete screenshot configuration."""
    jira: JiraScreenshotConfig
    pagerduty: PagerDutyScreenshotConfig
    datadog: DatadogScreenshotConfig
    screenshots_dir: str = "screenshots"
    playwright_headless: bool = False
    playwright_timeout: int = 60000


class ScreenshotManager:
    """Manages screenshot configuration from YAML file."""
    
    def __init__(self, config_path: Optional[str] = None, settings=None):
        """
        Initialize screenshot manager.
        
        Args:
            config_path: Path to screenshots.yaml (defaults to config/screenshots.yaml)
            settings: Settings instance (defaults to global settings)
        """
        self.settings = settings or get_settings()
        
        if config_path is None:
            config_path = Path(__file__).parent.parent.parent / "config" / "screenshots.yaml"
        
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.screenshot_config = self._parse_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        if not self.config_path.exists():
            print(f"⚠️  Config file not found: {self.config_path}")
            print("   Using default configuration")
            return {}
        
        try:
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f) or {}
            return config
        except Exception as e:
            print(f"⚠️  Error loading config: {e}")
            print("   Using default configuration")
            return {}
    
    def _parse_config(self) -> ScreenshotConfig:
        """Parse YAML config into ScreenshotConfig dataclass."""
        # Jira config
        jira_config = self.config.get('jira', {})
        jira_screenshots = jira_config.get('screenshots', {})
        
        jira = JiraScreenshotConfig(
            enabled=jira_config.get('enabled', True),
            dashboard_id=jira_config.get('dashboard_id', '10193'),
            customer_bugs_enabled=jira_screenshots.get('customer_bugs_by_severity', {}).get('enabled', True),
            sla_breached_enabled=jira_screenshots.get('sla_breached_customer_bugs', {}).get('enabled', True)
        )
        
        # PagerDuty config
        pd_config = self.config.get('pagerduty', {})
        pd_screenshots = pd_config.get('screenshots', {})
        
        pagerduty = PagerDutyScreenshotConfig(
            enabled=pd_config.get('enabled', True),
            report_url=pd_config.get('report_url', self.settings.pagerduty_report_url),
            escalation_policy=pd_config.get('escalation_policy', self.settings.pagerduty_escalation_policy),
            team=pd_config.get('team', self.settings.pagerduty_team),
            urgency=pd_config.get('urgency', self.settings.pagerduty_urgency),
            current_month_enabled=pd_screenshots.get('current_month', {}).get('enabled', True),
            last_180_days_enabled=pd_screenshots.get('last_180_days', {}).get('enabled', True)
        )
        
        # Datadog config - unified format
        dd_config = self.config.get('datadog', {})
        
        # Parse unified screenshots list
        screenshots = []
        for item in dd_config.get('screenshots', []):
            url = item.get('url', '')
            if not url:
                continue  # Skip if no URL
            
            x_path = item.get('x_path', '')
            time_frames = item.get('time_frames', [])  # Empty list = single screenshot
            filename = item.get('filename', '')
            
            # Auto-generate filename if not provided
            if not filename:
                if x_path:
                    # Widget screenshot
                    filename = "widget_{suffix}.png" if time_frames else "widget.png"
                else:
                    # Full dashboard screenshot
                    import re
                    match = re.search(r'/dashboard/([^/?]+)', url)
                    dashboard_id = match.group(1) if match else 'dashboard'
                    filename = f"dashboard_{dashboard_id}.png"
            
            screenshots.append(DatadogScreenshotItem(
                url=url,
                x_path=x_path,
                time_frames=time_frames,
                filename=filename
            ))
        
        datadog = DatadogScreenshotConfig(
            enabled=dd_config.get('enabled', False),
            site=dd_config.get('site', 'datadoghq.com'),
            screenshots=screenshots
        )
        
        # Global settings
        global_config = self.config.get('global', {})
        playwright_config = global_config.get('playwright', {})
        
        return ScreenshotConfig(
            jira=jira,
            pagerduty=pagerduty,
            datadog=datadog,
            screenshots_dir=global_config.get('screenshots_dir', 'screenshots'),
            playwright_headless=playwright_config.get('headless', False),
            playwright_timeout=playwright_config.get('timeout', 60000)
        )
    
    def get_datadog_screenshots(self) -> List[DatadogScreenshotItem]:
        """Get list of Datadog screenshot configurations."""
        if not self.screenshot_config.datadog.enabled:
            return []
        return self.screenshot_config.datadog.screenshots
    
    def should_capture_jira_screenshots(self) -> bool:
        """Check if Jira screenshots should be captured."""
        return self.screenshot_config.jira.enabled
    
    def should_capture_pagerduty_screenshots(self) -> bool:
        """Check if PagerDuty screenshots should be captured."""
        return self.screenshot_config.pagerduty.enabled
    
    def should_capture_datadog_screenshots(self) -> bool:
        """Check if Datadog screenshots should be captured."""
        if not self.screenshot_config.datadog.enabled:
            return False
        return len(self.get_datadog_screenshots()) > 0
    
    def get_jira_dashboard_id(self) -> str:
        """Get Jira dashboard ID from config."""
        return self.screenshot_config.jira.dashboard_id
    
    def get_pagerduty_config(self) -> Dict[str, str]:
        """Get PagerDuty configuration."""
        return {
            'report_url': self.screenshot_config.pagerduty.report_url,
            'escalation_policy': self.screenshot_config.pagerduty.escalation_policy,
            'team': self.screenshot_config.pagerduty.team,
            'urgency': self.screenshot_config.pagerduty.urgency
        }

