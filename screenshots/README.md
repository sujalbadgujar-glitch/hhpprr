# Screenshots Directory

Screenshots are organized by source and automatically captured when generating reports.

## Structure

```
screenshots/
├── jira/              # Jira dashboard graphs
├── pagerduty/         # PagerDuty analytics
├── datadog/            # Datadog dashboards (optional)
├── cloudwatch/        # CloudWatch dashboards (optional)
├── snowflake/         # Snowflake screenshots (manual)
└── custom/            # Custom screenshots (manual)
```

## Usage

**Automatic capture:** Screenshots are automatically taken when you run the HPR tool.

**Customize:** Edit `config/screenshots.yaml` to enable/disable specific screenshots.

**Manual screenshots:** Place any custom screenshots in `custom/` or `snowflake/` folders.

## Configuration

See `config/screenshots.yaml` to:

- Enable/disable services
- Configure which screenshots to capture
- Set custom filenames
