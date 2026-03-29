import sqlite3
import pandas as pd

conn = sqlite3.connect("data/retail360.db")

# Your first business insight query
query = """
SELECT 
    order_year,
    order_month,
    COUNT(DISTINCT order_id)  AS orders,
    ROUND(SUM(price), 2)      AS revenue
FROM sales
GROUP BY order_year, order_month
ORDER BY order_year, order_month
"""
result = pd.read_sql(query, conn)
print(result)
conn.close()