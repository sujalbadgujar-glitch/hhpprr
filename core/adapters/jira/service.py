"""Jira service for fetching and processing issues."""

import pandas as pd
from typing import Tuple, List
from datetime import datetime

from core.models import JiraIssue, JiraIssueType
from core.utils import extract_adf_text
from core.adapters.jira.client import JiraClient
from config.settings import get_settings


class JiraService:
    """Service for fetching and processing Jira data."""
    
    def __init__(self, client: JiraClient = None):
        """
        Initialize Jira service.
        
        Args:
            client: JiraClient instance (creates new one if not provided)
        """
        self.client = client or JiraClient()
        self.settings = get_settings()
    
    def fetch_prod_issues(self, start_date: str, end_date: str) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """
        Fetch production issues (NDP/ODP) from Jira.
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
        
        Returns:
            Tuple of (NDP DataFrame, ODP DataFrame, No Label DataFrame)
        """
        print(f"🐞 Fetching Jira Issues from {start_date} to {end_date} for AI processing...")
        
        jql = (
            f'project="Analytics Prod Issues" AND created >= "{start_date}" AND created <= "{end_date}" '
            'AND "Issue Category[Radio Buttons]" = Bug '
            'AND status not in (Duplicate, Duplicated, "Duplicated- Closed", "Duplicated- Sent for QA Review") '
            'AND "Affects[Radio Buttons]" = Customers'
        )
        
        try:
            data = self.client.search(jql)
        except Exception as e:
            print(f"   ❌ API Request Failed: {e}")
            return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
        
        issues = data.get('issues', [])
        print(f"   Found {len(issues)} Prod issues.")
        
        ndp_rows = []
        odp_rows = []
        no_label_rows = []
        
        for issue in issues:
            key = issue['key']
            fields = issue['fields']
            labels = fields.get('labels', [])
            summary = fields.get('summary', '')
            description = fields.get('description', '')
            
            # Build RCA context from description and comments
            conversation_log = []
            
            # Add description (truncated to save tokens)
            clean_desc = extract_adf_text(description) if description else "No description provided."
            conversation_log.append(f"[ISSUE DESCRIPTION]: {clean_desc[:500]}...")
            
            # Process comments
            comments_data = fields.get('comment', {}).get('comments', [])
            for c in comments_data:
                author = c.get('author', {}).get('displayName', 'Unknown')
                body = c.get('body')
                clean_text = extract_adf_text(body)
                
                # Cost optimization filters
                if len(clean_text) < 5 and "done" not in clean_text.lower():
                    continue
                
                if len(clean_text) > 800:
                    clean_text = clean_text[:400] + " ... [LOGS TRUNCATED] ... " + clean_text[-100:]
                
                if "status changed" in clean_text.lower() or "workflow" in clean_text.lower():
                    continue
                
                conversation_log.append(f"[{author}]: {clean_text}")
            
            full_context_for_ai = "\n".join(conversation_log)
            
            row = {
                "Prod issue": f'<a href="{self.settings.jira_url}/browse/{key}">{key}</a>',
                "Issue Key": key,
                "Summary": summary,
                "RCA Context": full_context_for_ai,
                "SLA Breached?": "Check Jira"
            }
            
            if 'NDP' in labels:
                ndp_rows.append(row)
            elif 'ODP' in labels:
                odp_rows.append(row)
            else:
                no_label_rows.append(row)
        
        return pd.DataFrame(ndp_rows), pd.DataFrame(odp_rows), pd.DataFrame(no_label_rows)
    
    def fetch_help_tickets(self, start_date: str, end_date: str) -> pd.DataFrame:
        """
        Fetch help tickets from Jira.
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
        
        Returns:
            DataFrame with help tickets
        """
        print(f"💁‍♀️ Fetching Help Tickets from {start_date} to {end_date}...")
        
        jql = (
            f'project = "Analytics Prod Issues" '
            f'AND created >= "{start_date}" AND created <= "{end_date}" '
            'AND status NOT IN (Duplicate, Duplicated, "Duplicated- Closed", "Duplicated- Sent for QA Review") '
            'AND "Affects[Radio Buttons]" = Customers '
            'AND "issue category[radio buttons]" = Help'
        )
        
        try:
            data = self.client.search(jql)
        except Exception as e:
            print(f"   ❌ API Request Failed: {e}")
            return pd.DataFrame()
        
        issues = data.get('issues', [])
        print(f"   Found {len(issues)} Help tickets.")
        
        rows = []
        for issue in issues:
            key = issue['key']
            fields = issue['fields']
            
            link_html = f'<a href="{self.settings.jira_url}/browse/{key}">{key}</a>'
            title = fields.get('summary', '')
            labels_list = fields.get('labels', [])
            label_str = ", ".join(labels_list) if labels_list else ""
            status = fields.get('status', {}).get('name', 'Unknown')
            
            rows.append({
                "Ticket Link": link_html,
                "Title": title,
                "Label": label_str,
                "Status": status
            })
        
        return pd.DataFrame(rows)

