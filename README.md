# Vet Hospital Business Intelligence Dashboard

A lightweight data pipeline + Streamlit dashboard that turns EzyVet report exports into practice-level KPIs.

This public repo ships with **fully synthetic demo data** (no real client data).

## What you need from EzyVet

Export the following reports from EzyVet and save them as CSV (names below match the default config).

- **Animals (Patients)** → CSV
- **Contacts (Clients)** → CSV
- **Appointment Status** → CSV
- **Invoice / Credit Summary** → CSV
- **Receipts** → CSV

(Optional for CAC)

- **P&L / Summary P&L** → Excel (`.xlsx`) used to read marketing spend from a configured cell.

### Date range guidance

- Export using a consistent date range (e.g. calendar year) that aligns with `config/config.yaml`.
- This project loads invoices/receipts from outside the analysis window as needed for retention calculations.

## Where to put files

1. Put your exported files in:

- `data/raw/`

2. Ensure filenames match `config/config.yaml` under `files:`.

By default this repo expects:

- `data/raw/Animals-2025-12-30-11-09-38.csv`
- `data/raw/Contacts-2025-12-30-11-11-37.csv`
- `data/raw/Appointment Status-2025-12-30-11-10-15.csv`
- `data/raw/Invoice_Credit Summary-2025-12-30-11-12-15.csv`
- `data/raw/Receipts-2025-12-30-11-12-46.csv`
- `data/raw/Vet Hospital 10.25.xlsx` (or update `pnl_excel`)

Tip: if your exports have different timestamps, either rename the files or just update `config/config.yaml`.

## Run the pipeline

Install deps:

```bash
pip install -r requirements.txt
```

Run the full ETL:

```bash
python run_pipeline.py
```

This will create/update the SQLite db at:

- `data/nh_dashboard.db`

## Run the dashboard

```bash
streamlit run dashboard/app.py
```

Then use the **Refresh Data** button to re-extract/rebuild the database.

## Demo data (safe for public repos)

This repo includes **synthetic** demo exports in `data/raw/` so you can run everything immediately.

To regenerate demo data:

```bash
python scripts/generate_fake_data.py
```

## Keeping real client data out of git

Recommended workflow:

- Keep this public repo **demo-only**.
- Put real exports in a **private repo** or a non-git folder.
- If you must use this repo locally with real exports, avoid committing changes in `data/raw/`.

## Pushing to your public GitHub repo

If you’re starting from this sanitized folder:

```bash
git init
git add .
git commit -m "Initial public release (sanitized demo data)"
git branch -M main
git remote add origin https://github.com/gundy27/vet-clinic-dashboard.git
git push -u origin main
```

## License

MIT License
