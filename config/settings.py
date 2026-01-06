"""Configuration settings management."""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv


class Settings:
    """Application settings loaded from environment variables."""
    
    def __init__(self, env_file: Optional[str] = None):
        """
        Initialize settings.
        
        Args:
            env_file: Path to .env file (defaults to .env in project root)
        """
        if env_file:
            load_dotenv(env_file)
        else:
            # Try to find .env in project root
            project_root = Path(__file__).parent.parent
            env_path = project_root / ".env"
            if env_path.exists():
                load_dotenv(env_path)
            else:
                load_dotenv()
        
        # Jira Configuration
        self.jira_url = os.getenv("JIRA_URL", "")
        self.jira_user = os.getenv("JIRA_USER", "")
        self.jira_token = os.getenv("JIRA_TOKEN", "")
        self.jira_email = os.getenv("JIRA_EMAIL", "")
        self.jira_password = os.getenv("JIRA_PASSWORD", "")
        self.jira_dashboard_id = os.getenv("JIRA_DASHBOARD_ID", "10193")
        
        # PagerDuty Configuration
        self.pagerduty_api_key = os.getenv("PAGERDUTY_API_KEY", "")
        self.pagerduty_user_email = os.getenv("PAGERDUTY_USER_EMAIL", "")
        self.pagerduty_report_url = os.getenv(
            "PAGERDUTY_REPORT_URL",
            "https://mindtickle.pagerduty.com/analytics/insights/incident-activity-report/zVzPNp26w5gCfuqxQmCdMQ"
        )
        self.pagerduty_escalation_policy = os.getenv(
            "PAGERDUTY_ESCALATION_POLICY",
            "Data Platform Escalation Policy"
        )
        self.pagerduty_team = os.getenv("PAGERDUTY_TEAM", "Data Platform")
        self.pagerduty_urgency = os.getenv("PAGERDUTY_URGENCY", "High")
        
        # Datadog Configuration (optional)
        self.datadog_site = os.getenv("DD_SITE", "datadoghq.com")
        # Common dashboard IDs (comma-separated, can be overridden)
        self.datadog_dashboard_ids = os.getenv("DD_DASHBOARD_IDS", "bbg-w2b-zmn,brw-j8m-ykj,b9p-2f6-udw").split(",")
        # Google login credentials for Datadog
        self.datadog_google_email = os.getenv("DATADOG_GOOGLE_EMAIL", "")
        self.datadog_google_password = os.getenv("DATADOG_GOOGLE_PASSWORD", "")
        
        # Output Configuration
        self.artifacts_dir = Path(os.getenv("ARTIFACTS_DIR", "artifacts"))
        self.screenshots_dir = Path(os.getenv("SCREENSHOTS_DIR", "screenshots"))
        self.reports_dir = self.artifacts_dir / "reports"
        self.raw_dir = self.artifacts_dir / "raw"
        
        # Screenshot subdirectories
        self.jira_screenshots_dir = self.screenshots_dir / "jira"
        self.pagerduty_screenshots_dir = self.screenshots_dir / "pagerduty"
        self.datadog_screenshots_dir = self.screenshots_dir / "datadog"
        self.snowflake_screenshots_dir = self.screenshots_dir / "snowflake"
        self.custom_screenshots_dir = self.screenshots_dir / "custom"
        
        # Create directories if they don't exist
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.jira_screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.pagerduty_screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.datadog_screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.snowflake_screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.custom_screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        
        # Playwright Configuration
        self.playwright_headless = os.getenv("PLAYWRIGHT_HEADLESS", "false").lower() == "true"
        self.playwright_browser = os.getenv("PLAYWRIGHT_BROWSER", "chromium")
        self.playwright_timeout = int(os.getenv("PLAYWRIGHT_TIMEOUT", "60000"))
        
        # State files
        self.jira_state_file = os.getenv("JIRA_STATE_FILE", "jira_state.json")
        self.pagerduty_state_file = os.getenv("PAGERDUTY_STATE_FILE", "pagerduty_state.json")
    
    def validate_jira_config(self) -> bool:
        """Validate that required Jira configuration is present."""
        return bool(self.jira_url and self.jira_user and self.jira_token)
    
    def validate_pagerduty_config(self) -> bool:
        """Validate that required PagerDuty configuration is present."""
        return bool(self.pagerduty_api_key)
    
    def validate_datadog_config(self) -> bool:
        """Validate that Datadog configuration is present (dashboard IDs)."""
        return bool(self.datadog_dashboard_ids)


# Global settings instance
_settings: Optional[Settings] = None


def get_settings(env_file: Optional[str] = None) -> Settings:
    """
    Get or create global settings instance.
    
    Args:
        env_file: Path to .env file
    
    Returns:
        Settings instance
    """
    global _settings
    if _settings is None:
        _settings = Settings(env_file)
    return _settings

