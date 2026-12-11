import duckdb

con = duckdb.connect("data/olist.duckdb")

con.execute("""
CREATE OR REPLACE TABLE features AS
WITH geo AS (
  SELECT geolocation_zip_code_prefix AS zip,
         AVG(geolocation_lat) AS lat, AVG(geolocation_lng) AS lng
  FROM geolocation
  WHERE geolocation_lat BETWEEN -34 AND 5.5
    AND geolocation_lng BETWEEN -74 AND -34
  GROUP BY 1
),
items AS (
  SELECT oi.order_id,
         COUNT(*) AS n_items,
         COUNT(DISTINCT oi.seller_id) AS n_sellers,
         SUM(oi.price) AS total_price,
         SUM(oi.freight_value) AS total_freight,
         SUM(p.product_weight_g)::DOUBLE AS total_weight_g,
         SUM(p.product_length_cm * p.product_height_cm * p.product_width_cm)::DOUBLE AS total_volume_cm3,
         ARG_MIN(oi.seller_id, oi.order_item_id) AS main_seller_id
  FROM order_items oi LEFT JOIN products p USING (product_id)
  GROUP BY oi.order_id
),
seller_orders AS (
  SELECT DISTINCT oi.seller_id, o.order_id, o.order_purchase_timestamp,
         o.order_delivered_customer_date,
         (o.order_delivered_customer_date > o.order_estimated_delivery_date)::INT AS late,
         date_diff('hour', o.order_purchase_timestamp, o.order_delivered_carrier_date) / 24.0 AS handoff_days
  FROM order_items oi JOIN orders o USING (order_id)
  WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
),
seller_history AS (
  SELECT cur.order_id,
         COUNT(prev.order_id) AS seller_prev_orders,
         AVG(prev.late) AS seller_prev_late_rate,
         AVG(prev.handoff_days) AS seller_prev_handoff_days
  FROM seller_orders cur
  LEFT JOIN seller_orders prev
    ON prev.seller_id = cur.seller_id
   AND prev.order_delivered_customer_date < cur.order_purchase_timestamp
  GROUP BY cur.order_id
)
SELECT
  o.order_id,
  o.order_purchase_timestamp AS purchase_ts,
  month(o.order_purchase_timestamp) AS purchase_month,
  dayofweek(o.order_purchase_timestamp) AS purchase_dow,
  hour(o.order_purchase_timestamp) AS purchase_hour,
  date_diff('day', o.order_purchase_timestamp, o.order_estimated_delivery_date) AS promised_days,
  c.customer_state,
  s.seller_state,
  (c.customer_state = s.seller_state)::INT AS same_state,
  i.n_items, i.n_sellers, i.total_price, i.total_freight,
  i.total_freight / NULLIF(i.total_price, 0) AS freight_ratio,
  i.total_weight_g, i.total_volume_cm3,
  2 * 6371 * asin(sqrt(
      pow(sin(radians(gs.lat - gc.lat) / 2), 2) +
      cos(radians(gc.lat)) * cos(radians(gs.lat)) *
      pow(sin(radians(gs.lng - gc.lng) / 2), 2))) AS distance_km,
  sh.seller_prev_orders, sh.seller_prev_late_rate, sh.seller_prev_handoff_days,
  (o.order_delivered_customer_date > o.order_estimated_delivery_date)::INT AS is_late
FROM orders o
JOIN customers c USING (customer_id)
JOIN items i USING (order_id)
JOIN sellers s ON s.seller_id = i.main_seller_id
LEFT JOIN geo gc ON gc.zip = c.customer_zip_code_prefix
LEFT JOIN geo gs ON gs.zip = s.seller_zip_code_prefix
LEFT JOIN seller_history sh ON sh.order_id = o.order_id
WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
""")

print(con.sql("SELECT COUNT(*) AS rows, ROUND(AVG(is_late) * 100, 2) AS late_pct FROM features"))
print(con.sql("SUMMARIZE features"))