"""Report generation service."""

import os
from pathlib import Path
from typing import Optional, List
import pandas as pd

from config.settings import get_settings
from core.services.screenshot_manager import ScreenshotManager


class ReportService:
    """Service for generating health review reports."""
    
    def __init__(self, settings=None):
        """
        Initialize report service.
        
        Args:
            settings: Settings instance (defaults to global settings)
        """
        self.settings = settings or get_settings()
    
    def generate_html_report(
        self,
        ndp_df: pd.DataFrame,
        odp_df: pd.DataFrame,
        no_label_df: pd.DataFrame,
        help_df: pd.DataFrame,
        pd_1m_graph: Optional[str],
        pd_1m_metrics: dict,
        pd_180d_graph: Optional[str],
        pd_180d_metrics: dict,
        pd_table_df: pd.DataFrame,
        month: int,
        year: int,
        jira_graph1: Optional[str] = None,
        jira_graph2: Optional[str] = None,
        output_filename: Optional[str] = None,
        screenshot_manager: Optional[ScreenshotManager] = None,
        datadog_screenshots: Optional[List[str]] = None
    ) -> str:
        """
        Generate HTML health review report.
        
        Args:
            ndp_df: NDP issues DataFrame
            odp_df: ODP issues DataFrame
            no_label_df: Issues without labels DataFrame
            help_df: Help tickets DataFrame
            pd_1m_graph: Path to PagerDuty 1 month graph
            pd_1m_metrics: PagerDuty 1 month metrics dict
            pd_180d_graph: Path to PagerDuty 180 days graph
            pd_180d_metrics: PagerDuty 180 days metrics dict
            pd_table_df: PagerDuty alert detail table DataFrame
            month: Month number
            year: Year
            jira_graph1: Path to first Jira graph
            jira_graph2: Path to second Jira graph
            output_filename: Output filename (defaults to reports_dir/HPR_Preview.html)
        
        Returns:
            Path to generated HTML file
        """
        if output_filename is None:
            output_filename = str(self.settings.reports_dir / "HPR_Preview.html")
        
        style = self._get_css_style()
        
        with open(output_filename, "w", encoding="utf-8") as f:
            f.write(f"<html><head>{style}</head><body>")
            f.write(f"<h1>📊 HPR Report ({month}/{year})</h1>")
            f.write(f"<p>Generated on: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}</p>")
            
            # Snowflake section
            f.write("<h2>1. Snowflake Cost Analysis</h2>")
            f.write("""<div class='placeholder-box'><h3>❄️ Snowflake Manual Section</h3><p>Paste Screenshot Here</p></div>""")
            
            # Production Bugs (NDP)
            f.write("<h2>2. Production Bugs (NDP)</h2>")
            
            # Jira Analytics graphs (check config if provided)
            if screenshot_manager:
                config = screenshot_manager.screenshot_config.jira
                if config.customer_bugs_enabled and jira_graph1 and os.path.exists(jira_graph1):
                    f.write("<h3 class='sub-header'>Customer reported bugs by severity</h3>")
                    f.write(f"<div class='img-container'><img src='{jira_graph1}' alt='Customer reported bugs by severity'></div>")
                
                if config.sla_breached_enabled and jira_graph2 and os.path.exists(jira_graph2):
                    f.write("<h3 class='sub-header'>SLA breached customer bugs</h3>")
                    f.write(f"<div class='img-container'><img src='{jira_graph2}' alt='SLA breached customer bugs'></div>")
            else:
                # Default behavior: include all if no config
                if jira_graph1 and os.path.exists(jira_graph1):
                    f.write("<h3 class='sub-header'>Customer reported bugs by severity</h3>")
                    f.write(f"<div class='img-container'><img src='{jira_graph1}' alt='Customer reported bugs by severity'></div>")
                
                if jira_graph2 and os.path.exists(jira_graph2):
                    f.write("<h3 class='sub-header'>SLA breached customer bugs</h3>")
                    f.write(f"<div class='img-container'><img src='{jira_graph2}' alt='SLA breached customer bugs'></div>")
            
            if not ndp_df.empty:
                f.write(ndp_df.to_html(index=False, escape=False))
            else:
                f.write("<p class='empty-msg'>No NDP issues found.</p>")
            
            # Production Bugs (ODP)
            f.write("<h2>3. Production Bugs (ODP)</h2>")
            if not odp_df.empty:
                f.write(odp_df.to_html(index=False, escape=False))
            else:
                f.write("<p class='empty-msg'>No ODP issues found.</p>")
            
            # Bugs Missing Labels
            if not no_label_df.empty:
                f.write("<h3 class='warning'>⚠️ Bugs Missing Labels</h3>")
                f.write(no_label_df.to_html(index=False, escape=False))
            
            # Help Tickets
            f.write("<h2>4. Help Tickets</h2>")
            if not help_df.empty:
                f.write(help_df.to_html(index=False, escape=False))
            else:
                f.write("<p class='empty-msg'>No Help tickets found.</p>")
            
            # PagerDuty Alerts
            f.write("<h2>5. PagerDuty Alerts (High Urgency)</h2>")
            
            # Current Month (check config if provided)
            if not screenshot_manager or screenshot_manager.screenshot_config.pagerduty.current_month_enabled:
                f.write(self._render_pd_block(pd_1m_metrics, pd_1m_graph, f"Current Month ({month}/{year})"))
            
            # Last 180 Days (check config if provided)
            if not screenshot_manager or screenshot_manager.screenshot_config.pagerduty.last_180_days_enabled:
                f.write(self._render_pd_block(pd_180d_metrics, pd_180d_graph, "Last 180 Days Trend"))
            
            # Detail Table
            f.write("<h3 class='sub-header'>Alert Detail Table (Current Month)</h3>")
            if not pd_table_df.empty:
                f.write(pd_table_df.to_html(index=False, escape=False))
            else:
                f.write("<p class='empty-msg'>No alert detail data available.</p>")
            
            # Datadog Screenshots (optional)
            if datadog_screenshots:
                f.write("<h2>6. Datadog Dashboards</h2>")
                for screenshot_path in datadog_screenshots:
                    if os.path.exists(screenshot_path):
                        # Extract dashboard name from filename
                        filename = os.path.basename(screenshot_path)
                        dashboard_name = filename.replace("dashboard_", "").replace(".png", "")
                        f.write(f"<h3 class='sub-header'>Dashboard: {dashboard_name}</h3>")
                        f.write(f"<div class='img-container'><img src='{screenshot_path}' alt='Datadog Dashboard {dashboard_name}'></div>")
            
            f.write("</body></html>")
        
        return output_filename
    
    def _get_css_style(self) -> str:
        """Get CSS styles for the report."""
        return """
        <style>
            body { font-family: 'Segoe UI', sans-serif; padding: 40px; color: #333; max-width: 1200px; margin: 0 auto; background-color: #f4f5f7; }
            h1 { color: #172b4d; border-bottom: 3px solid #0052cc; padding-bottom: 10px; }
            h2 { color: #0052cc; margin-top: 40px; border-bottom: 1px solid #dfe1e6; padding-bottom: 5px; }
            h3.sub-header { 
                color: #42526e; 
                margin-top: 30px; 
                font-size: 18px; 
                border-left: 4px solid #0052cc; 
                padding-left: 10px; 
                margin-bottom: 15px;
            }
            table { border-collapse: collapse; width: 100%; margin-bottom: 20px; background-color: #fff; }
            th, td { border: 1px solid #dfe1e6; padding: 12px; text-align: left; }
            th { background-color: #f4f5f7; color: #172b4d; }
            .stat-container {
                display: flex;
                justify-content: space-between;
                gap: 15px;
                margin-bottom: 20px;
            }
            .stat-card {
                flex: 1;
                background: #fff;
                border: 1px solid #dfe1e6;
                border-radius: 8px;
                padding: 20px;
                text-align: center;
                box-shadow: 0 1px 2px rgba(9, 30, 66, 0.25);
            }
            .stat-value {
                font-size: 24px;
                font-weight: bold;
                color: #0052cc;
                margin-bottom: 5px;
                display: block;
            }
            .stat-label {
                font-size: 12px;
                color: #6b778c;
                text-transform: uppercase;
                font-weight: 700;
                letter-spacing: 0.5px;
            }
            .placeholder-box {
                border: 2px dashed #bdc3c7; background-color: #ecf0f1; color: #7f8c8d;
                padding: 40px; text-align: center; margin: 20px 0; border-radius: 8px;
            }
            .img-container { 
                text-align: center; 
                border: 1px solid #dfe1e6; 
                padding: 15px; 
                background: #fff;
                border-radius: 8px;
                margin-top: 10px;
            }
            img { max-width: 100%; height: auto; }
            .warning { color: #de350b; margin-top: 30px; }
            .empty-msg { font-style: italic; color: #7a869a; }
        </style>
        """
    
    def _render_pd_block(self, metrics: dict, graph_path: Optional[str], title: str) -> str:
        """
        Render PagerDuty block with screenshot.
        
        Args:
            metrics: Metrics dict (not used currently)
            graph_path: Path to screenshot image
            title: Section title
        
        Returns:
            HTML string
        """
        html = f"<h3 class='sub-header'>{title}</h3>"
        
        if graph_path and os.path.exists(graph_path):
            html += f"<div class='img-container'><img src='{graph_path}' alt='PD Graph'></div>"
        else:
            html += "<p class='empty-msg'>No PagerDuty data available for this period.</p>"
        
        return html

