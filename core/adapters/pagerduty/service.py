"""PagerDuty service for fetching and processing incidents."""

import pandas as pd
from typing import List, Dict
from datetime import datetime, timedelta

from core.models import PagerDutyIncident, PagerDutyMetrics, PagerDutyAlert
from core.utils import normalize_alert_summary, extract_infrastructure_keywords, extract_environment
from core.adapters.pagerduty.client import PagerDutyClient
from config.settings import get_settings


class PagerDutyService:
    """Service for fetching and processing PagerDuty data."""
    
    def __init__(self, client: PagerDutyClient = None):
        """
        Initialize PagerDuty service.
        
        Args:
            client: PagerDutyClient instance (creates new one if not provided)
        """
        self.client = client or PagerDutyClient()
        self.settings = get_settings()
    
    def calculate_metrics(self, start_date: str, end_date: str) -> PagerDutyMetrics:
        """
        Calculate PagerDuty metrics for a date range.
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
        
        Returns:
            PagerDutyMetrics object
        """
        print(f"📟 Calculating PagerDuty Metrics ({start_date} to {end_date})...")
        
        team_id = self.client.get_entity_id('teams', self.settings.pagerduty_team)
        if not team_id:
            print("   ❌ Error: Team ID not found")
            return PagerDutyMetrics(0, 0.0, 0.0, 0.0)
        
        target_service_ids = self.client.get_team_services(team_id)
        if not target_service_ids:
            print("   ❌ Error: No services found")
            return PagerDutyMetrics(0, 0.0, 0.0, 0.0)
        
        params = {
            'since': f"{start_date}T00:00:00",
            'until': f"{end_date}T23:59:59",
            'urgency': self.settings.pagerduty_urgency,
            'statuses[]': ['resolved'],
            'service_ids[]': target_service_ids,
            'include[]': ['acknowledgements'],
            'limit': 100
        }
        
        unique_incidents = {}
        total_effort_seconds = 0
        
        try:
            for incident in self.client.get_incidents(params):
                inc_num = incident.get('incident_number')
                
                if inc_num in unique_incidents:
                    continue
                
                created_at = pd.to_datetime(incident['created_at'])
                
                # MTTA
                ack_duration = 0
                if incident.get('acknowledgements'):
                    first_ack = pd.to_datetime(incident['acknowledgements'][0]['at'])
                    ack_duration = (first_ack - created_at).total_seconds()
                
                # MTTR & Effort
                resolve_duration = 0
                if incident.get('last_status_change_at'):
                    resolved_at = pd.to_datetime(incident['last_status_change_at'])
                    resolve_duration = (resolved_at - created_at).total_seconds()
                    total_effort_seconds += resolve_duration
                
                unique_incidents[inc_num] = {
                    'id': incident['id'],
                    'created_at': created_at,
                    'ack_seconds': ack_duration,
                    'resolve_seconds': resolve_duration,
                    'date': created_at.date()
                }
        
        except Exception as e:
            print(f"   ❌ API Error: {e}")
            return PagerDutyMetrics(0, 0.0, 0.0, 0.0)
        
        all_incidents = list(unique_incidents.values())
        count = len(all_incidents)
        
        if count == 0:
            print("   ⚠️ No incidents found.")
            return PagerDutyMetrics(0, 0.0, 0.0, 0.0)
        
        df = pd.DataFrame(all_incidents)
        print(f"      ✅ Processed {count} unique incidents.")
        
        # Calculate Metrics
        acked_df = df[df['ack_seconds'] > 0]
        avg_ack_seconds = acked_df['ack_seconds'].mean() if not acked_df.empty else 0
        avg_resolve_seconds = df['resolve_seconds'].mean()
        
        return PagerDutyMetrics(
            total_incidents=count,
            total_response_effort_seconds=total_effort_seconds,
            mtta_seconds=avg_ack_seconds,
            mttr_seconds=avg_resolve_seconds
        )
    
    def fetch_alert_table(self, start_date: str, end_date: str) -> pd.DataFrame:
        """
        Fetch and group incidents into alert detail table.
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
        
        Returns:
            DataFrame with alert details
        """
        print(f"   📋 Generating Alert Detail Table ({start_date} to {end_date})...")
        
        team_id = self.client.get_entity_id('teams', self.settings.pagerduty_team)
        if not team_id:
            return pd.DataFrame()
        
        target_service_ids = self.client.get_team_services(team_id)
        if not target_service_ids:
            return pd.DataFrame()
        
        params = {
            'since': f"{start_date}T00:00:00",
            'until': f"{end_date}T23:59:59",
            'urgency': self.settings.pagerduty_urgency,
            'statuses[]': ['resolved'],
            'service_ids[]': target_service_ids,
            'limit': 100
        }
        
        grouped_alerts = {}
        
        try:
            for incident in self.client.get_incidents(params):
                summary = incident.get('summary', 'No Summary')
                inc_id = incident.get('incident_number')
                created_at = pd.to_datetime(incident['created_at'])
                
                # Normalize + derive attributes
                normalized_alert = normalize_alert_summary(summary)
                infra = extract_infrastructure_keywords(summary)
                env = extract_environment(summary)
                
                # Stable fingerprint for grouping
                key = f"{normalized_alert}|{infra}|{env}"
                
                if key not in grouped_alerts:
                    grouped_alerts[key] = {
                        'Alert Type': normalized_alert,
                        'Occurrence': 0,
                        'Incident IDs': [],
                        'Latest Time': created_at,
                        'Infra': infra,
                        'env': env
                    }
                
                # Update group
                grouped_alerts[key]['Occurrence'] += 1
                grouped_alerts[key]['Incident IDs'].append(f"#{inc_id}")
                
                if created_at > grouped_alerts[key]['Latest Time']:
                    grouped_alerts[key]['Latest Time'] = created_at
        
        except Exception as e:
            print(f"      ❌ Table API Error: {e}")
            return pd.DataFrame()
        
        # Build DataFrame
        table_rows = []
        for item in grouped_alerts.values():
            last_occ_str = item['Latest Time'].strftime('%b %d, %Y, %I:%M %p')
            
            table_rows.append({
                'Alerts': item['Alert Type'],
                'Occurrence': item['Occurrence'],
                'Incident ID': item['Incident IDs'][-1],  # most recent
                'Infra': item['Infra'],
                'env': item['env'],
                'Last Occurrence': last_occ_str,
                'RCA': ''
            })
        
        df = pd.DataFrame(table_rows)
        if not df.empty:
            df = df.sort_values(by='Occurrence', ascending=False)
        
        print(f"      ✅ Created table with {len(df)} unique alert rows.")
        return df

