import random
from pathlib import Path

import pandas as pd

RAW = Path("data/raw")
jobs_cols = pd.read_csv(RAW / "jobs.csv", dtype=str, nrows=0).columns

existing = pd.read_csv(RAW / "jobs.csv", dtype=str)
last = max(int(j[1:]) for j in existing["job_id"])      # e.g. J0300 -> 300

NEW = [  # (service, revenue, date)  one lowercase name + one UK-format date on purpose
    ("Post-Construction", 2_400_000, "2026-11-03"),
    ("Residential",         380_000, "2026-11-05"),
    ("carpet",              260_000, "14/11/2026"),
    ("Fumigation",          420_000, "2026-11-18"),
    ("Upholstery",          190_000, "2026-11-21"),
    ("Post-Construction", 1_900_000, "2026-11-25"),
]

jobs, expenses = [], []
for i, (service, revenue, job_date) in enumerate(NEW, start=1):
    job_id = f"J{last + i:04d}"
    line_id = f"{job_id}-1"
    jobs.append({"line_id": line_id, "job_id": job_id, "job_date": job_date,
                 "customer_id": f"C{random.randint(1, 60):03d}",
                 "service_name": service,
                 "area": random.choice(["Kololo", "Ntinda", "Kira", "Muyenga"]),
                 "revenue": revenue})
    for etype, pct in [("Labour", .35), ("Materials", .10), ("Transport", .05)]:
        expenses.append({"line_id": line_id, "expense_type": etype,
                         "amount": round(revenue * pct, -2)})

pd.DataFrame(jobs)[jobs_cols].to_csv(RAW / "jobs.csv", mode="a", header=False, index=False)
pd.DataFrame(expenses).to_csv(RAW / "expenses.csv", mode="a", header=False, index=False)

print(f"Added {len(jobs)} new jobs ({jobs[0]['job_id']} to {jobs[-1]['job_id']}) to the raw files")