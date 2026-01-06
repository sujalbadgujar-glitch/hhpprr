"""PagerDuty API client."""

from pdpyras import APISession
from typing import Optional, List, Dict, Any
from config.settings import get_settings


class PagerDutyClient:
    """Client for interacting with PagerDuty API."""
    
    def __init__(self, settings=None):
        """
        Initialize PagerDuty client.
        
        Args:
            settings: Settings instance (defaults to global settings)
        """
        self.settings = settings or get_settings()
        self.session = APISession(self.settings.pagerduty_api_key)
        
        if self.settings.pagerduty_user_email:
            self.session.headers.update({'From': self.settings.pagerduty_user_email})
    
    def get_entity_id(self, endpoint: str, name: str) -> Optional[str]:
        """
        Get entity ID by name.
        
        Args:
            endpoint: API endpoint (e.g., 'teams', 'services')
            name: Entity name
        
        Returns:
            Entity ID or None if not found
        """
        for item in self.session.iter_all(endpoint):
            if item.get('name') == name or item.get('summary') == name:
                return item['id']
        return None
    
    def get_team_services(self, team_id: str, ignored_services: List[str] = None) -> List[str]:
        """
        Get service IDs for a team.
        
        Args:
            team_id: Team ID
            ignored_services: List of service names to ignore
        
        Returns:
            List of service IDs
        """
        if ignored_services is None:
            ignored_services = ["DataPlatformWarnings"]
        
        service_ids = []
        params = {'team_ids[]': [team_id]}
        
        for service in self.session.iter_all('services', params=params):
            name = service['name']
            if name in ignored_services or "Warning" in name:
                continue
            service_ids.append(service['id'])
        
        return service_ids
    
    def get_incidents(self, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Get incidents with given parameters.
        
        Args:
            params: API parameters for incident search
        
        Returns:
            List of incident dictionaries
        """
        incidents = []
        for incident in self.session.iter_all('incidents', params=params):
            incidents.append(incident)
        return incidents

