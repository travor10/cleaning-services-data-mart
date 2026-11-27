-- Q1: Monthly revenue, cost and profit (historical trend)
SELECT d.year, d.month, d.month_name,
       ROUND(SUM(f.revenue))      AS revenue,
       ROUND(SUM(f.total_cost))   AS cost,
       ROUND(SUM(f.gross_profit)) AS profit
FROM fact_job_service f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year, d.month, d.month_name
ORDER BY d.year, d.month;

-- Q2: Profitability by service
SELECT s.service_name,
       COUNT(*)                   AS service_lines,
       ROUND(SUM(f.revenue))      AS revenue,
       ROUND(SUM(f.gross_profit)) AS profit,
       ROUND(100.0 * SUM(f.gross_profit) / SUM(f.revenue), 1) AS margin_pct
FROM fact_job_service f
JOIN dim_service s ON f.service_key = s.service_key
GROUP BY s.service_name
ORDER BY profit DESC;

-- Q3: Top 10 customers by revenue
SELECT c.customer_name, c.customer_type,
       COUNT(DISTINCT f.job_id) AS jobs,
       ROUND(SUM(f.revenue))    AS revenue
FROM fact_job_service f
JOIN dim_customer c ON f.customer_key = c.customer_key
GROUP BY c.customer_name, c.customer_type
ORDER BY revenue DESC
LIMIT 10;

-- Q4: Cost structure by service (cost as % of revenue)
SELECT s.service_name,
       ROUND(100.0 * SUM(f.labour_cost)    / SUM(f.revenue), 1) AS labour_pct,
       ROUND(100.0 * SUM(f.material_cost)  / SUM(f.revenue), 1) AS material_pct,
       ROUND(100.0 * SUM(f.transport_cost) / SUM(f.revenue), 1) AS transport_pct
FROM fact_job_service f
JOIN dim_service s ON f.service_key = s.service_key
GROUP BY s.service_name;

-- Q5: Quarterly revenue by customer type
SELECT d.year, d.quarter, c.customer_type,
       ROUND(SUM(f.revenue)) AS revenue
FROM fact_job_service f
JOIN dim_date d     ON f.date_key = d.date_key
JOIN dim_customer c ON f.customer_key = c.customer_key
GROUP BY d.year, d.quarter, c.customer_type
ORDER BY d.year, d.quarter, revenue DESC;