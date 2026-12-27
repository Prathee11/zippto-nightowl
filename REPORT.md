# Zippto Night Owl: analytical report

## CFO memo — Zippto Night Owl

**Decision**

End blanket free night delivery. Retain paid nights in Bengaluru, run a time-limited paid pilot in Mumbai, and assess suspension or consolidation in Gurugram and Hyderabad. Review in four weeks.

**Three pieces of evidence (28 Sep–22 Nov 2026)**

1. Nights lose ₹21.52 per order after store cost (₹6.32 lakh total). Bengaluru and Mumbai are closer to break-even than Gurugram and Hyderabad.
2. Free delivery increased night orders per assigned user by 14.85%, but reduced variable night margin per assigned user by 30.96%. Weekly lift fell from 36.6% to -0.03%.
3. The daytime orders/user difference is not statistically distinguishable from zero (p=0.28). The experiment does not identify the causal effect of night operations themselves.

**Eight-week paid scenario**

| City | Est. orders | Est. contribution (₹) |
|---|---|---|
| Bengaluru | 9506 | 72585 |
| Mumbai | 8172 | -9080 |
| Hyderabad | 4835 | -209280 |
| Gurugram | 4792 | -222490 |

Keeping paid service in Bengaluru and Mumbai and suspending the other two cities would yield ₹63,505 contribution over eight weeks, an improvement of ₹695,018 vs observed. This estimate assumes the control group represents paid demand in each city.

**Risks**

The estimate assumes avoidable fixed costs, unchanged paid-group demand, and no spillover/cannibalization across cities or daytime. Review Mumbai after four weeks and consolidate if paid nights still lose money. Track retention and delivery times. The randomization tests the fee alone. Eight weeks may miss seasonal demand.


## M1 Data quality

| issue | rows_affected | fix |
|---|---|---|
| City spelling | 102359 | Normalize 13 names to 4 canonical cities. |
| UTC timestamps | 102224 | Convert legacy_pos UTC to IST (+05:30) before date/hour filters. |
| Duplicate order/status keys | 3702 | Normalized duplicate values agree; keep one. |
| Tests after dedup | 900 | Exclude is_test=True. |
| Negative refund rows | 10005 | Link -R suffix to original delivered order; positive refund amount. |
| Cancelled orders | 8661 | Exclude from delivered-order fact table. |

| stage | n |
|---|---|
| raw | 340249 |
| deduplicated | 336547 |
| test removed | 335647 |
| delivered orders | 316981 |

UTC conversion changes raw night/day classification for 17,710 rows and crosses the launch boundary for 201 rows. Refund linkage, timestamp validity, duplicate agreement and assignment joins are checked in build.py.

## M2 Unit economics (since launch)

Net revenue = 22% × (GMV − discount) + delivery fee. Costs follow cost_sheet.json and cost_rider_by_hour.csv. All 896 scheduled store-nights are charged, including 0 empty nights. Refunds are linked for net GMV/refund rate; the supplied revenue formula omits refunds. This follows the competition cost sheet.

