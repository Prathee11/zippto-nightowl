"""Rebuild the analytical report and all dashboard data from the supplied raw CSVs.

Run from any directory: python build.py (raw competition files alongside this file).
Raw data is not required to launch the already-built dashboard.
"""
from pathlib import Path
import os
import json
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
required=["orders.csv","stores.csv","customers.csv","experiment_assignment.csv","cost_sheet.json","cost_rider_by_hour.csv"]
missing=[x for x in required if not (ROOT/x).exists()]
if missing:
    raise SystemExit("Extract the original competition dataset into this folder. Missing: "+", ".join(missing))
from answers import Q,c
from exp import a,b,bal,eff,weekly,srm,city_p

def q(sql): return c.sql(sql).df()
def scalar(sql): return c.sql(sql).fetchall()[0][0]
def md(d):
    """Readable Markdown tables; never round small p-values into apparent zeros."""
    def f(v):
        if pd.isna(v): return "—"
        if isinstance(v,(float,np.floating)):
            if v==0: return "0"
            if abs(v)<.001: return f"{v:.3g}"
            return f"{v:,.4f}".rstrip("0").rstrip(".")
        return str(v).replace("|","\\|").replace("\n"," ")
    return "\n".join(["| "+" | ".join(str(c) for c in d.columns)+" |","|"+"---|"*len(d.columns)]+["| "+" | ".join(f(v) for v in r)+" |" for r in d.astype(object).values])

# Fail the rebuild on inconsistencies, rather than silently filling invalid data.
assert scalar("SELECT COUNT(*)-COUNT(DISTINCT order_id) FROM orders")==0
assert scalar("SELECT COUNT(*) FROM std WHERE city IS NULL OR ts_ist IS NULL")==0
assert scalar("SELECT COUNT(*) FROM refunds r LEFT JOIN orders o USING(order_id) WHERE o.order_id IS NULL")==0
assert scalar("SELECT COUNT(*) FROM orders WHERE refund<0 OR refund>gmv")==0
assert scalar("SELECT COUNT(*) FROM orders WHERE delivered_minutes IS NULL OR promised_minutes IS NULL")==0
assert scalar("SELECT COUNT(*) FROM fact")==scalar("SELECT COUNT(*) FROM orders")
assert scalar("SELECT COUNT(*) FROM fact WHERE grp IS NULL OR var_cm IS NULL")==0
assert scalar("SELECT COUNT(*) FROM fact f LEFT JOIN store_nights s ON s.store_id=f.store_id AND s.night_date=CAST(f.ts_ist AS DATE) WHERE f.night AND f.post AND s.store_id IS NULL")==0
assert scalar("""SELECT COUNT(*) FROM (
    SELECT order_id,status FROM std GROUP BY 1,2
    HAVING COUNT(DISTINCT (customer_id,store_id,city,ts_ist,gmv,discount,delivery_fee,promised_minutes,delivered_minutes,is_test))>1
)""")==0, "Conflicting duplicate records require manual adjudication"

