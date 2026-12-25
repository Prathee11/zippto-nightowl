USE zippto;
DROP TABLE IF EXISTS customers, user_stats, ul;
CREATE TABLE customers (customer_id VARCHAR(20) PRIMARY KEY, city VARCHAR(20), signup_date DATE);
LOAD DATA LOCAL INFILE 'C:/zippto/customers.csv' INTO TABLE customers FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES;

-- One row per assigned user, including users who never ordered. Margin here is before store cost.
CREATE TABLE user_stats AS
SELECT e.customer_id, e.experiment_group AS grp,
 DATEDIFF('2026-09-28', c.signup_date) AS tenure_days,
 COUNT(CASE WHEN o.post=0 THEN 1 END) AS pre_orders,
 COALESCE(SUM(CASE WHEN o.post=0 THEN o.gmv END),0) AS pre_gmv,
 COUNT(CASE WHEN o.post=1 AND o.night=1 THEN 1 END) AS night_orders,
 COUNT(CASE WHEN o.post=1 AND o.night=0 THEN 1 END) AS day_orders,
 COUNT(CASE WHEN o.post=1 THEN 1 END) AS orders,
 COALESCE(SUM(CASE WHEN o.post=1 AND o.night=1 THEN 0.22*(o.gmv-o.discount)+o.delivery_fee-r.cost-7 END),0) AS night_cm,
 COALESCE(SUM(CASE WHEN o.post=1 THEN 0.22*(o.gmv-o.discount)+o.delivery_fee-r.cost-7 END),0) AS total_cm
FROM exp e JOIN customers c ON c.customer_id=e.customer_id
LEFT JOIN orders o ON o.customer_id=e.customer_id
LEFT JOIN rider_cost r ON r.hr=HOUR(o.ts_ist)
GROUP BY e.customer_id, e.experiment_group, c.signup_date;
ALTER TABLE user_stats ADD INDEX (grp);

-- 1. Randomisation: group sizes and sample-ratio check (chi-square above 3.84 would be a red flag)
SELECT grp, COUNT(*) AS users FROM user_stats GROUP BY grp;
SELECT ROUND(POW(SUM(grp='free_delivery')-COUNT(*)/2,2)/(COUNT(*)/2)*2,3) AS srm_chi_square FROM user_stats;

-- 2. Were the groups alike before launch? (|t| below 1.96 is balanced)
WITH s AS (SELECT 'tenure_days' m, grp, COUNT(*) n, AVG(tenure_days) mu, VAR_SAMP(tenure_days) v FROM user_stats GROUP BY grp
 UNION ALL SELECT 'pre_orders', grp, COUNT(*), AVG(pre_orders), VAR_SAMP(pre_orders) FROM user_stats GROUP BY grp
 UNION ALL SELECT 'pre_gmv', grp, COUNT(*), AVG(pre_gmv), VAR_SAMP(pre_gmv) FROM user_stats GROUP BY grp)
SELECT f.m AS metric, ROUND(f.mu,3) AS free_delivery, ROUND(c.mu,3) AS control,
 ROUND((f.mu-c.mu)/SQRT(f.v/f.n+c.v/c.n),2) AS t_stat
FROM s f JOIN s c ON c.m=f.m AND c.grp='control' WHERE f.grp='free_delivery';

-- 3. Effects per assigned user with 95% confidence intervals
CREATE TABLE ul AS
SELECT 'night_conversion' m, grp, (night_orders>0) v FROM user_stats
UNION ALL SELECT 'night_orders_per_user', grp, night_orders FROM user_stats
UNION ALL SELECT 'day_orders_per_user', grp, day_orders FROM user_stats
UNION ALL SELECT 'total_orders_per_user', grp, orders FROM user_stats
UNION ALL SELECT 'night_margin_per_user', grp, night_cm FROM user_stats
UNION ALL SELECT 'total_margin_per_user', grp, total_cm FROM user_stats;
WITH s AS (SELECT m, grp, COUNT(*) n, AVG(v) mu, VAR_SAMP(v) var FROM ul GROUP BY m, grp)
SELECT f.m AS metric, ROUND(f.mu,4) AS free_delivery, ROUND(c.mu,4) AS control,
 ROUND(f.mu-c.mu,4) AS diff,
 ROUND(f.mu-c.mu-1.96*SQRT(f.var/f.n+c.var/c.n),4) AS ci_low,
 ROUND(f.mu-c.mu+1.96*SQRT(f.var/f.n+c.var/c.n),4) AS ci_high,
 ROUND(100*(f.mu/c.mu-1),2) AS lift_pct,
 ROUND((f.mu-c.mu)/SQRT(f.var/f.n+c.var/c.n),2) AS t_stat
FROM s f JOIN s c ON c.m=f.m AND c.grp='control' WHERE f.grp='free_delivery' ORDER BY f.m;

-- 4. Night AOV (order level, so the interval is approximate)
WITH s AS (SELECT u.experiment_group AS grp, COUNT(*) n, AVG(o.gmv) mu, VAR_SAMP(o.gmv) v FROM orders o
 JOIN exp u ON u.customer_id=o.customer_id WHERE o.post=1 AND o.night=1 GROUP BY u.experiment_group)
SELECT ROUND(f.mu,2) AS free_aov, ROUND(c.mu,2) AS control_aov, ROUND(f.mu-c.mu,2) AS diff,
 ROUND(f.mu-c.mu-1.96*SQRT(f.v/f.n+c.v/c.n),2) AS ci_low, ROUND(f.mu-c.mu+1.96*SQRT(f.v/f.n+c.v/c.n),2) AS ci_high
FROM s f JOIN s c ON c.grp='control' WHERE f.grp='free_delivery';

-- 5. Novelty check: lift in night orders per user, week by week
WITH g AS (SELECT experiment_group AS grp, COUNT(*) AS users FROM exp GROUP BY experiment_group),
w AS (SELECT DATE_SUB(DATE(o.ts_ist), INTERVAL WEEKDAY(o.ts_ist) DAY) AS week_start, u.experiment_group AS grp, COUNT(*) AS n
 FROM orders o JOIN exp u ON u.customer_id=o.customer_id WHERE o.post=1 AND o.night=1 GROUP BY 1,2)
SELECT f.week_start, ROUND(f.n/gf.users,4) AS free_per_user, ROUND(c.n/gc.users,4) AS control_per_user,
 ROUND(100*((f.n/gf.users)/(c.n/gc.users)-1),1) AS lift_pct
FROM w f JOIN w c ON c.week_start=f.week_start AND c.grp='control'
JOIN g gf ON gf.grp='free_delivery' JOIN g gc ON gc.grp='control'
WHERE f.grp='free_delivery' ORDER BY f.week_start;
