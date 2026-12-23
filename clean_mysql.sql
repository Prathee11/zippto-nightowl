CREATE DATABASE IF NOT EXISTS zippto; USE zippto;
DROP TABLE IF EXISTS raw, stores, exp, rider_cost, std, dedup, clean, refunds, orders;
CREATE TABLE raw (order_id VARCHAR(20), customer_id VARCHAR(20), store_id VARCHAR(10), rider_id VARCHAR(10),
 city VARCHAR(20), created_at VARCHAR(25), source_system VARCHAR(12), status VARCHAR(12), gmv DECIMAL(10,2),
 discount DECIMAL(10,2), delivery_fee DECIMAL(10,2), promo_code VARCHAR(12), promised_minutes INT,
 delivered_minutes VARCHAR(10), is_test VARCHAR(6));
CREATE TABLE stores (store_id VARCHAR(10) PRIMARY KEY, city VARCHAR(20), night_enabled VARCHAR(6));
CREATE TABLE exp (customer_id VARCHAR(20) PRIMARY KEY, experiment_group VARCHAR(15), assigned_at DATE);
CREATE TABLE rider_cost (hr INT PRIMARY KEY, cost DECIMAL(6,2));

LOAD DATA LOCAL INFILE 'C:/zippto/orders.csv' INTO TABLE raw FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES;
LOAD DATA LOCAL INFILE 'C:/zippto/stores.csv' INTO TABLE stores FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES;
LOAD DATA LOCAL INFILE 'C:/zippto/experiment_assignment.csv' INTO TABLE exp FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES;
LOAD DATA LOCAL INFILE 'C:/zippto/cost_rider_by_hour.csv' INTO TABLE rider_cost FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES;

-- Clean: city names, then UTC to IST

CREATE TABLE std AS SELECT order_id, customer_id, store_id, status, gmv, discount, delivery_fee, promised_minutes,
 CAST(NULLIF(delivered_minutes,'') AS DECIMAL(6,1)) AS delivered_minutes,
 TRIM(REPLACE(is_test,'\r','')) AS is_test, source_system,
 CASE WHEN LOWER(TRIM(city)) IN ('mumbai','bombay') THEN 'Mumbai'
      WHEN LOWER(TRIM(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
      WHEN LOWER(TRIM(city)) IN ('gurugram','gurgaon') THEN 'Gurugram'
      WHEN LOWER(TRIM(city)) IN ('hyderabad','hyd') THEN 'Hyderabad' END AS city,
 CASE WHEN source_system='legacy_pos'
   THEN CAST(REPLACE(REPLACE(created_at,'T',' '),'Z','') AS DATETIME) + INTERVAL 330 MINUTE
   ELSE CAST(created_at AS DATETIME) END AS ts_ist
FROM raw;
CREATE TABLE dedup AS SELECT * FROM
 (SELECT std.*, ROW_NUMBER() OVER (PARTITION BY order_id, status ORDER BY source_system) AS rn FROM std) t WHERE rn=1;
CREATE TABLE clean AS SELECT * FROM dedup WHERE is_test='False';
CREATE TABLE refunds AS SELECT REPLACE(order_id,'-R','') AS order_id, -SUM(gmv) AS refund
 FROM clean WHERE status='REFUNDED' GROUP BY 1;
ALTER TABLE refunds ADD INDEX (order_id);
CREATE TABLE orders AS SELECT c.*, COALESCE(r.refund,0) AS refund,
 (c.ts_ist >= '2026-09-28') AS post, (HOUR(c.ts_ist) < 4) AS night
 FROM clean c LEFT JOIN refunds r ON r.order_id=c.order_id WHERE c.status='DELIVERED';

ALTER TABLE orders ADD INDEX (customer_id);