quality_items = [
("raw_rows","SELECT count(*) FROM raw"),
("duplicate_rows_removed","SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup)"),
("test_orders_removed","SELECT count(*) FROM dedup WHERE is_test"),
("refund_rows","SELECT count(*) FROM clean WHERE status='REFUNDED'"),
("cancelled_rows","SELECT count(*) FROM clean WHERE status='CANCELLED'"),
("delivered_orders","SELECT count(*) FROM orders"),
("raw_rows_in_utc","SELECT count(*) FROM raw WHERE source_system='legacy_pos'"),
("city_rows_standardized","SELECT count(*) FROM raw WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')"),
("night_day_classification_changed","""SELECT COUNT(*) FROM raw WHERE source_system='legacy_pos' AND
   (HOUR(CAST(REPLACE(REPLACE(created_at,'T',' '),'Z','') AS TIMESTAMP))<4) <>
   (HOUR(CAST(REPLACE(REPLACE(created_at,'T',' '),'Z','') AS TIMESTAMP)+INTERVAL '330 minutes')<4)"""),
("launch_boundary_changed","""SELECT COUNT(*) FROM raw WHERE source_system='legacy_pos' AND
   (CAST(REPLACE(REPLACE(created_at,'T',' '),'Z','') AS TIMESTAMP)>=TIMESTAMP '2026-09-28') <>
   (CAST(REPLACE(REPLACE(created_at,'T',' '),'Z','') AS TIMESTAMP)+INTERVAL '330 minutes'>=TIMESTAMP '2026-09-28')"""),
]
quality=pd.DataFrame([(k,int(scalar(sql))) for k,sql in quality_items],columns=["metric","value"])
quality_map=quality.set_index("metric").value
quality_report=pd.DataFrame([
("City spelling",quality_map.city_rows_standardized,"Normalize 13 names to 4 canonical cities."),
("UTC timestamps",quality_map.raw_rows_in_utc,"Convert legacy_pos UTC to IST (+05:30) before date/hour filters."),
("Duplicate order/status keys",quality_map.duplicate_rows_removed,"Normalized duplicate values agree; keep one."),
("Tests after dedup",quality_map.test_orders_removed,"Exclude is_test=True."),
("Negative refund rows",quality_map.refund_rows,"Link -R suffix to original delivered order; positive refund amount."),
("Cancelled orders",quality_map.cancelled_rows,"Exclude from delivered-order fact table."),
],columns=["issue","rows_affected","fix"])
counts=q("SELECT 'raw' AS stage,count(*) AS n FROM raw UNION ALL SELECT 'deduplicated',count(*) FROM dedup UNION ALL SELECT 'test removed',count(*) FROM clean UNION ALL SELECT 'delivered orders',count(*) FROM orders")
users=q("SELECT experiment_group AS grp, count(*) AS users FROM exp GROUP BY 1 ORDER BY 1")
store=q("SELECT store_id,city,night_date AS order_date,fixed_cost,orders,variable_margin,contribution FROM store_night_summary ORDER BY 1,3")
zero_nights=int((store.orders==0).sum())
cost=json.loads((ROOT/"cost_sheet.json").read_text())
assert int(store.orders.sum())==scalar("SELECT count(*) FROM fact WHERE post AND night")
# Paid-fee scenario: scale randomized control arm's observed demand to all assigned users.
scen=q("""WITH u AS (SELECT count(*) n, count(*) FILTER(WHERE experiment_group='control') nc FROM exp),
 x AS (SELECT city,count(*)*max(n)*1.0/max(nc) est_orders,avg(var_cm) v FROM fact,u
 WHERE night AND post AND grp='control' GROUP BY city),
 s AS (SELECT city,sum(fixed_cost) cost FROM store_nights GROUP BY 1)
 SELECT city,round(est_orders)::INT est_orders,round(est_orders*v-cost)::INT est_8wk_margin_inr
 FROM x JOIN s USING(city) ORDER BY 3 DESC""")
