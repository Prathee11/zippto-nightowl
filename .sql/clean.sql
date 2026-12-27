CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv_auto('orders.csv', types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE std AS
SELECT * EXCLUDE (city, created_at),
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CASE WHEN source_system='legacy_pos'
    THEN CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP) + INTERVAL '330 minutes'
    ELSE CAST(created_at AS TIMESTAMP) END AS ts_ist
FROM raw;
CREATE OR REPLACE TABLE dedup AS SELECT * FROM std
QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY source_system)=1;
CREATE OR REPLACE TABLE clean AS SELECT * FROM dedup WHERE NOT is_test;
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund, min(ts_ist) AS refund_ts
FROM clean WHERE status='REFUNDED' GROUP BY 1;
CREATE OR REPLACE TABLE orders AS
SELECT c.*, coalesce(r.refund,0) AS refund, ts_ist >= TIMESTAMP '2026-09-28' AS post,
  hour(ts_ist)<4 AS night
FROM clean c LEFT JOIN refunds r USING(order_id) WHERE status='DELIVERED';
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv_auto('stores.csv');
CREATE OR REPLACE TABLE exp AS SELECT * FROM read_csv_auto('experiment_assignment.csv');
CREATE OR REPLACE TABLE cust AS SELECT * FROM read_csv_auto('customers.csv');
-- every night-enabled store on every night since launch, including empty ones
CREATE OR REPLACE TABLE costs AS SELECT gross_margin_on_goods, packaging_cost_per_order, night_store_cost_per_store_per_night_inr FROM read_json_auto('cost_sheet.json');
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, d::DATE AS night_date, c.night_store_cost_per_store_per_night_inr AS fixed_cost
FROM stores s CROSS JOIN costs c CROSS JOIN
 range(TIMESTAMP '2026-09-28', TIMESTAMP '2026-11-23', INTERVAL 1 DAY) t(d) WHERE s.night_enabled;
CREATE OR REPLACE TABLE fact AS
WITH n AS (SELECT store_id, ts_ist::DATE d, count(*) k FROM orders WHERE night AND post GROUP BY ALL),
r AS (SELECT * FROM read_csv_auto('cost_rider_by_hour.csv'))
SELECT o.*, e.experiment_group AS grp,
 CASE WHEN hour(ts_ist)<4 THEN '1 Night 00-04' WHEN hour(ts_ist)<12 THEN '2 Morning 04-12'
      WHEN hour(ts_ist)<17 THEN '3 Afternoon 12-17' WHEN hour(ts_ist)<22 THEN '4 Evening 17-22' ELSE '5 Late 22-24' END AS band,
 date_trunc('week', ts_ist)::DATE AS week,
 c.gross_margin_on_goods*(gmv-discount)+delivery_fee AS net_rev, r.rider_cost_per_order AS rider, c.packaging_cost_per_order AS pack,
 CASE WHEN night AND post THEN c.night_store_cost_per_store_per_night_inr/n.k ELSE 0 END AS store_cost,
 c.gross_margin_on_goods*(gmv-discount)+delivery_fee-r.rider_cost_per_order-c.packaging_cost_per_order AS var_cm,
 (delivered_minutes<=promised_minutes)::INT AS on_time
FROM orders o JOIN r ON r.hour=hour(o.ts_ist) CROSS JOIN costs c
LEFT JOIN n ON n.store_id=o.store_id AND n.d=o.ts_ist::DATE
LEFT JOIN exp e USING(customer_id);

-- Store-night calendar carries every fixed charge, including zero-order nights.
CREATE OR REPLACE TABLE store_night_summary AS
WITH actual AS (
  SELECT store_id, ts_ist::DATE AS night_date, COUNT(*) AS orders, SUM(var_cm) AS variable_margin
  FROM fact WHERE night AND post GROUP BY 1,2
)
SELECT s.*, COALESCE(a.orders,0) AS orders, COALESCE(a.variable_margin,0) AS variable_margin,
       COALESCE(a.variable_margin,0)-s.fixed_cost AS contribution
FROM store_nights s LEFT JOIN actual a USING(store_id,night_date);
