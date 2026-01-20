# Quick Start Guide

Get your veterinary hospital BI dashboard up and running in 5 minutes!

## Prerequisites

- Python 3.8 or higher installed
- CSV exports from your practice management system
- 10 minutes of time

## Step-by-Step Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:

- pandas (data processing)
- streamlit (dashboard)
- plotly (visualizations)
- openpyxl (Excel support)
- PyYAML (configuration)

### 2. Verify Your Data Files

Make sure these files are in the `data/raw/` directory:

- ✅ Animals-2025-10-14-20-18-31.csv
- ✅ Contacts-2025-10-14-20-18-26.csv
- ✅ Appointment Status-2025-10-14-20-20-26.csv
- ✅ Invoice_Credit Summary-2025-10-14-20-19-55.csv
- ✅ Receipts-2025-10-14-20-19-38.csv
- ✅ Vet Hospital 08.25.xlsx

**Note**: If your file names are different, update them in `config/config.yaml`

### 3. Configure Date Range (Optional)

Edit `config/config.yaml` to set your analysis period:

```yaml
date_range:
  start_date: "2025-01-01" # Change this
  end_date: "2025-08-31" # And this
```

### 4. Run the Pipeline

Process your data:

```bash
python run_pipeline.py
```

This will:

- Extract data from CSV files ⚙️
- Clean and normalize records 🧹
- Load into SQLite database 💾
- Calculate all metrics 📊

You'll see output like:

```
📊 KEY BUSINESS METRICS
────────────────────────────────────
  New Clients:              150
  Active Clients:           450
  Customer Acquisition Cost: $125.00
  Retention Rate:           85.5%
  Follow-up Compliance:     78.2%
  Avg Transaction Value:    $250.00
```

### 5. Launch the Dashboard

```bash
streamlit run dashboard/app.py
```

The dashboard will open automatically in your browser at `http://localhost:8501`

## Using the Dashboard

### Key Features

1. **Metric Cards** (top of page)

   - 6 key business metrics at a glance
   - Hover for explanations

2. **Trends & Analytics**

   - New clients over time
   - Monthly revenue
   - Client retention trend
   - Follow-up compliance

3. **Top Clients Table**

   - View top 20 (or more) clients by lifetime value
   - Sortable columns
   - Download as CSV

4. **Refresh Data** (sidebar)
   - Click to reload data from CSV files
   - Use when you have new data

### Navigation

- **Sidebar**: Controls and settings
- **Main Area**: Metrics and charts
- **Scroll Down**: More visualizations and tables

## Updating Data

When you have new CSV exports:

1. Replace files in `data/raw/` directory
2. Open the dashboard (or refresh browser if already open)
3. Click "🔄 Refresh Data" button in sidebar
4. Wait 30-60 seconds for processing
5. Metrics update automatically

## Troubleshooting

### "Database not found"

→ Click "Initialize Data" button in dashboard, OR run `python run_pipeline.py`

### "Error loading metrics"

→ Check that CSV files are in `data/raw/` and names match `config/config.yaml`

### "No new client data available"

→ Verify date range in config includes dates with actual client data

### Charts are empty

→ Check date range matches your data period

### Marketing spend is N/A

→ Verify Excel file name, sheet name, and row number in config

## Tips

- **First time?** Run `python run_pipeline.py` before launching dashboard
- **Testing?** Run individual modules: `python pipeline/extract.py`
- **Need help?** Check the full README.md for detailed documentation
- **Customize?** Edit `config/config.yaml` for business rules

## What's Next?

- **Explore the metrics**: Understand your business health
- **Identify trends**: Find growth opportunities
- **Track retention**: See which clients are staying
- **Optimize marketing**: Calculate ROI with CAC vs CLV
- **Plan follow-ups**: Monitor compliance rates

## Common Workflows

### Weekly Review

1. Export new data from practice management system
2. Replace CSV files in `data/raw/`
3. Click "Refresh Data" in dashboard
4. Review metrics and trends

### Monthly Analysis

1. Update date range in config to current month
2. Run pipeline: `python run_pipeline.py`
3. Export top clients CSV for team review
4. Compare metrics to previous month

### Quarterly Planning

1. Set date range to full quarter
2. Analyze retention trends
3. Calculate marketing ROI (CLV vs CAC)
4. Plan budget for next quarter

---

**Need more help?** See README.md for full documentation.

**Questions?** Review the troubleshooting section above.

**Ready to analyze?** Run `streamlit run dashboard/app.py` and explore your data! 🚀
