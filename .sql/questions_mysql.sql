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