| band | city | orders | net_rev | rider | packaging | store_cost_per_order | cm_per_order |
|---|---|---|---|---|---|---|---|
| 1 Night 00-04 | Bengaluru | 10070 | 114.39 | 58 | 7 | 51.16 | -1.77 |
| 1 Night 00-04 | Gurugram | 5239 | 112.68 | 58 | 7 | 98.34 | -50.65 |
| 1 Night 00-04 | Hyderabad | 5061 | 114.65 | 58 | 7 | 101.8 | -52.14 |
| 1 Night 00-04 | Mumbai | 8973 | 113.01 | 58 | 7 | 57.42 | -9.41 |
| 2 Morning 04-12 | Bengaluru | 10267 | 138.7 | 34 | 7 | 0 | 97.7 |
| 2 Morning 04-12 | Gurugram | 5413 | 139.12 | 34 | 7 | 0 | 98.12 |
| 2 Morning 04-12 | Hyderabad | 5523 | 137.94 | 34 | 7 | 0 | 96.94 |
| 2 Morning 04-12 | Mumbai | 9342 | 138.62 | 34 | 7 | 0 | 97.62 |
| 3 Afternoon 12-17 | Bengaluru | 13182 | 140.5 | 34 | 7 | 0 | 99.5 |
| 3 Afternoon 12-17 | Gurugram | 7121 | 140.33 | 34 | 7 | 0 | 99.33 |
| 3 Afternoon 12-17 | Hyderabad | 7035 | 139.11 | 34 | 7 | 0 | 98.11 |
| 3 Afternoon 12-17 | Mumbai | 12097 | 139.39 | 34 | 7 | 0 | 98.39 |
| 4 Evening 17-22 | Bengaluru | 20273 | 137.97 | 34 | 7 | 0 | 96.97 |
| 4 Evening 17-22 | Gurugram | 10625 | 139.04 | 34 | 7 | 0 | 98.04 |
| 4 Evening 17-22 | Hyderabad | 10467 | 138.99 | 34 | 7 | 0 | 97.99 |
| 4 Evening 17-22 | Mumbai | 18382 | 138.74 | 34 | 7 | 0 | 97.74 |
| 5 Late 22-24 | Bengaluru | 4957 | 137.85 | 42 | 7 | 0 | 88.85 |
| 5 Late 22-24 | Gurugram | 2611 | 139.26 | 42 | 7 | 0 | 90.26 |
| 5 Late 22-24 | Hyderabad | 2556 | 140.37 | 42 | 7 | 0 | 91.37 |
| 5 Late 22-24 | Mumbai | 4532 | 139.41 | 42 | 7 | 0 | 90.41 |

## M3 The 12 questions (answer and reproducible DuckDB query)

Run [clean.sql](clean.sql) first. In the tables, True indicates night and False indicates day. The complete [answer table](answer_table.csv) contains the query for each result.

### Q1. Delivered orders

| orders |
|---|
| 316981 |

```sql
SELECT count(*) orders FROM orders
```

### Q2. Net GMV by city since launch

| city | net_gmv |
|---|---|
| Bengaluru | 32,123,771.74 |
| Mumbai | 29,164,027.49 |
| Gurugram | 17,017,372.66 |
| Hyderabad | 16,815,852.52 |

```sql
SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders WHERE post GROUP BY 1 ORDER BY 2 DESC
```

### Q3. Night share %

| pct |
|---|
| 16.89 |

```sql
SELECT round(100*avg(night::INT),2) pct FROM orders WHERE post
```

### Q4. AOV

| night | aov |
|---|---|
| True | 475.08 |
| False | 575.3 |

```sql
SELECT night, round(avg(gmv),2) aov FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC
```

### Q5. On-time %

| night | pct |
|---|---|
| True | 80.31 |
| False | 66.58 |

```sql
SELECT night, round(100*avg(on_time),2) pct FROM fact WHERE post GROUP BY 1 ORDER BY 1 DESC
```

### Q6. CM per order

| g | n | before_store | store | cm_per_order | total_cm |
|---|---|---|---|---|---|
| night | 29343 | 48.71 | 70.23 | -21.52 | -631,513 |
| day | 144383 | 97.17 | 0 | 97.17 | 14,030,314 |

```sql
SELECT * FROM (WITH v AS (SELECT 'night' g, count(*) n, sum(var_cm) v FROM fact WHERE night AND post GROUP BY 1),
 s AS (SELECT 'night' g, sum(fixed_cost) sc FROM store_nights GROUP BY 1)
 SELECT g, n, round(v/n,2) before_store, round(sc/n,2) store, round((v-sc)/n,2) cm_per_order, round(v-sc) total_cm FROM v JOIN s USING(g) ORDER BY cm_per_order) UNION ALL SELECT 'day',count(*),round(avg(var_cm),2),0,round(avg(var_cm),2),round(sum(var_cm)) FROM fact WHERE post AND NOT night
```

### Q7. Worst city per night order

| g | n | before_store | store | cm_per_order | total_cm |
|---|---|---|---|---|---|
| Hyderabad | 5061 | 49.65 | 101.8 | -52.14 | -263,896 |
| Gurugram | 5239 | 47.68 | 98.34 | -50.65 | -265,380 |
| Mumbai | 8973 | 48.01 | 57.42 | -9.41 | -84,422 |
| Bengaluru | 10070 | 49.39 | 51.16 | -1.77 | -17,816 |

