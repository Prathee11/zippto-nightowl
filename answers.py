import duckdb, pandas as pd
c=duckdb.connect(); c.execute(open('clean.sql').read())
# empty store-night cost is charged to the night total (and to its city)
NIGHT="""WITH v AS (SELECT {g} g, count(*) n, sum(var_cm) v FROM fact WHERE night AND post GROUP BY 1),
 s AS (SELECT {g2} g, sum(fixed_cost) sc FROM store_nights GROUP BY 1)
 SELECT g, n, round(v/n,2) before_store, round(sc/n,2) store, round((v-sc)/n,2) cm_per_order, round(v-sc) total_cm FROM v JOIN s USING(g) ORDER BY cm_per_order"""
Q={
1:("Delivered orders","SELECT count(*) orders FROM orders"),
2:("Net GMV by city since launch","SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders WHERE post GROUP BY 1 ORDER BY 2 DESC"),
3:("Night share %","SELECT round(100*avg(night::INT),2) pct FROM orders WHERE post"),
4:("AOV","SELECT night, round(avg(gmv),2) aov FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC"),
5:("On-time %","SELECT night, round(100*avg(on_time),2) pct FROM fact WHERE post GROUP BY 1 ORDER BY 1 DESC"),
6:("CM per order","SELECT * FROM ("+NIGHT.format(g="'night'",g2="'night'")+") UNION ALL SELECT 'day',count(*),round(avg(var_cm),2),0,round(avg(var_cm),2),round(sum(var_cm)) FROM fact WHERE post AND NOT night"),
7:("Worst city per night order",NIGHT.format(g="city",g2="city")),
8:("Night repeat %","SELECT round(100*avg((k>=2)::INT),2) pct, count(*) night_customers FROM (SELECT customer_id,count(*) k FROM orders WHERE night AND post GROUP BY 1)"),
9:("Refund rate %","SELECT night, round(100*sum(refund)/sum(gmv),3) pct FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC"),
10:("Duplicate rows removed","SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup) removed"),
11:("Raw UTC rows","SELECT count(*) utc_rows FROM raw WHERE source_system='legacy_pos'"),
12:("Night orders per assigned user","""WITH x AS (SELECT grp, count(*) o FROM fact WHERE night AND post GROUP BY 1),
 u AS (SELECT experiment_group grp, count(*) users FROM exp GROUP BY 1)
 SELECT grp, users, coalesce(o,0) o, round(coalesce(o,0)*1.0/users,4) per_user,
 round(100*((coalesce(o,0)*1.0/users)/nullif(max(CASE WHEN grp='control' THEN coalesce(o,0)*1.0/users END) OVER(),0)-1),2) lift_pct FROM u LEFT JOIN x USING(grp) ORDER BY grp""")}

if __name__ == "__main__":
    for i,(label,sql) in Q.items():
        print(f"Q{i}. {label}")
        print(c.sql(sql).df().to_string(index=False))
