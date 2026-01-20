"""Generate synthetic, schema-compatible demo inputs.

Creates fake CSV/XLSX files expected by the pipeline so the repo can be public
without any real client data.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from openpyxl import Workbook


FIRST_NAMES = ["Alex", "Jordan", "Taylor", "Casey", "Morgan", "Riley", "Avery", "Cameron"]
LAST_NAMES = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Garcia"]
PET_NAMES = ["Bella", "Max", "Luna", "Charlie", "Lucy", "Cooper", "Daisy", "Milo"]


def _rng(seed: int = 27) -> np.random.Generator:
    return np.random.default_rng(seed)


def _random_dates(r: np.random.Generator, start: pd.Timestamp, end: pd.Timestamp, n: int) -> list[str]:
    start_u = start.value // 10**9
    end_u = end.value // 10**9
    seconds = r.integers(start_u, end_u + 1, size=n, endpoint=True)
    dts = pd.to_datetime(seconds, unit="s")
    fmts = ["%Y-%m-%d", "%m/%d/%Y", "%m-%d-%Y"]
    chosen = r.choice(fmts, size=n)
    return [dt.strftime(fmt) for dt, fmt in zip(dts.to_pydatetime(), chosen)]


def _write_pnl_excel(path: Path, sheet_name: str, marketing_row: int, marketing_col: int, value: float) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name

    max_row = max(marketing_row, 40)
    max_col = max(marketing_col, 30)
    for rr in range(1, max_row + 1):
        for cc in range(1, max_col + 1):
            ws.cell(row=rr, column=cc, value=None)

    ws.cell(row=marketing_row, column=marketing_col, value=value)
    wb.save(path)


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    config_path = repo_root / "config" / "config.yaml"
    with config_path.open("r") as f:
        cfg = yaml.safe_load(f)

    raw_dir = repo_root / cfg["data"]["raw_dir"]
    raw_dir.mkdir(parents=True, exist_ok=True)

    start = pd.to_datetime(cfg["date_range"]["start_date"])
    end = pd.to_datetime(cfg["date_range"]["end_date"])
    files = cfg["files"]

    # Down-sampled demo sizes (fast to run)
    n_clients = 60
    n_patients = 90
    n_invoices = 600
    n_appts = 450

    r = _rng()

    client_ids = [f"C{idx:05d}" for idx in range(1, n_clients + 1)]
    first = r.choice(FIRST_NAMES, size=n_clients)
    last = r.choice(LAST_NAMES, size=n_clients)
    contacts = pd.DataFrame(
        {
            "Contact Code": client_ids,
            "Contact First Name": first,
            "Contact Last Name": last,
            "Email Addresses": [f"{f.lower()}.{l.lower()}@example.com" for f, l in zip(first, last)],
            "Mobile Numbers": [f"+1-555-{r.integers(100,999):03d}-{r.integers(1000,9999):04d}" for _ in range(n_clients)],
            "Contact Created At": _random_dates(r, start, end, n_clients),
            "Revenue Spend YTD": np.round(r.normal(loc=650.0, scale=400.0, size=n_clients).clip(0, None), 2),
            "Contact Is Active": r.choice(["YES", "NO"], size=n_clients, p=[0.9, 0.1]),
            # Some exports include this column; included to support mapping logic.
            "Owner Contact Code": client_ids,
        }
    )

    patient_ids = [f"A{idx:05d}" for idx in range(1, n_patients + 1)]
    animals = pd.DataFrame(
        {
            "Animal Id": patient_ids,
            "Animal Name": r.choice(PET_NAMES, size=n_patients),
            "Species": r.choice(["Dog", "Cat"], size=n_patients, p=[0.65, 0.35]),
            "Breed": r.choice(["Mixed", "Labrador Retriever", "Domestic Shorthair", "Golden Retriever"], size=n_patients),
            "Owner Contact Code": r.choice(np.array(client_ids), size=n_patients),
            "Animal Record Created At": _random_dates(r, start, end, n_patients),
            "Last Visit": _random_dates(r, start, end, n_patients),
        }
    )

    invoices_start = start - pd.Timedelta(days=365)
    invoice_ids = [f"INV-{idx:07d}" for idx in range(1, n_invoices + 1)]
    invoices = pd.DataFrame(
        {
            "Invoice": invoice_ids,
            "Contact Code": r.choice(np.array(client_ids), size=n_invoices),
            "Patient Code": r.choice(np.array(patient_ids), size=n_invoices),
            "Patient Name": r.choice(animals["Animal Name"].to_numpy(), size=n_invoices),
            "Date": _random_dates(r, invoices_start, end, n_invoices),
            "Invoice / Credits Amount Inc. TAX": np.round(r.gamma(shape=2.0, scale=110.0, size=n_invoices).clip(10, 2500), 2),
            "Status": r.choice(["Open", "Paid", "Closed"], size=n_invoices, p=[0.1, 0.7, 0.2]),
        }
    )

    receipts = pd.DataFrame(
        {
            "Date": _random_dates(r, invoices_start, end, n_invoices),
            "Number": invoices["Invoice"].to_numpy(),
            "Invoice Total": np.round(
                pd.to_numeric(invoices["Invoice / Credits Amount Inc. TAX"], errors="coerce").fillna(0).to_numpy()
                * r.uniform(0.7, 1.0, size=n_invoices),
                2,
            ),
        }
    )

    owner_first = r.choice(contacts["Contact First Name"].to_numpy(), size=n_appts)
    owner_last = r.choice(contacts["Contact Last Name"].to_numpy(), size=n_appts)
    owners = [f"{l}, {f}" for f, l in zip(owner_first, owner_last)]
    showed = r.choice([0, 1], size=n_appts, p=[0.15, 0.85])
    appointments = pd.DataFrame(
        {
            "Animal": r.choice(animals["Animal Name"].to_numpy(), size=n_appts),
            "Owner": owners,
            "Appointment Date/Time": _random_dates(r, start, end, n_appts),
            "Complete": showed,
            "Checked-out PAID": (showed & (r.random(n_appts) < 0.7)).astype(int),
            "Arrived - In Lobby": (showed & (r.random(n_appts) < 0.5)).astype(int),
        }
    )

    (raw_dir / files["contacts"]).write_text(contacts.to_csv(index=False), encoding="utf-8")
    (raw_dir / files["animals"]).write_text(animals.to_csv(index=False), encoding="utf-8")
    (raw_dir / files["appointments"]).write_text(appointments.to_csv(index=False), encoding="utf-8")
    (raw_dir / files["invoices"]).write_text(invoices.to_csv(index=False), encoding="utf-8")
    (raw_dir / files["receipts"]).write_text(receipts.to_csv(index=False), encoding="utf-8")

    pnl_name = files.get("pnl_excel")
    if pnl_name:
        _write_pnl_excel(
            raw_dir / pnl_name,
            sheet_name=files.get("pnl_sheet_name", "Summary P&L"),
            marketing_row=int(files.get("pnl_marketing_row", 35)),
            marketing_col=int(files.get("pnl_marketing_col", 28)),
            value=50000.0,
        )

    print(f"Wrote demo raw inputs to: {raw_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
