"""Datadog API client (minimal - only for authentication if needed)."""

import os
from config.settings import get_settings


class DatadogClient:
    """Minimal client for Datadog (mainly for configuration)."""
    
    def __init__(self, settings=None):
        """
        Initialize Datadog client.
        
        Args:
            settings: Settings instance (defaults to global settings)
        """
        self.settings = settings or get_settings()
        self.site = self.settings.datadog_site
        self.base_url = f"https://app.{self.site}"
