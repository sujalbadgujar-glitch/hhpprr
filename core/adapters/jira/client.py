"""Jira API client."""

import os
import requests
from requests.auth import HTTPBasicAuth
from typing import Dict, List, Any, Optional
from config.settings import get_settings


class JiraClient:
    """Client for interacting with Jira API."""
    
    def __init__(self, settings=None):
        """
        Initialize Jira client.
        
        Args:
            settings: Settings instance (defaults to global settings)
        """
        self.settings = settings or get_settings()
        self.base_url = self.settings.jira_url
        self.auth = HTTPBasicAuth(
            self.settings.jira_user,
            self.settings.jira_token
        )
        self.headers = {
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
    
    def search(self, jql: str, fields: Optional[List[str]] = None, max_results: int = 100) -> Dict[str, Any]:
        """
        Search Jira issues using JQL.
        
        Args:
            jql: Jira Query Language query
            fields: List of fields to return (defaults to common fields)
            max_results: Maximum number of results
        
        Returns:
            API response dictionary
        """
        url = f"{self.base_url}/rest/api/3/search/jql"
        
        if fields is None:
            fields = ["summary", "status", "labels", "created", "comment", "resolutiondate", "description"]
        
        payload = {
            "jql": jql,
            "fields": fields,
            "maxResults": max_results
        }
        
        response = requests.post(
            url,
            json=payload,
            headers=self.headers,
            auth=self.auth
        )
        
        if response.status_code != 200:
            raise Exception(f"Jira API Error {response.status_code}: {response.text}")
        
        return response.json()
    
    def get_issue(self, issue_key: str) -> Dict[str, Any]:
        """
        Get a single issue by key.
        
        Args:
            issue_key: Jira issue key (e.g., "PROJ-123")
        
        Returns:
            Issue data dictionary
        """
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}"
        response = requests.get(url, headers=self.headers, auth=self.auth)
        
        if response.status_code != 200:
            raise Exception(f"Jira API Error {response.status_code}: {response.text}")
        
        return response.json()

