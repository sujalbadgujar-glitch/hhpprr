"""Data models for the HPR tool."""

from dataclasses import dataclass
from typing import List, Optional
from enum import Enum
from datetime import datetime, timedelta


# Jira models
class JiraIssueType(Enum):
    """Jira issue type enumeration."""
    NDP = "NDP"
    ODP = "ODP"
    HELP = "HELP"
    NO_LABEL = "NO_LABEL"


@dataclass
class JiraIssue:
    """Jira issue data model."""
    key: str
    summary: str
    labels: List[str]
    status: str
    created: str
    resolution_date: Optional[str] = None
    description: Optional[str] = None
    rca_context: Optional[str] = None
    sla_breached: Optional[bool] = None
    
    @property
    def issue_type(self) -> JiraIssueType:
        """Determine issue type from labels."""
        if 'NDP' in self.labels:
            return JiraIssueType.NDP
        elif 'ODP' in self.labels:
            return JiraIssueType.ODP
        elif 'HELP' in self.labels:
            return JiraIssueType.HELP
        else:
            return JiraIssueType.NO_LABEL
    
    def get_link_html(self, jira_url: str) -> str:
        """Generate HTML link for the issue."""
        return f'<a href="{jira_url}/browse/{self.key}">{self.key}</a>'


# PagerDuty models
@dataclass
class PagerDutyIncident:
    """PagerDuty incident data model."""
    incident_number: int
    incident_id: str
    summary: str
    created_at: datetime
    resolved_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    urgency: str = "high"
    status: str = "resolved"
    
    @property
    def mtta_seconds(self) -> float:
        """Mean Time To Acknowledge in seconds."""
        if self.acknowledged_at:
            return (self.acknowledged_at - self.created_at).total_seconds()
        return 0.0
    
    @property
    def mttr_seconds(self) -> float:
        """Mean Time To Resolve in seconds."""
        if self.resolved_at:
            return (self.resolved_at - self.created_at).total_seconds()
        return 0.0


@dataclass
class PagerDutyMetrics:
    """PagerDuty metrics data model."""
    total_incidents: int
    total_response_effort_seconds: float
    mtta_seconds: float
    mttr_seconds: float
    
    @property
    def total_response_effort_str(self) -> str:
        """Total response effort as formatted string."""
        return str(timedelta(seconds=int(self.total_response_effort_seconds)))
    
    @property
    def mtta_str(self) -> str:
        """MTTA as formatted string."""
        if self.mtta_seconds > 0:
            return str(timedelta(seconds=int(self.mtta_seconds)))
        return "N/A"
    
    @property
    def mttr_str(self) -> str:
        """MTTR as formatted string."""
        if self.mttr_seconds > 0:
            return str(timedelta(seconds=int(self.mttr_seconds)))
        return "N/A"
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "Total Incidents": self.total_incidents,
            "Total Response Effort": self.total_response_effort_str,
            "MTTA": self.mtta_str,
            "MTTR": self.mttr_str,
        }


@dataclass
class PagerDutyAlert:
    """PagerDuty alert (grouped) data model."""
    alert_type: str
    occurrence: int
    incident_ids: List[str]
    latest_time: datetime
    infrastructure: str
    environment: str
    rca: Optional[str] = None
    
    @property
    def latest_incident_id(self) -> str:
        """Get the most recent incident ID."""
        return self.incident_ids[-1] if self.incident_ids else "N/A"
    
    @property
    def last_occurrence_str(self) -> str:
        """Last occurrence as formatted string."""
        return self.latest_time.strftime('%b %d, %Y, %I:%M %p')

