import sqlite3

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Cleaning Data Mart", layout="wide")
st.title("Cleaning Services: Financial & Operational Dashboard")
st.caption("Data mart built from simulated data | Python ETL → SQLite star schema → Streamlit")

QUERY = """
SELECT f.line_id, f.job_id, f.revenue, f.labour_cost, f.material_cost,
       f.transport_cost, f.total_cost, f.gross_profit,
       d.full_date, s.service_name, c.customer_name, c.customer_type, l.area
FROM fact_job_service f
JOIN dim_date d     ON f.date_key     = d.date_key
JOIN dim_service s  ON f.service_key  = s.service_key
JOIN dim_customer c ON f.customer_key = c.customer_key
JOIN dim_location l ON f.location_key = l.location_key
"""


def load(query):
    conn = sqlite3.connect("data/warehouse.db")
    df = pd.read_sql(query, conn)
    conn.close()
    return df


df = load(QUERY)
df["month"] = df["full_date"].str[:7]          # e.g. 2026-03

# ---------- Sidebar filters ----------
st.sidebar.header("Filters")

months = sorted(df["month"].unique())
start, end = st.sidebar.select_slider("Period", options=months,
                                      value=(months[0], months[-1]))

services = sorted(df["service_name"].unique())
chosen_services = st.sidebar.multiselect("Service", services, default=services)

ctypes = sorted(df["customer_type"].unique())
chosen_types = st.sidebar.multiselect("Customer type", ctypes, default=ctypes)

df = df[(df["month"] >= start) & (df["month"] <= end)
        & (df["service_name"].isin(chosen_services))
        & (df["customer_type"].isin(chosen_types))]

if df.empty:
    st.warning("No data for these filters.")
    st.stop()

# ---------- KPI cards ----------
revenue = df["revenue"].sum()
cost = df["total_cost"].sum()
profit = df["gross_profit"].sum()

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Revenue", f"UGX {revenue/1e6:,.1f}M")
k2.metric("Direct costs", f"UGX {cost/1e6:,.1f}M")
k3.metric("Gross profit", f"UGX {profit/1e6:,.1f}M")
k4.metric("Gross margin", f"{100*profit/revenue:.1f}%")
k5.metric("Jobs", f"{df['job_id'].nunique()}")

st.divider()

# ---------- Row 1: trend + revenue by service ----------
left, right = st.columns(2)

with left:
    st.subheader("Monthly revenue vs direct costs")
    monthly = df.groupby("month")[["revenue", "total_cost"]].sum()
    st.line_chart(monthly)

with right:
    st.subheader("Revenue by service")
    st.bar_chart(df.groupby("service_name")["revenue"].sum())

# ---------- Row 2: margin by service + top customers ----------
left, right = st.columns(2)

with left:
    st.subheader("Gross margin % by service")
    by_service = df.groupby("service_name")[["revenue", "gross_profit"]].sum()
    margin = (100 * by_service["gross_profit"] / by_service["revenue"]).round(1)
    st.bar_chart(margin)

with right:
    st.subheader("Top 10 customers by revenue")
    top = (df.groupby(["customer_name", "customer_type"])
             .agg(jobs=("job_id", "nunique"), revenue=("revenue", "sum"))
             .sort_values("revenue", ascending=False)
             .head(10)
             .reset_index())
    st.dataframe(top, hide_index=True, width="stretch")

# ---------- ETL log (proves the pipeline ran) ----------
with st.expander("ETL run log"):
    st.dataframe(load("SELECT * FROM etl_run_log ORDER BY run_id DESC LIMIT 12"),
                 hide_index=True, width="stretch")
    