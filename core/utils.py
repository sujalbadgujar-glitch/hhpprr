"""Utility functions for the HPR tool."""

import calendar
import re
from datetime import timedelta
from typing import Tuple, List, Any, Union
import pandas as pd


# Date utilities
def get_month_date_range(month: int, year: int) -> Tuple[str, str]:
    """Get start and end dates for a given month and year."""
    last_day = calendar.monthrange(int(year), int(month))[1]
    start_date = f"{year}-{str(month).zfill(2)}-01"
    end_date = f"{year}-{str(month).zfill(2)}-{last_day}"
    return start_date, end_date


def get_date_range_180_days_back(end_date: str) -> Tuple[str, str]:
    """Get date range for 180 days back from end_date."""
    dt_end = pd.to_datetime(end_date)
    dt_start = dt_end - timedelta(days=180)
    start_date = dt_start.strftime('%Y-%m-%d')
    return start_date, end_date


def get_date_range_6_months_back(end_date: str) -> Tuple[str, str]:
    """Get date range for 6 months back from end_date."""
    dt_end = pd.to_datetime(end_date)
    dt_start = dt_end - timedelta(days=180)  # Approximately 6 months
    start_date = dt_start.strftime('%Y-%m-%d')
    return start_date, end_date


def date_to_timestamp(date_str: str, hour: int = 17, minute: int = 12) -> int:
    """
    Convert date string to Unix timestamp in milliseconds.
    
    Args:
        date_str: Date in YYYY-MM-DD format
        hour: Hour (0-23), default 17 (5:12 pm)
        minute: Minute (0-59), default 12
    
    Returns:
        Unix timestamp in milliseconds
    """
    dt = pd.to_datetime(date_str)
    dt = dt.replace(hour=hour, minute=minute)
    return int(dt.timestamp() * 1000)


def format_datadog_time_range(start_date: str, end_date: str, hour: int = 17, minute: int = 12) -> str:
    """
    Format date range for Datadog time picker.
    
    Format: "Dec 2, 2025, 5:12 pm – Jan 2, 2026, 5:12 pm"
    
    Args:
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
        hour: Hour (0-23), default 17 (5:12 pm)
        minute: Minute (0-59), default 12
    
    Returns:
        Formatted time range string
    """
    dt_start = pd.to_datetime(start_date)
    dt_end = pd.to_datetime(end_date)
    
    # Set specific time (5:12 pm = 17:12)
    dt_start = dt_start.replace(hour=hour, minute=minute)
    dt_end = dt_end.replace(hour=hour, minute=minute)
    
    # Format: "Dec 2, 2025, 5:12 pm"
    # Remove leading zeros from day and hour
    start_day = str(dt_start.day)
    start_hour_12 = dt_start.strftime('%I').lstrip('0') or '12'
    start_str = f"{dt_start.strftime('%b')} {start_day}, {dt_start.year}, {start_hour_12}:{dt_start.strftime('%M %p').lower()}"
    
    end_day = str(dt_end.day)
    end_hour_12 = dt_end.strftime('%I').lstrip('0') or '12'
    end_str = f"{dt_end.strftime('%b')} {end_day}, {dt_end.year}, {end_hour_12}:{dt_end.strftime('%M %p').lower()}"
    
    return f"{start_str} – {end_str}"


# ADF parser utilities
def extract_adf_text(content: Union[str, list, dict]) -> str:
    """Recursively extracts plain text from Jira API v3 ADF (Atlassian Document Format) structure."""
    if isinstance(content, str):
        return content
    elif isinstance(content, list):
        return " ".join([extract_adf_text(c) for c in content])
    elif isinstance(content, dict):
        text_parts = []
        if 'text' in content:
            text_parts.append(content['text'])
        if 'content' in content:
            text_parts.append(extract_adf_text(content['content']))
        return " ".join(text_parts)
    return ""


# Text processing utilities
def normalize_alert_summary(summary: str) -> str:
    """Normalize alert summary by removing IDs, URLs, and environment-specific details."""
    if not summary:
        return "Unknown Alert"

    s = summary.lower()
    s = re.sub(r'\[#\d+\]', '', s)  # Remove PagerDuty incident ids
    s = re.sub(r'https?://\S+', '', s)  # Remove URLs
    s = re.sub(r'<msk cluster:.*?>', '<msk cluster>', s)  # Kafka cleanup
    s = re.sub(r'<consumer group:.*?>', '<consumer group>', s)
    s = re.sub(r'account:\s*[\w\-]+', 'account', s)  # Remove account/env names
    s = re.sub(r'data-platform-[\w\-]+', 'data-platform', s)
    s = re.sub(r'\b\d+\b', '', s)  # Remove numbers
    s = re.sub(r'\s+', ' ', s).strip()  # Cleanup whitespace
    return s.title()


def extract_infrastructure_keywords(summary: str) -> str:
    """Extract infrastructure keywords from alert summary."""
    summary_lower = summary.lower()
    infra_keywords = ['snowflake', 'airflow', 'secor', 'kafka', 'redis', 'eks', 'db', 'vpn', 's3', 'ec2']
    found_infra = [kw.capitalize() for kw in infra_keywords if kw in summary_lower]
    return ", ".join(found_infra) if found_infra else ""


def extract_environment(summary: str) -> str:
    """Extract environment from alert summary."""
    summary_lower = summary.lower()
    env_keywords = ['prod-us', 'prod-eu', 'prod', 'staging', 'dev', 'sandbox']
    for kw in env_keywords:
        if kw in summary_lower:
            return kw
    return ""

