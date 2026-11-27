# Cleaning Services Data Mart

A data mart for a fictional cleaning company, built for a Data Warehousing course project.

**Pipeline:** simulated CSV sources → Python ETL (staging, cleaning, star schema) → SQLite → Streamlit dashboard

## Star schema

- Fact: `fact_job_service` (one row per service line on a job)
- Dimensions: `dim_date`, `dim_customer`, `dim_service`, `dim_location`

## How to run

    pip install -r requirements.txt
    python etl/generate_data.py
    python etl/run_etl.py
    python etl/run_queries.py
    python etl/run_tests.py
    streamlit run dashboard/app.py

## Live ETL demo

    python etl/add_new_jobs.py
    python etl/run_etl.py

All data is simulated. No real customer or business data is used.
