from exp import *
from answers import Q
def md(d): 
    d=d.copy()
    f=lambda v: f"{v:.3g}" if isinstance(v,float) and abs(v)<0.01 else (f"{v:,.4f}".rstrip('0').rstrip('.') if isinstance(v,float) else str(v))
    return '\n'.join(['| '+' | '.join(d.columns)+' |','|'+'---|'*len(d.columns)]+['| '+' | '.join(f(v) for v in r)+' |' for r in d.astype(object).values])
q=lambda s:c.sql(s).df()
# paid-fee scenario: control-group demand scaled to all users
scen=q("""WITH u AS (SELECT count(*) n, count(*) FILTER(WHERE experiment_group='control') nc FROM exp),
 x AS (SELECT city, count(*)*max(n)*1.0/max(nc) orders, avg(var_cm) v FROM fact, u WHERE night AND post AND grp='control' GROUP BY city),
 s AS (SELECT city, count(*)*2300.0 cost FROM store_nights GROUP BY 1)
 SELECT city, round(orders)::INT est_orders, round(orders*v-cost)::INT est_8wk_margin_inr FROM x JOIN s USING(city) ORDER BY 3 DESC""")
memo=open('CFO_MEMO.template.md').read().replace('{SCEN}',md(scen))
quality=q("""SELECT * FROM (VALUES
 ('City spellings (13 to 4)', (SELECT count(*) FROM raw WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')), 'Mapped to 4 names'),
 ('UTC timestamps (legacy_pos)', (SELECT count(*) FROM raw WHERE source_system='legacy_pos'), '+05:30, before any date or hour filter'),
 ('Duplicates (order_id + status)', (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup), 'Kept one row'),
 ('Test orders (after dedup)', (SELECT count(*) FROM dedup WHERE is_test), 'Removed'),
 ('Refunds as negative rows', (SELECT count(*) FROM clean WHERE status='REFUNDED'), 'Joined to the original order'),
 ('Cancelled orders', (SELECT count(*) FROM clean WHERE status='CANCELLED'), 'Excluded')) t(issue,rows_affected,fix)""")
counts=q("SELECT 'raw' AS stage,count(*) AS n FROM raw UNION ALL SELECT 'deduplicated',count(*) FROM dedup UNION ALL SELECT 'test removed',count(*) FROM clean UNION ALL SELECT 'delivered orders',count(*) FROM orders")
R=['# Zippto Night Owl: report',memo.replace('# CFO','## CFO'),'## M1 Data quality',md(quality),md(counts),
'## M2 Unit economics (since launch)','Net revenue = 22% × (GMV − discount) + delivery fee. No store-night was empty (896 of 896 had orders). Refunds are not deducted from margin (follows the README formula); charging lost goods margin would cost night about ₹3 more per order.',
md(q("SELECT band,city,count(*) orders,round(avg(net_rev),2) net_rev,round(avg(rider),2) rider,7 AS packaging,round(avg(store_cost),2) store,round(avg(var_cm-store_cost),2) cm FROM fact WHERE post GROUP BY 1,2 ORDER BY 1,2")),
'## M3 The 12 questions']
for k,(n,s) in Q.items(): R+= [f'### Q{k}. {n}',md(q(s)),'```sql\n'+s+'\n```']
R+=['## M4 Experiment',f'Sample ratio: {len(a):,} free vs {len(b):,} control (p={srm:.2f}). City mix p={city_p:.2f}. Pre-period orders and GMV are balanced. Tenure differs by 3 days (p=0.009), which is statistically detectable but very small.',md(bal),
'Per assigned user unless named otherwise. Margins exclude the fixed store cost. Welch 95% CIs; delta method for ratios. p-values are not adjusted for multiple tests.',md(eff),'### Novelty check: weekly lift in night orders per user',md(weekly)]
nu=q("""WITH n AS (SELECT DISTINCT customer_id FROM fact WHERE night AND post)
 SELECT CASE WHEN n.customer_id IS NULL THEN 'other' ELSE 'night user' END segment, count(DISTINCT e.customer_id) users,
 round(count(f.order_id) FILTER(WHERE NOT post)*1.0/count(DISTINCT e.customer_id),2) pre_day_orders,
 round(count(f.order_id) FILTER(WHERE post AND NOT night)*1.0/count(DISTINCT e.customer_id),2) post_day_orders
 FROM exp e LEFT JOIN n USING(customer_id) LEFT JOIN fact f ON f.customer_id=e.customer_id GROUP BY 1""")
d=q("SELECT ts_ist::DATE d,count(*) n FROM fact WHERE night AND post GROUP BY 1 ORDER BY 1"); d['d']=pd.to_datetime(d.d)
base=d.tail(28).groupby(d.d.dt.dayofweek).n.mean()
fc=pd.DataFrame([[f'week {i+1} from {(pd.Timestamp("2026-11-23")+pd.Timedelta(weeks=i)).date()}',round(base.sum())] for i in range(4)],columns=['week','night_orders'])
R+=['## Bonus: do night users order more by day?',md(nu),'Compare the pre-launch column too: the segments self-select, so this is not causal.','## Bonus: 4-week night forecast',md(fc),'Flat forecast from the last 4 weeks by weekday. No trend, holiday or season effects.',
'## M7 AI judgment',"""- **Where AI helped:** Claude profiled the data and wrote the cleaning SQL, analysis, dashboard and memo draft.
- **Checks run:** refunds all match a delivered order and none exceeds its GMV; duplicate pairs agree on IST time, city and GMV; all night orders come from night-enabled stores.
- **Where it was wrong:** its first refund validation query referred to an ambiguous `refund` column and failed; it was fixed with table aliases."""]
O=''
open(O+'REPORT.md','w').write('\n\n'.join(R)); open(O+'CFO_MEMO.md','w').write(memo)
q("SELECT order_id,customer_id,store_id,city,band,week,grp,night,post,gmv,var_cm-store_cost AS cm,on_time FROM fact").to_csv(O+'dashboard_data.csv.gz',index=False)
print(md(scen)); print(md(nu)); print(md(fc))
