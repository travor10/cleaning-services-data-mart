import sqlite3
from datetime import datetime

import pandas as pd

DB = "data/warehouse.db"
RAW = "data/raw"


def load_staging():
    conn = sqlite3.connect(DB)

    # Log table: records every ETL step that runs
    conn.execute("""
        CREATE TABLE IF NOT EXISTS etl_run_log (
            run_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            step        TEXT,
            rows_loaded INTEGER,
            run_time    TEXT
        )
    """)

    for name in ["customers", "jobs", "expenses"]:
        # dtype=str keeps the raw data exactly as it came in
        df = pd.read_csv(f"{RAW}/{name}.csv", dtype=str)
        df.to_sql(f"stg_{name}", conn, if_exists="replace", index=False)

        conn.execute(
            "INSERT INTO etl_run_log (step, rows_loaded, run_time) VALUES (?, ?, ?)",
            (f"stage {name}", len(df), datetime.now().isoformat(timespec="seconds")),
        )
        print(f"stg_{name}: {len(df)} rows loaded")

    conn.commit()
    conn.close()


if __name__ == "__main__":
    load_staging()