actual=q("""SELECT city,sum(orders) orders, sum(contribution) actual_8wk_contribution
FROM store_night_summary GROUP BY city ORDER BY 3 DESC""")
scen=scen.merge(actual,on="city",validate="one_to_one")
scen["recommendation"]=scen["city"].map({"Bengaluru":"Retain paid pilot","Mumbai":"Temporary paid pilot; review break-even","Hyderabad":"Assess closure or consolidation","Gurugram":"Assess closure or consolidation"})
night_total=float(store.contribution.sum())
plan=scen.loc[scen.city.isin(["Bengaluru","Mumbai"]),"est_8wk_margin_inr"].sum()
memo=f"""# CFO memo — Zippto Night Owl

**Decision**

End blanket free night delivery. Retain paid nights in Bengaluru, run a time-limited paid pilot in Mumbai, and assess suspension or consolidation in Gurugram and Hyderabad. Review in four weeks.

**Three pieces of evidence (28 Sep–22 Nov 2026)**

1. Nights lose ₹{abs(night_total/store.orders.sum()):.2f} per order after store cost (₹{abs(night_total)/1e5:.2f} lakh total). Bengaluru and Mumbai are closer to break-even than Gurugram and Hyderabad.
2. Free delivery increased night orders per assigned user by {eff.loc[eff.metric=='night_orders','lift_pct'].iloc[0]:.2f}%, but reduced variable night margin per assigned user by {abs(eff.loc[eff.metric=='night_cm','lift_pct'].iloc[0]):.2f}%. Weekly lift fell from {weekly.lift_pct.iloc[0]:.1f}% to {weekly.lift_pct.iloc[-1]:.2f}%.
3. The daytime orders/user difference is not statistically distinguishable from zero (p={eff.loc[eff.metric=='day_orders','p'].iloc[0]:.2f}). The experiment does not identify the causal effect of night operations themselves.

**Eight-week paid scenario**

{md(scen[['city','est_orders','est_8wk_margin_inr']].rename(columns={'city':'City','est_orders':'Est. orders','est_8wk_margin_inr':'Est. contribution (₹)'}))}

Keeping paid service in Bengaluru and Mumbai and suspending the other two cities would yield ₹{plan:,.0f} contribution over eight weeks, an improvement of ₹{plan-night_total:,.0f} vs observed. This estimate assumes the control group represents paid demand in each city.

**Risks**

The estimate assumes avoidable fixed costs, unchanged paid-group demand, and no spillover/cannibalization across cities or daytime. Review Mumbai after four weeks and consolidate if paid nights still lose money. Track retention and delivery times. The randomization tests the fee alone. Eight weeks may miss seasonal demand.
"""
# Descriptive habit segmentation + forecast/backtest.
nu=q("""WITH n AS (SELECT DISTINCT customer_id FROM fact WHERE night AND post)
SELECT CASE WHEN n.customer_id IS NULL THEN 'other' ELSE 'night user' END segment,
count(DISTINCT e.customer_id) users,
round(count(f.order_id) FILTER(WHERE NOT post AND NOT night)*1.0/count(DISTINCT e.customer_id),4) pre_day_orders,
round(count(f.order_id) FILTER(WHERE post AND NOT night)*1.0/count(DISTINCT e.customer_id),4) post_day_orders
FROM exp e LEFT JOIN n USING(customer_id) LEFT JOIN fact f ON f.customer_id=e.customer_id GROUP BY 1 ORDER BY 1""")
daily=q("SELECT ts_ist::DATE AS date,count(*) AS orders FROM fact WHERE night AND post GROUP BY 1 ORDER BY 1")
series=daily.set_index(pd.to_datetime(daily.date)).orders.reindex(pd.date_range("2026-09-28","2026-11-22"),fill_value=0)
train,test=series.iloc[:-14],series.iloc[-14:]
means=train.iloc[-28:].groupby(train.iloc[-28:].index.dayofweek).mean()
back_pred=np.asarray(test.index.dayofweek.map(means),dtype=float)
naive=np.tile(train.iloc[-7:].to_numpy(),2)
validation=[]
for name,pred in [("28-day weekday averages",back_pred),("Seasonal naive (last training week repeated)",naive)]:
    err=np.abs(test.to_numpy()-pred)
    validation.append([name,err.mean(),(err[test.to_numpy()>0]/test.to_numpy()[test.to_numpy()>0]).mean()*100])
validation=pd.DataFrame(validation,columns=["model","mae_orders_per_day","mape_pct"])
means=series.iloc[-28:].groupby(series.iloc[-28:].index.dayofweek).mean()
future=pd.date_range("2026-11-23",periods=28)
forecast=pd.DataFrame({"date":future,"forecast_orders":np.asarray(future.dayofweek.map(means),dtype=float)})
forecast["week_start"]=forecast.date.dt.to_period("W-SUN").dt.start_time
fc=forecast.groupby("week_start",as_index=False).forecast_orders.sum()
fc.forecast_orders=fc.forecast_orders.round().astype(int)

