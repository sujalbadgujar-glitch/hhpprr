# Health Review Tool (HPR)

Simple, production-ready tool to generate health review reports from Jira, PagerDuty, and Datadog.

## Quick Start

```bash
# 1. Install dependencies
pip install -e .
playwright install chromium

# 2. Configure credentials
cp .env.example .env
# Edit .env with your API keys

# 3. Configure screenshots (optional)
# Edit config/screenshots.yaml to customize which screenshots to capture

# 4. Generate report
python -m apps.cli.main --month 12 --year 2025
```

## Project Structure

```
hpr-tool/
├── apps/cli/main.py          # CLI entry point
├── core/
│   ├── adapters/             # External service integrations
│   │   ├── jira/            # Jira API & screenshots
│   │   ├── pagerduty/       # PagerDuty API & screenshots
│   │   └── datadog/         # Datadog API & screenshots
│   ├── services/            # Business logic
│   │   ├── orchestrator.py  # Main workflow
│   │   ├── report_service.py # HTML report generation
│   │   └── screenshot_manager.py # Screenshot config
│   ├── models.py            # Data models (Jira, PagerDuty)
│   └── utils.py             # Utility functions
├── config/
│   ├── settings.py          # Settings loader
│   └── screenshots.yaml     # Screenshot configuration
├── screenshots/              # Captured screenshots
│   ├── jira/
│   ├── pagerduty/
│   └── datadog/
└── examples/                 # Example scripts
```

## Configuration

### 1. Environment Variables (.env)

```bash
# Jira
JIRA_URL=https://your-domain.atlassian.net
JIRA_USER=your-email@example.com
JIRA_TOKEN=your-api-token
JIRA_EMAIL=your-email@example.com
JIRA_PASSWORD=your-password

# PagerDuty
PAGERDUTY_API_KEY=your-pagerduty-api-key
PAGERDUTY_USER_EMAIL=your-email@example.com
PAGERDUTY_REPORT_URL=https://your-domain.pagerduty.com/analytics/...
PAGERDUTY_ESCALATION_POLICY=Data Platform Escalation Policy
PAGERDUTY_TEAM=Data Platform
PAGERDUTY_URGENCY=High

# Datadog (optional)
DD_API_KEY=your-datadog-api-key
DD_APP_KEY=your-datadog-app-key
DATADOG_GOOGLE_EMAIL=your-email@gmail.com
DATADOG_GOOGLE_PASSWORD=your-google-password
```

### 2. Screenshot Configuration (config/screenshots.yaml)

Control which screenshots to capture:

```yaml
jira:
  enabled: true
  dashboard_id: "10193"
  screenshots:
    customer_bugs_by_severity:
      enabled: true
    sla_breached_customer_bugs:
      enabled: true

pagerduty:
  enabled: true
  screenshots:
    current_month:
      enabled: true
    last_180_days:
      enabled: true

datadog:
  enabled: false # Set to true to enable
  site: "datadoghq.com"
  dashboards:
    - id: "bbg-w2b-zmn"
      enabled: true
      name: "Secor Dashboard"
      filename: "dashboard_bbg-w2b-zmn.png"
```

## Usage

### Generate Full Report

```bash
# Current month
python -m apps.cli.main

# Specific month
python -m apps.cli.main --month 12 --year 2025
```

### Use Individual Components

```python
from core.adapters.jira.service import JiraService
from core.utils import get_month_date_range

start_date, end_date = get_month_date_range(12, 2025)
jira_service = JiraService()
df_ndp, df_odp, df_no_label = jira_service.fetch_prod_issues(start_date, end_date)
```

```python
from core.adapters.pagerduty.service import PagerDutyService

pd_service = PagerDutyService()
metrics = pd_service.calculate_metrics(start_date, end_date)
print(f"MTTA: {metrics.mtta_str}, MTTR: {metrics.mttr_str}")
```

```python
from core.adapters.jira.screenshot import JiraScreenshotService

jira_screenshot = JiraScreenshotService()
screenshots = jira_screenshot.screenshot_dashboard()
```

## Customization

### Adding a New Service

1. Create adapter in `core/adapters/newservice/`:

   - `client.py` - API client
   - `service.py` - Business logic
   - `screenshot.py` - Screenshots (optional)

2. Add to orchestrator in `core/services/orchestrator.py`

3. Update report service in `core/services/report_service.py`

### Customizing Screenshots

Edit `config/screenshots.yaml` to:

- Enable/disable services
- Configure individual screenshots
- Set custom filenames
- Configure domain-specific settings

### Customizing Report Template

Edit `core/services/report_service.py` to modify the HTML template.

## Troubleshooting

**Screenshots fail:**

- Run `playwright install chromium`
- Check browser state files in project root
- Verify credentials in `.env`

**Import errors:**

- Run `pip install -e .`

**Missing data:**

- Check date ranges
- Verify JQL queries in `config/settings.py`
- Ensure API keys have proper permissions

## Examples

See `examples/` directory for:

- `customize_screenshots_centralized.py` - Screenshot configuration examples
- `datadog_screenshots.py` - Datadog screenshot examples

## License

MIT License
