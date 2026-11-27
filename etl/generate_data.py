import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from faker import Faker

random.seed(42)
Faker.seed(42)
fake = Faker()

# ---------- Business rules (fictional cleaning company, UGX) ----------
SERVICES = {
    "Post-Construction": (800_000, 3_000_000),
    "Residential":       (200_000, 500_000),
    "Carpet":            (100_000, 400_000),
    "Upholstery":        (80_000, 300_000),
    "Fumigation":        (150_000, 600_000),
}

# (labour, materials, transport) cost ranges as a share of revenue
COST_PROFILE = {
    "Post-Construction": ((.45, .58), (.08, .14), (.06, .10)),
    "Residential":       ((.30, .40), (.06, .10), (.03, .06)),
    "Carpet":            ((.25, .35), (.12, .20), (.03, .06)),
    "Upholstery":        ((.22, .32), (.10, .16), (.02, .05)),
    "Fumigation":        ((.18, .28), (.20, .30), (.03, .06)),
}

AREAS = ["Kololo", "Muyenga", "Ntinda", "Bugolobi", "Nakasero",
         "Entebbe", "Mukono", "Kira", "Najjera", "Munyonyo"]
CUSTOMER_TYPES = ["Residential", "Commercial", "Developer"]
START = date(2025, 11, 1)

out = Path("data/raw")
out.mkdir(parents=True, exist_ok=True)

# ---------- 1. Customers ----------
customers = []
for i in range(1, 61):
    ctype = random.choice(CUSTOMER_TYPES)
    name = fake.name() if ctype == "Residential" else fake.company()
    city = random.choice(["Kampala", "Entebbe", "Mukono"])
    if random.random() < 0.15:          # deliberate mess: inconsistent casing
        city = city.upper()
    customers.append({"customer_id": f"C{i:03d}", "customer_name": name,
                      "customer_type": ctype, "city": city})

# ---------- 2. Job lines + 3. Expenses ----------
jobs, expenses = [], []
for j in range(1, 301):                       # 300 jobs
    job_id = f"J{j:04d}"
    # steady growth: more jobs in later months
    job_date = START + timedelta(days=int(random.triangular(0, 364, 364)))
    customer = random.choice(customers)["customer_id"]
    area = random.choice(AREAS)
    n_lines = 2 if random.random() < 0.3 else 1   # some jobs have 2 services
    for k, service in enumerate(random.sample(list(SERVICES), n_lines), start=1):
        line_id = f"{job_id}-{k}"
        lo, hi = SERVICES[service]
        revenue = round(random.randint(lo, hi), -4)
        jobs.append({"line_id": line_id, "job_id": job_id, "job_date": job_date,
                     "customer_id": customer, "service_name": service,
                     "area": area, "revenue": revenue})

        # each service has its own cost profile
        lab, mat, trn = COST_PROFILE[service]
        for etype, pct in {"Labour": random.uniform(*lab),
                           "Materials": random.uniform(*mat),
                           "Transport": random.uniform(*trn)}.items():
            if etype == "Transport" and random.random() < 0.05:
                continue                          # deliberate mess: missing cost
            expenses.append({"line_id": line_id, "expense_type": etype,
                             "amount": round(revenue * pct, -2)})

# ---------- Deliberate mess in the jobs file ----------
for row in jobs:
    if random.random() < 0.10:                    # inconsistent service names
        row["service_name"] = random.choice(
            [row["service_name"].lower(), row["service_name"].upper(),
             row["service_name"].replace("-", " ")])
    if random.random() < 0.15:                    # mixed date formats
        row["job_date"] = row["job_date"].strftime("%d/%m/%Y")
    else:
        row["job_date"] = row["job_date"].isoformat()
    if random.random() < 0.03:                    # missing area
        row["area"] = None
jobs.extend(random.sample(jobs, 5))               # 5 duplicate rows

# ---------- Save ----------
pd.DataFrame(customers).to_csv(out / "customers.csv", index=False)
pd.DataFrame(jobs).to_csv(out / "jobs.csv", index=False)
pd.DataFrame(expenses).to_csv(out / "expenses.csv", index=False)

print("customers:", len(customers), "| job lines:", len(jobs), "| expenses:", len(expenses))