# Datadog Dashboard & Widget Configuration Guide

This guide explains how to configure Datadog dashboards and widgets in `config/screenshots.yaml`.

## Overview

The configuration supports:

- **Dashboards with no widgets**: Takes full dashboard screenshot
- **Dashboards with 1 widget**: Takes widget screenshot(s) with time ranges
- **Dashboards with multiple widgets**: Takes screenshots of each enabled widget

## Configuration Structure

```yaml
datadog:
  enabled: true # Set to true to enable Datadog screenshots
  site: "datadoghq.com"
  dashboards:
    - id: "dashboard-id"
      enabled: true
      name: "Dashboard Name"
      url: "https://app.datadoghq.com/dashboard/..."
      filename: "dashboard_name.png" # Full dashboard screenshot (optional)
      wait_time: 5000
      widgets: # Optional - can be omitted for full dashboard only
        - name: "Widget Name"
          enabled: true
          widget_xpath: "//*[@id='widget_...']"
          time_input_xpath: "//*[@id='time_input_...']"
          filename: "widget_{month}_{year}.png"
          time_ranges:
            - name: "Last Month"
              months: 1
              filename_suffix: "1m"
            - name: "Last 6 Months"
              months: 6
              filename_suffix: "6m"
```

## Examples

### Example 1: Dashboard with No Widgets (Full Screenshot Only)

```yaml
- id: "brw-j8m-ykj"
  enabled: true
  name: "Airflow Dashboard"
  url: "https://app.datadoghq.com/dashboard/brw-j8m-ykj"
  filename: "dashboard_airflow.png"
  wait_time: 5000
  # No widgets - will take full dashboard screenshot
```

### Example 2: Dashboard with 1 Widget

```yaml
- id: "bbg-w2b-zmn"
  enabled: true
  name: "Secor Dashboard"
  url: "https://app.datadoghq.com/dashboard/bbg-w2b-zmn/data-platform-secor"
  filename: "dashboard_secor.png"
  wait_time: 5000
  widgets:
    - name: "System Health - Secor"
      enabled: true
      widget_xpath: "//*[@id='widget_4461324128445168']/div/div/div/div[1]"
      time_input_xpath: "//*[@id='druids_form_input-text_42']"
      filename: "secor_{month}_{year}.png"
      time_ranges:
        - name: "Last Month"
          months: 1
          filename_suffix: "last_month"
        - name: "Last 6 Months"
          months: 6
          filename_suffix: "last_6months"
```

### Example 3: Dashboard with Multiple Widgets

```yaml
- id: "example-dashboard"
  enabled: true
  name: "Example Dashboard"
  url: "https://app.datadoghq.com/dashboard/example"
  filename: "dashboard_example.png"
  wait_time: 5000
  widgets:
    - name: "Widget 1 - CPU Usage"
      enabled: true
      widget_xpath: "//*[@id='widget_cpu']"
      time_input_xpath: "//*[@id='time_input_1']"
      filename: "cpu_{month}_{year}.png"
      time_ranges:
        - name: "Last Month"
          months: 1
          filename_suffix: "1m"

    - name: "Widget 2 - Memory Usage"
      enabled: true
      widget_xpath: "//*[@id='widget_memory']"
      time_input_xpath: "//*[@id='time_input_2']"
      filename: "memory_{month}_{year}.png"
      time_ranges:
        - name: "Last Month"
          months: 1
          filename_suffix: "1m"
        - name: "Last 3 Months"
          months: 3
          filename_suffix: "3m"

    - name: "Widget 3 - Network"
      enabled: false # Disabled - won't be captured
      widget_xpath: "//*[@id='widget_network']"
      time_input_xpath: "//*[@id='time_input_3']"
      filename: "network_{month}_{year}.png"
      time_ranges:
        - name: "Last Month"
          months: 1
          filename_suffix: "1m"
```

## Configuration Fields

### Dashboard Fields

- **id**: Dashboard ID (required)
- **enabled**: Enable/disable this dashboard (default: true)
- **name**: Human-readable name (optional)
- **url**: Full dashboard URL (required)
- **filename**: Filename for full dashboard screenshot (optional, only used if no widgets)
- **wait_time**: Milliseconds to wait for dashboard to load (default: 5000)
- **widgets**: List of widget configurations (optional)

### Widget Fields

- **name**: Widget name/description (required)
- **enabled**: Enable/disable this widget (default: true)
- **widget_xpath**: XPath to the widget element to screenshot (required)
- **time_input_xpath**: XPath to the time range input field (required)
- **filename**: Filename template with {month} and {year} placeholders (required)
- **time_ranges**: List of time range configurations (required)

### Time Range Fields

- **name**: Time range name/description (required)
- **months**: Number of months to go back (required)
- **filename_suffix**: Suffix to add to filename (required)

## How It Works

1. **Dashboard with no widgets**: Takes full dashboard screenshot
2. **Dashboard with widgets**:
   - For each enabled widget
   - For each time range in the widget
   - Sets the time range
   - Takes screenshot of the widget only
   - Saves with filename: `{widget_filename}_{suffix}_{month}_{year}.png`

## Adding a New Dashboard

1. Open `config/screenshots.yaml`
2. Add a new entry under `datadog.dashboards`
3. Set `enabled: true` to enable it
4. Configure widgets if needed
5. No code changes required!

## Removing a Dashboard

1. Open `config/screenshots.yaml`
2. Set `enabled: false` or remove the entry entirely
3. No code changes required!

## Finding XPaths

To find widget and time input XPaths:

1. Open the dashboard in Chrome
2. Right-click on the widget → Inspect
3. Right-click on the element → Copy → Copy XPath
4. Use the XPath in the configuration

## Tips

- Use descriptive names for easy identification
- Test with `enabled: false` first, then enable
- Widgets are optional - you can have dashboards with 0, 1, or many widgets
- Time ranges are flexible - use any number of months
- Filename templates support `{month}` and `{year}` placeholders
