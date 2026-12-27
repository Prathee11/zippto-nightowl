# Zippto Night Owl

[Live dashboard](https://zippto-nightowl-atinvtmjas2frrsthdzfpa.streamlit.app/) · [Report and SQL](REPORT.md) · [CFO memo](CFO_MEMO.md) · [12 answers and queries](answer_table.csv)

**End the blanket fee waiver.** Night operations lost ₹6.32 lakh across four cities from 28 September through 22 November 2026. Retain paid service in Bengaluru, test paid demand in Mumbai for four weeks and evaluate consolidation in Gurugram and Hyderabad.

| Decision question | Evidence |
|---|---|
| Did night delivery cover its costs? | Night contribution was −₹21.52 per order after all 896 scheduled store-nights. Day contribution was +₹97.17. |
| Did waiving ₹25 increase demand? | The free group placed 0.7467 night orders per assigned user against 0.6501 in control. The pooled difference was +14.85%. |
| Did the extra orders pay for the waiver? | Night contribution per assigned user fell ₹12.48 before fixed store costs. The 95% interval for the change was −₹14.16 to −₹10.80. |
| Is there evidence of habit formation? | Lift fell from 36.6% to approximately zero over eight weeks. The daytime difference was inconclusive. The experiment isolates the effect of the fee. |

## Explore the study

Select **Period → Single week** to compare weeks. City, hour band, experiment group, hour and ID filters apply to order-level analysis. The six headline cards use the current selection. Choose the night band to see night repeat. The store view supports city-to-store drill-down.

**Experiment** always compares all 42,000 assigned users, including people with no deliveries. The page retains both groups when an order filter is active elsewhere. Expand the methods section for randomization checks. **Ask the data** supports Q1–Q17 without credentials. Each result includes SQL and a CSV download.

## Reproduce the analysis

Use Python 3.12 and run the following commands in the repository root. The app uses the prepared exports. Keep the existing banner and Streamlit configuration.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

To regenerate the exports, extract the [competition dataset](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) locally alongside `build.py`. It needs `orders.csv`, `customers.csv`, `stores.csv`, `experiment_assignment.csv`, `cost_sheet.json` and `cost_rider_by_hour.csv`. Keep raw inputs and credentials out of public commits. The rebuild replaces generated exports, the report and the memo.

```bash
python -m pip install -r requirements-analysis.txt
python build.py
python -m unittest -v test_dashboard
```

[Cleaning SQL](clean.sql) converts timestamps to IST before applying the 00:00–04:00 window and launch date, links refunds and creates a complete schedule of fixed costs. [Answer queries](answers.py) use DuckDB. [Experiment analysis](exp.py) estimates user-level differences and confidence intervals. The [report](REPORT.md) includes the data audit, AI disclosure, daytime comparison and a backtested four-week forecast. The optional MySQL scripts under `.sql` are separate from the DuckDB rebuild.
