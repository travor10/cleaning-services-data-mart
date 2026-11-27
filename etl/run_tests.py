import sqlite3

from build_warehouse import build

DB = "data/warehouse.db"
results = []


def check(name, actual, expected=0):
    status = "PASS" if actual == expected else "FAIL"
    results.append((name, expected, actual, status))


conn = sqlite3.connect(DB)


def scalar(sql):
    return conn.execute(sql).fetchone()[0]


# T1: no duplicate job lines in the fact table
check("T1 No duplicate line_ids in fact",
      scalar("SELECT COUNT(*) - COUNT(DISTINCT line_id) FROM fact_job_service"))

# T2: every fact row has all four dimension keys
check("T2 No missing dimension keys",
      scalar("""SELECT COUNT(*) FROM fact_job_service
                WHERE date_key IS NULL OR customer_key IS NULL
                   OR service_key IS NULL OR location_key IS NULL"""))

# T3: every foreign key points to a real dimension row
check("T3 No orphan foreign keys",
      len(conn.execute("PRAGMA foreign_key_check").fetchall()))

# T4: gross_profit = revenue - total_cost on every row
check("T4 Profit formula correct",
      scalar("""SELECT COUNT(*) FROM fact_job_service
                WHERE ABS(gross_profit - (revenue - total_cost)) > 0.01"""))

# T5: no zero or negative revenue
check("T5 No non-positive revenue",
      scalar("SELECT COUNT(*) FROM fact_job_service WHERE revenue <= 0"))

# T6: service names standardised (exactly 5 services)
check("T6 Exactly 5 standard services",
      scalar("SELECT COUNT(*) FROM dim_service"), 5)

# T7: row reconciliation, staging (unique lines) vs fact
check("T7 Fact rows = unique staged lines",
      scalar("SELECT COUNT(*) FROM fact_job_service"),
      scalar("SELECT COUNT(DISTINCT line_id) FROM stg_jobs"))

# T8: revenue reconciliation, staging (unique lines) vs fact
check("T8 Fact revenue = staged revenue",
      round(scalar("SELECT SUM(revenue) FROM fact_job_service")),
      round(scalar("""SELECT SUM(CAST(revenue AS REAL))
                      FROM (SELECT DISTINCT line_id, revenue FROM stg_jobs)""")))

# T9: repeatability, running the ETL again gives the same result
before = scalar("SELECT COUNT(*) FROM fact_job_service")
rev_before = round(scalar("SELECT SUM(revenue) FROM fact_job_service"))
conn.close()

build()

conn = sqlite3.connect(DB)
check("T9 Rerun gives same row count",
      scalar("SELECT COUNT(*) FROM fact_job_service"), before)
check("T9b Rerun gives same revenue",
      round(scalar("SELECT SUM(revenue) FROM fact_job_service")), rev_before)
conn.close()

# ---------- Report ----------
print("\n" + "=" * 62)
print(f"{'Test':<40}{'Expected':>9}{'Actual':>9}  Result")
print("-" * 62)
for name, exp, act, status in results:
    print(f"{name:<40}{exp:>9}{act:>9}  {status}")
passed = sum(1 for r in results if r[3] == "PASS")
print("=" * 62)
print(f"{passed} of {len(results)} tests passed")