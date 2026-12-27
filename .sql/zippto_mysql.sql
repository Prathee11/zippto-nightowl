-- Zippto Night Owl, MySQL 8. Set the folder in each LOAD path before running.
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

-- Q1
SELECT COUNT(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, SUM(gmv-refund) AS net_gmv FROM orders WHERE post=1 GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT ROUND(100*AVG(night),2) AS night_share_pct FROM orders WHERE post=1;
-- Q4
SELECT night, ROUND(AVG(gmv),2) AS aov FROM orders WHERE post=1 GROUP BY night;
-- Q5
SELECT night, ROUND(100*AVG(delivered_minutes<=promised_minutes),2) AS on_time_pct FROM orders WHERE post=1 GROUP BY night;
-- Q6 (16 night stores x 56 nights x 2300, including any empty store-night)
SELECT o.night, ROUND((SUM(0.22*(o.gmv-o.discount)+o.delivery_fee-r.cost-7)
  - IF(o.night=1, (SELECT COUNT(*) FROM stores WHERE night_enabled LIKE 'True%')*56*2300, 0))/COUNT(*),2) AS cm_per_order
FROM orders o JOIN rider_cost r ON r.hr=HOUR(o.ts_ist) WHERE o.post=1 GROUP BY o.night;
-- Q7
SELECT o.city, ROUND((SUM(0.22*(o.gmv-o.discount)+o.delivery_fee-r.cost-7) - MAX(s.n)*56*2300)/COUNT(*),2) AS cm_per_night_order
FROM orders o JOIN rider_cost r ON r.hr=HOUR(o.ts_ist)
JOIN (SELECT city, COUNT(*) AS n FROM stores WHERE night_enabled LIKE 'True%' GROUP BY city) s ON s.city=o.city
WHERE o.post=1 AND o.night=1 GROUP BY o.city ORDER BY cm_per_night_order;
-- Q8
SELECT ROUND(100*AVG(k>=2),2) AS night_repeat_pct FROM
 (SELECT customer_id, COUNT(*) AS k FROM orders WHERE post=1 AND night=1 GROUP BY customer_id) t;
-- Q9
SELECT night, ROUND(100*SUM(refund)/SUM(gmv),3) AS refund_rate_pct FROM orders WHERE post=1 GROUP BY night;
-- Q10
SELECT (SELECT COUNT(*) FROM std)-(SELECT COUNT(*) FROM dedup) AS duplicates_removed;
-- Q11
SELECT COUNT(*) AS utc_rows FROM raw WHERE source_system='legacy_pos';
-- Q12
WITH x AS (SELECT u.grp, u.users, COUNT(o.order_id)*1e0/u.users AS per_user
 FROM (SELECT experiment_group AS grp, COUNT(*) AS users FROM exp GROUP BY experiment_group) u
 JOIN exp e ON e.experiment_group=u.grp
 LEFT JOIN orders o ON o.customer_id=e.customer_id AND o.post=1 AND o.night=1
 GROUP BY u.grp, u.users)
SELECT grp, users, ROUND(per_user,4) AS night_orders_per_user,
 ROUND(100*(per_user/(SELECT per_user FROM x WHERE grp='control')-1),2) AS lift_pct FROM x;