```sql
WITH v AS (SELECT city g, count(*) n, sum(var_cm) v FROM fact WHERE night AND post GROUP BY 1),
 s AS (SELECT city g, sum(fixed_cost) sc FROM store_nights GROUP BY 1)
 SELECT g, n, round(v/n,2) before_store, round(sc/n,2) store, round((v-sc)/n,2) cm_per_order, round(v-sc) total_cm FROM v JOIN s USING(g) ORDER BY cm_per_order
```

### Q8. Night repeat %

| pct | night_customers |
|---|---|
| 85.72 | 8968 |

```sql
SELECT round(100*avg((k>=2)::INT),2) pct, count(*) night_customers FROM (SELECT customer_id,count(*) k FROM orders WHERE night AND post GROUP BY 1)
```

### Q9. Refund rate %

| night | pct |
|---|---|
| True | 2.719 |
| False | 1.81 |

```sql
SELECT night, round(100*sum(refund)/sum(gmv),3) pct FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC
```

### Q10. Duplicate rows removed

| removed |
|---|
| 3702 |

```sql
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup) removed
```

### Q11. Raw UTC rows

| utc_rows |
|---|
| 102224 |

```sql
SELECT count(*) utc_rows FROM raw WHERE source_system='legacy_pos'
```

### Q12. Night orders per assigned user

| grp | users | o | per_user | lift_pct |
|---|---|---|---|---|
| control | 20902 | 13589 | 0.6501 | 0 |
| free_delivery | 21098 | 15754 | 0.7467 | 14.85 |

```sql
WITH x AS (SELECT grp, count(*) o FROM fact WHERE night AND post GROUP BY 1),
 u AS (SELECT experiment_group grp, count(*) users FROM exp GROUP BY 1)
 SELECT grp, users, coalesce(o,0) o, round(coalesce(o,0)*1.0/users,4) per_user,
 round(100*((coalesce(o,0)*1.0/users)/nullif(max(CASE WHEN grp='control' THEN coalesce(o,0)*1.0/users END) OVER(),0)-1),2) lift_pct FROM u LEFT JOIN x USING(grp) ORDER BY grp
```

## M4 Experiment

Sample ratio: 21,098 free vs 20,902 control (chi-square p=0.339); city mix p=0.492. Tenure is slightly imbalanced; pre-period orders and GMV show no statistically detected imbalance.

| metric | free | control | diff | ci_low | ci_high | lift_pct | p |
|---|---|---|---|---|---|---|---|
| tenure | 253.6172 | 256.5688 | -2.9516 | -5.1614 | -0.7419 | -1.1504 | 0.0088 |
| pre_orders | 3.4076 | 3.4141 | -0.0065 | -0.0648 | 0.0517 | -0.1918 | 0.8257 |
| pre_gmv | 1,961.7794 | 1,972.9106 | -11.1312 | -46.1883 | 23.9259 | -0.5642 | 0.5337 |

Per assigned user unless named otherwise. Margins exclude fixed store cost, which is shared by both groups. Mean effects use Welch t-test and 95% intervals; ratios use delta method at user level. p-values are unadjusted for multiple testing.

| metric | free | control | diff | ci_low | ci_high | lift_pct | p |
|---|---|---|---|---|---|---|---|
| night_conv | 0.2153 | 0.2118 | 0.0035 | -0.0043 | 0.0114 | 1.6675 | 0.377 |
| night_orders | 0.7467 | 0.6501 | 0.0966 | 0.067 | 0.1262 | 14.855 | <0.001 |
| day_orders | 3.4539 | 3.4213 | 0.0326 | -0.026 | 0.0912 | 0.9537 | 0.275 |
| orders | 4.2006 | 4.0714 | 0.1292 | 0.0635 | 0.1949 | 3.1735 | <0.001 |
| night_cm | 27.8211 | 40.2984 | -12.4774 | -14.1554 | -10.7993 | -30.9625 | <0.001 |
| total_cm | 364.3706 | 371.8357 | -7.465 | -13.7721 | -1.158 | -2.0076 | 0.020 |
| night_AOV | 475.5359 | 474.5427 | 0.9932 | -4.2066 | 6.193 | 0.2093 | 0.708 |
| AOV_all | 558.5882 | 558.1477 | 0.4405 | -2.1327 | 3.0137 | 0.0789 | 0.737 |
| CM_per_night_order | 37.2584 | 61.9853 | -24.7269 | -25.8681 | -23.5857 | -39.8916 | <0.001 |

