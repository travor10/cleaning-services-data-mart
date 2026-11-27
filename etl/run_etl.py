from build_warehouse import build
from load_staging import load_staging

print("--- Step 1: staging ---")
load_staging()
print("--- Step 2: clean + build star schema ---")
build()
print("--- ETL complete ---")