import sqlite3

import pandas as pd

conn = sqlite3.connect("data/warehouse.db")

with open("sql/analytics_queries.sql", encoding="utf-8") as f:
    text = f.read()

# Each query starts with "-- Q"; split the file into separate queries
for chunk in text.split("-- Q")[1:]:
    title, sql = chunk.split("\n", 1)
    print(f"\n=== Q{title} ===")
    print(pd.read_sql(sql, conn).to_string(index=False))

conn.close()