Free delivery raised frequency by 0.0966 night orders per assigned user. The 95% interval runs from 0.067 to 0.126. Night conversion rose by 0.35 percentage points and night AOV by ₹0.99, with both intervals spanning zero. Variable night contribution fell by ₹12.48 per assigned user. The observed repeat rate describes self-selected night buyers and cannot establish that opening at night created a habit.

### Weekly novelty effect

| week | free | control | lift_pct | ci_low | ci_high |
|---|---|---|---|---|---|
| 2026-09-28 | 0.1084 | 0.0794 | 36.5735 | 26.6106 | 46.5364 |
| 2026-10-05 | 0.1003 | 0.0789 | 27.1882 | 17.8829 | 36.4935 |
| 2026-10-12 | 0.0954 | 0.0851 | 12.0466 | 3.8469 | 20.2462 |
| 2026-10-19 | 0.0904 | 0.079 | 14.4234 | 5.9266 | 22.9203 |
| 2026-10-26 | 0.0883 | 0.0801 | 10.1906 | 1.9266 | 18.4547 |
| 2026-11-02 | 0.0917 | 0.0815 | 12.5093 | 4.2092 | 20.8094 |
| 2026-11-09 | 0.088 | 0.0819 | 7.4668 | -0.6612 | 15.5949 |
| 2026-11-16 | 0.0842 | 0.0843 | -0.0289 | -7.4965 | 7.4387 |

Week-by-week intervals are descriptive (no multiple-comparison adjustment). A final-week effect near zero does not prove an exactly zero long-run effect.

## M5 Dashboard

[Open the dashboard](https://zippto-nightowl-atinvtmjas2frrsthdzfpa.streamlit.app/). Order filters apply to Overview, Unit economics, Cities & stores and Data explorer. Experiment compares both randomized groups over eight weeks. Ask the data uses the full study and provides all 12 answers with SQL. [Download the answer table](answer_table.csv).

## Bonus: daytime behaviour

| segment | users | pre_day_orders | post_day_orders |
|---|---|---|---|
| night user | 8968 | 3.4539 | 3.4391 |
| other | 33032 | 3.3991 | 3.4373 |

Night-user segments self-select; this comparison is descriptive, not causal.

## Bonus: four-week demand forecast

| week_start | forecast_orders |
|---|---|
| 2026-11-23 00:00:00 | 3570 |
| 2026-11-30 00:00:00 | 3570 |
| 2026-12-07 00:00:00 | 3570 |
| 2026-12-14 00:00:00 | 3570 |

| model | mae_orders_per_day | mape_pct |
|---|---|---|
| 28-day weekday averages | 18.2857 | 3.6966 |
| Seasonal naive (last training week repeated) | 19.3571 | 3.9121 |

Fixed two-week holdout: train 28 Sep–8 Nov, test 9–22 Nov. Forecast uses final 28 observed days by weekday, no trend, holidays or policy change. Forecast date range starts after the dataset, not today's date. MAE and MAPE evaluate daily orders. A flat weekly forecast is deliberate.

## M7 AI judgment

Claude assisted with the initial profiling, SQL, dashboard and memo. ChatGPT helped debug the Streamlit interface, validate the experiment and prepare regression tests.

The original AI-assisted refund check used an ambiguous refund column. Qualifying the column with the correct table alias resolved the query error. The rebuild checks that each refund matches a delivered order and never exceeds its GMV.

Another check exposed a misleading comparison. Selecting only control made the old experiment show an undefined lift while its caption still claimed a benefit. The corrected page compares both groups, including people with no orders. The checks use the raw CSVs to reproduce the twelve answers and reconcile scheduled store costs with the margin calculation.