dashboard=q("""SELECT order_id,customer_id,store_id,city,band,grp,ts_ist::DATE AS order_date,
  HOUR(ts_ist)::INT AS hour,night::INT AS night,post::INT AS post,gmv,discount,delivery_fee,
  net_rev,var_cm,var_cm-store_cost AS cm,on_time,refund FROM fact ORDER BY order_id""")
assert dashboard.notna().all().all()
assert len(dashboard)==int(quality_map.delivered_orders)
# Q6 and Q7 charge all scheduled nights, including empty nights.
econ=q("""SELECT band,city,count(*) orders,round(avg(net_rev),2) net_rev,round(avg(rider),2) rider,
round(avg(pack),2) packaging,round(avg(store_cost),2) allocated_store,round(avg(var_cm-store_cost),2) allocated_cm
FROM fact WHERE post GROUP BY 1,2 ORDER BY 1,2""")
actual_city=store.groupby("city",as_index=False).agg(orders=("orders","sum"),fixed_cost=("fixed_cost","sum"),contribution=("contribution","sum"))
actual_city["cm_per_order"]=actual_city.contribution/actual_city.orders.replace(0,np.nan)
econ.loc[econ.band.str.startswith("1"),"allocated_cm"]=econ.loc[econ.band.str.startswith("1"),"city"].map(actual_city.set_index("city").cm_per_order).round(2)
econ.loc[econ.band.str.startswith("1"),"allocated_store"]=(econ.loc[econ.band.str.startswith("1"),"city"].map(actual_city.set_index("city").fixed_cost)/econ.loc[econ.band.str.startswith("1"),"orders"]).round(2)
econ=econ.rename(columns={"allocated_cm":"cm_per_order","allocated_store":"store_cost_per_order"})
R=["# Zippto Night Owl: analytical report",memo.replace("# CFO","## CFO",1),
"## M1 Data quality",md(quality_report),md(counts),
f"UTC conversion changes raw night/day classification for {quality_map.night_day_classification_changed:,} rows and crosses the launch boundary for {quality_map.launch_boundary_changed:,} rows. Refund linkage, timestamp validity, duplicate agreement and assignment joins are checked in build.py.",
"## M2 Unit economics (since launch)",
f"Net revenue = {cost['gross_margin_on_goods']:.0%} × (GMV − discount) + delivery fee. Costs follow cost_sheet.json and cost_rider_by_hour.csv. All {len(store)} scheduled store-nights are charged, including {zero_nights} empty nights. Refunds are linked for net GMV/refund rate; the supplied revenue formula omits refunds. This follows the competition cost sheet.",
md(econ),"## M3 The 12 questions (answer and reproducible DuckDB query)",
"Run [clean.sql](clean.sql) first. In the tables, True indicates night and False indicates day. The complete [answer table](answer_table.csv) contains the query for each result."]
answer_rows=[]
for k,(label,sql) in Q.items():
    result=q(sql)
    R.extend([f"### Q{k}. {label}",md(result),"\x60\x60\x60sql\n"+sql+"\n\x60\x60\x60"])
    answer_rows.append({"question":k,"label":label,"answer":json.dumps(result.to_dict("records"), ensure_ascii=False),"sql":sql})
