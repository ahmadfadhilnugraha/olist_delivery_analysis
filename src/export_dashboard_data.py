import duckdb, os

os.makedirs("app/data", exist_ok=True)
con = duckdb.connect("data/olist.duckdb", read_only=True)

BASE = """WITH d AS (
  SELECT o.*, c.customer_state,
         (o.order_delivered_customer_date > o.order_estimated_delivery_date)::INT AS is_late,
         date_diff('day', o.order_purchase_timestamp, o.order_delivered_customer_date) AS delivery_days,
         date_diff('day', o.order_purchase_timestamp, o.order_estimated_delivery_date) AS promised_days
  FROM orders o JOIN customers c USING (customer_id)
  WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
)
"""

queries = {
    "by_state": """SELECT customer_state, COUNT(*) AS orders, SUM(is_late) AS late_orders,
        AVG(is_late) AS late_rate, AVG(delivery_days) AS actual_days, AVG(promised_days) AS promised_days
        FROM d GROUP BY 1""",
    "by_month": """SELECT date_trunc('month', order_purchase_timestamp) AS month, COUNT(*) AS orders,
        AVG(is_late) AS late_rate, AVG(delivery_days) AS actual_days, AVG(promised_days) AS promised_days
        FROM d GROUP BY 1 HAVING COUNT(*) >= 500 ORDER BY 1""",
    "reviews": """SELECT is_late, COUNT(*) AS orders, AVG(r.review_score) AS avg_review
        FROM d JOIN (SELECT order_id, AVG(review_score) AS review_score
                     FROM order_reviews GROUP BY 1) r USING (order_id)
        GROUP BY 1""",
}

for name, q in queries.items():
    con.sql(BASE + q).df().to_csv(f"app/data/{name}.csv", index=False)
    print(f"Saved app/data/{name}.csv")

con.sql("""
SELECT seller_state, customer_state, COUNT(*) AS orders,
       MEDIAN(distance_km) AS distance_km, MEDIAN(promised_days) AS promised_days
FROM features GROUP BY 1, 2
""").df().to_csv("app/data/routes.csv", index=False)
print("Saved app/data/routes.csv")

num = con.sql("""SELECT n_items, total_price, total_freight, total_weight_g,
                        total_volume_cm3, promised_days FROM features""").df()
num.quantile([0.01, 0.99]).T.rename(columns={0.01: "lo", 0.99: "hi"}).to_csv("app/data/ranges.csv")
print("Saved app/data/ranges.csv")