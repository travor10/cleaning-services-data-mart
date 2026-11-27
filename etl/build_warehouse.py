import sqlite3
from datetime import datetime

import pandas as pd

DB = "data/warehouse.db"

SERVICE_MAP = {
    "post construction": "Post-Construction",
    "residential": "Residential",
    "carpet": "Carpet",
    "upholstery": "Upholstery",
    "fumigation": "Fumigation",
}

DDL = """
DROP TABLE IF EXISTS fact_job_service;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_service;
DROP TABLE IF EXISTS dim_location;

CREATE TABLE dim_date (
    date_key   INTEGER PRIMARY KEY,
    full_date  TEXT, day INTEGER, month INTEGER,
    month_name TEXT, quarter INTEGER, year INTEGER
);
CREATE TABLE dim_customer (
    customer_key  INTEGER PRIMARY KEY,
    customer_id   TEXT, customer_name TEXT,
    customer_type TEXT, city TEXT
);
CREATE TABLE dim_service (
    service_key  INTEGER PRIMARY KEY,
    service_name TEXT
);
CREATE TABLE dim_location (
    location_key INTEGER PRIMARY KEY,
    area         TEXT
);
CREATE TABLE fact_job_service (
    line_id        TEXT PRIMARY KEY,
    job_id         TEXT,
    date_key       INTEGER REFERENCES dim_date(date_key),
    customer_key   INTEGER REFERENCES dim_customer(customer_key),
    service_key    INTEGER REFERENCES dim_service(service_key),
    location_key   INTEGER REFERENCES dim_location(location_key),
    revenue        REAL,
    labour_cost    REAL,
    material_cost  REAL,
    transport_cost REAL,
    total_cost     REAL,
    gross_profit   REAL
);
"""


def log(conn, step, rows):
    conn.execute(
        "INSERT INTO etl_run_log (step, rows_loaded, run_time) VALUES (?, ?, ?)",
        (step, rows, datetime.now().isoformat(timespec="seconds")),
    )


def build():
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA foreign_keys = ON")

    # ---------- EXTRACT (from staging) ----------
    jobs = pd.read_sql("SELECT * FROM stg_jobs", conn)
    cust = pd.read_sql("SELECT * FROM stg_customers", conn)
    exp = pd.read_sql("SELECT * FROM stg_expenses", conn)

    # ---------- TRANSFORM: jobs ----------
    before = len(jobs)
    jobs = jobs.drop_duplicates(subset="line_id").copy()
    print(f"Duplicates removed: {before - len(jobs)}")

    # Dates arrive in two formats: 2026-03-14 and 14/03/2026
    d_iso = pd.to_datetime(jobs["job_date"], format="%Y-%m-%d", errors="coerce")
    d_uk = pd.to_datetime(jobs["job_date"], format="%d/%m/%Y", errors="coerce")
    jobs["job_date"] = d_iso.fillna(d_uk)
    print(f"Unreadable dates: {jobs['job_date'].isna().sum()}")

    # Standardise service names
    key = jobs["service_name"].str.strip().str.lower().str.replace("-", " ", regex=False)
    jobs["service_name"] = key.map(SERVICE_MAP)
    bad = jobs["service_name"].isna().sum()
    print(f"Unknown service names: {bad}")

    jobs = jobs.dropna(subset=["job_date", "service_name"]).copy()

    missing_area = jobs["area"].isna().sum()
    jobs["area"] = jobs["area"].fillna("Unknown").str.strip()
    print(f"Missing areas set to 'Unknown': {missing_area}")

    jobs["revenue"] = pd.to_numeric(jobs["revenue"])

    # ---------- TRANSFORM: customers ----------
    cust["city"] = cust["city"].str.strip().str.title()

    # ---------- TRANSFORM: expenses (one row per line) ----------
    exp["amount"] = pd.to_numeric(exp["amount"])
    exp = exp.pivot_table(index="line_id", columns="expense_type",
                          values="amount", aggfunc="sum").reset_index()
    exp = exp.rename(columns={"Labour": "labour_cost",
                              "Materials": "material_cost",
                              "Transport": "transport_cost"})

    # ---------- LOAD: dimensions ----------
    conn.executescript(DDL)

    dates = pd.date_range(jobs["job_date"].min(), jobs["job_date"].max())
    dim_date = pd.DataFrame({
        "date_key": dates.strftime("%Y%m%d").astype(int),
        "full_date": dates.strftime("%Y-%m-%d"),
        "day": dates.day, "month": dates.month,
        "month_name": dates.strftime("%B"),
        "quarter": dates.quarter, "year": dates.year,
    })

    dim_customer = cust.copy()
    dim_customer.insert(0, "customer_key", range(1, len(dim_customer) + 1))

    dim_service = pd.DataFrame({"service_name": sorted(SERVICE_MAP.values())})
    dim_service.insert(0, "service_key", range(1, len(dim_service) + 1))

    dim_location = pd.DataFrame({"area": sorted(jobs["area"].unique())})
    dim_location.insert(0, "location_key", range(1, len(dim_location) + 1))

    for name, df in [("dim_date", dim_date), ("dim_customer", dim_customer),
                     ("dim_service", dim_service), ("dim_location", dim_location)]:
        df.to_sql(name, conn, if_exists="append", index=False)
        log(conn, f"load {name}", len(df))

    # ---------- LOAD: fact (swap names for surrogate keys) ----------
    fact = (jobs
            .merge(dim_customer[["customer_key", "customer_id"]], on="customer_id", how="left")
            .merge(dim_service[["service_key", "service_name"]], on="service_name", how="left")
            .merge(dim_location[["location_key", "area"]], on="area", how="left")
            .merge(exp, on="line_id", how="left"))

    fact["date_key"] = fact["job_date"].dt.strftime("%Y%m%d").astype(int)

    missing_transport = fact["transport_cost"].isna().sum()
    print(f"Missing transport costs set to 0: {missing_transport}")
    for c in ["labour_cost", "material_cost", "transport_cost"]:
        fact[c] = fact[c].fillna(0)

    fact["total_cost"] = fact["labour_cost"] + fact["material_cost"] + fact["transport_cost"]
    fact["gross_profit"] = fact["revenue"] - fact["total_cost"]

    fact = fact[["line_id", "job_id", "date_key", "customer_key", "service_key",
                 "location_key", "revenue", "labour_cost", "material_cost",
                 "transport_cost", "total_cost", "gross_profit"]]
    fact.to_sql("fact_job_service", conn, if_exists="append", index=False)
    log(conn, "load fact_job_service", len(fact))

    conn.commit()
    conn.close()
    print(f"fact_job_service: {len(fact)} rows loaded")


if __name__ == "__main__":
    build()