R.extend(["## M4 Experiment",f"Sample ratio: {len(a):,} free vs {len(b):,} control (chi-square p={srm:.3f}); city mix p={city_p:.3f}. Tenure is slightly imbalanced; pre-period orders and GMV show no statistically detected imbalance.",md(bal),
"Per assigned user unless named otherwise. Margins exclude fixed store cost, which is shared by both groups. Mean effects use Welch t-test and 95% intervals; ratios use delta method at user level. p-values are unadjusted for multiple testing.",
md(eff.assign(p=eff.p.map(lambda x: "<0.001" if x < .001 else f"{x:.3f}"))),
"Free delivery raised frequency by 0.0966 night orders per assigned user. The 95% interval runs from 0.067 to 0.126. Night conversion rose by 0.35 percentage points and night AOV by ₹0.99, with both intervals spanning zero. Variable night contribution fell by ₹12.48 per assigned user. The observed repeat rate describes self-selected night buyers and cannot establish that opening at night created a habit.",
"### Weekly novelty effect",md(weekly),
"Week-by-week intervals are descriptive (no multiple-comparison adjustment). A final-week effect near zero does not prove an exactly zero long-run effect.",
"## M5 Dashboard","[Open the dashboard](https://zippto-nightowl-atinvtmjas2frrsthdzfpa.streamlit.app/). Order filters apply to Overview, Unit economics, Cities & stores and Data explorer. Experiment compares both randomized groups over eight weeks. Ask the data uses the full study and provides all 12 answers with SQL. [Download the answer table](answer_table.csv).",
"## Bonus: daytime behaviour",md(nu),"Night-user segments self-select; this comparison is descriptive, not causal.",
"## Bonus: four-week demand forecast",md(fc),md(validation),
"Fixed two-week holdout: train 28 Sep–8 Nov, test 9–22 Nov. Forecast uses final 28 observed days by weekday, no trend, holidays or policy change. Forecast date range starts after the dataset, not today's date. MAE and MAPE evaluate daily orders. A flat weekly forecast is deliberate.",
"## M7 AI judgment",
"""Claude assisted with the initial profiling, SQL, dashboard and memo. ChatGPT helped debug the Streamlit interface, validate the experiment and prepare regression tests.

The original AI-assisted refund check used an ambiguous refund column. Qualifying the column with the correct table alias resolved the query error. The rebuild checks that each refund matches a delivered order and never exceeds its GMV.

Another check exposed a misleading comparison. Selecting only control made the old experiment show an undefined lift while its caption still claimed a benefit. The corrected page compares both groups, including people with no orders. The checks use the raw CSVs to reproduce the twelve answers and reconcile scheduled store costs with the margin calculation."""])

# Save only after all computations and checks succeed.
dashboard.to_csv(ROOT/"dashboard_data.csv.gz",index=False)
for file,frame in {"exp_users.csv":users,"quality.csv":quality,"store_nights.csv":store,"experiment_effects.csv":eff,"experiment_balance.csv":bal,"experiment_weekly.csv":weekly,"city_scenario.csv":scen,"daytime_behavior.csv":nu,"forecast_daily.csv":forecast,"forecast_weekly.csv":fc,"forecast_validation.csv":validation,"historical_daily.csv":daily,"answer_table.csv":pd.DataFrame(answer_rows)}.items():
    frame.to_csv(ROOT/file,index=False)
(ROOT/"experiment_metadata.json").write_text(json.dumps({"srm_p":float(srm),"city_p":float(city_p),"launch":"2026-09-28","end":"2026-11-22"},indent=2))
(ROOT/"REPORT.md").write_text("\n\n".join(R)+"\n",encoding="utf-8")
(ROOT/"CFO_MEMO.md").write_text(memo,encoding="utf-8")
print(f"Build complete: {len(dashboard):,} orders, {len(store)} scheduled store-nights, {len(weekly)} experiment weeks.")
print(validation.to_string(index=False))

# Display the exact report estimates beside the independent order counts in Streamlit.
packet = {
    "assigned": {str(row.grp): int(row.users) for row in users.itertuples()},
    "effects": eff.set_index("metric").to_dict("index"),
    "balance": bal.set_index("metric").to_dict("index"),
    "srm_p": float(srm), "city_p": float(city_p),
    "weekly": json.loads(weekly.to_json(orient="records", date_format="iso", double_precision=14)),
}
(ROOT/"experiment_results.json").write_text(json.dumps(packet, indent=2, allow_nan=False), encoding="utf-8")
