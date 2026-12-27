"""Ask-the-data helpers: ready-made questions, SQL safety checks, optional Gemini text-to-SQL."""
import json, re, urllib.error, urllib.request
import duckdb, pandas as pd

TABLES = {"orders": "one row per delivered order", "exp_users": "assigned users per experiment group", "quality": "data-cleaning counts"}
SCHEMA = """Table orders (one row per delivered order, cleaned, times in IST):
  order_id, customer_id, store_id, city (Bengaluru|Mumbai|Gurugram|Hyderabad), band (hour band: '1 Night 00-04','2 Morning 04-12','3 Afternoon 12-17','4 Evening 17-22','5 Late 22-24'),
  grp (experiment group: 'free_delivery','control' or 'unassigned'), order_date (date), hour (0-23), night (1 if hour<4 else 0), post (1 if on/after 2026-09-28 launch),
  gmv (order value, rupees), discount, delivery_fee, net_rev (22% of (gmv-discount) + delivery_fee), var_cm (margin before night store cost),
  cm (contribution margin per order AFTER rider, packaging and night store cost), on_time (1 if on time), refund (refunded gmv for this order, 0 if none).
Table exp_users (grp, users): number of assigned users per group.
Table quality (metric, value): cleaning counts: raw_rows, duplicate_rows_removed, test_orders_removed, refund_rows, cancelled_rows, delivered_orders, raw_rows_in_utc.
Rules: "since launch" means post = 1. Night means night = 1. Margin per order means AVG(cm). Net GMV = SUM(gmv - refund).
Per-user experiment metrics divide by exp_users.users, not by the number of ordering customers."""

def rs(x): return ("−" if x < 0 else "") + f"₹{abs(x):,.2f}"
def rs0(x): return ("−" if x < 0 else "") + f"₹{abs(x):,.0f}"
Q = []
def add(id_, label, sql, say, kw): Q.append(dict(id=id_, label=label, sql=sql.strip(), say=say, kw=kw))
add(1, "Q1. How many delivered orders are there after cleaning?", "SELECT COUNT(*) AS delivered_orders FROM orders", lambda d: f"There are {int(d.iloc[0,0]):,} delivered orders after cleaning, across all 16 weeks.", ["delivered","orders","how many","total","cleaning"])
add(2, "Q2. Net GMV by city since launch", "SELECT city, ROUND(SUM(gmv - refund), 2) AS net_gmv FROM orders WHERE post = 1 GROUP BY city ORDER BY net_gmv DESC", lambda d: f"{d.iloc[0,0]} leads with ₹{d.iloc[0,1]/1e7:.2f} crore net GMV; {d.iloc[-1,0]} is lowest at ₹{d.iloc[-1,1]/1e7:.2f} crore.", ["gmv","city","revenue","net","sales","rank"])
add(3, "Q3. What share of orders since launch are night orders?", "SELECT ROUND(100 * AVG(night), 2) AS night_share_pct FROM orders WHERE post = 1", lambda d: f"{d.iloc[0,0]}% of orders since launch were placed between midnight and 4 AM.", ["share","percent","night","proportion"])
add(4, "Q4. Average order value: night vs day", "SELECT CASE WHEN night=1 THEN 'Night' ELSE 'Day' END AS period, ROUND(AVG(gmv), 2) AS avg_order_value FROM orders WHERE post = 1 GROUP BY 1 ORDER BY 1 DESC", lambda d: "Night baskets average ₹%.2f against ₹%.2f by day." % (d.set_index('period').avg_order_value['Night'], d.set_index('period').avg_order_value['Day']), ["aov","average order","basket","order value"])
add(5, "Q5. On-time delivery %: night vs day", "SELECT CASE WHEN night=1 THEN 'Night' ELSE 'Day' END AS period, ROUND(100 * AVG(on_time), 2) AS on_time_pct FROM orders WHERE post = 1 GROUP BY 1 ORDER BY 1 DESC", lambda d: "Night deliveries are on time %.2f%% of the time against %.2f%% by day." % (d.set_index('period').on_time_pct['Night'], d.set_index('period').on_time_pct['Day']), ["on-time","on time","late","punctual","promised"])
add(6, "Q6. Contribution margin per order: night vs day", "SELECT CASE WHEN night=1 THEN 'Night' ELSE 'Day' END AS period, ROUND(AVG(cm), 2) AS margin_per_order FROM orders WHERE post = 1 GROUP BY 1 ORDER BY 1 DESC", lambda d: "After rider, packaging and store cost, a night order makes %s and a day order makes %s." % (rs(d.set_index('period').margin_per_order['Night']), rs(d.set_index('period').margin_per_order['Day'])), ["margin","profit","contribution","money","lose","profitable"])
add(7, "Q7. Which city loses the most per night order?", "SELECT city, ROUND(AVG(cm), 2) AS margin_per_night_order FROM orders WHERE post = 1 AND night = 1 GROUP BY city ORDER BY margin_per_night_order", lambda d: f"{d.iloc[0,0]} loses the most, ₹{abs(d.iloc[0,1]):.2f} on every night order.", ["worst","city","loses","negative","most"])
add(8, "Q8. Night repeat rate", "SELECT ROUND(100 * AVG((k >= 2)::INT), 2) AS repeat_pct, COUNT(*) AS night_customers FROM (SELECT customer_id, COUNT(*) AS k FROM orders WHERE post = 1 AND night = 1 GROUP BY customer_id)", lambda d: f"{d.iloc[0,0]}% of the {int(d.iloc[0,1]):,} customers who ordered at night placed 2 or more night orders.", ["repeat","loyal","retention","return","habit"])
add(9, "Q9. Refund rate: night vs day", "SELECT CASE WHEN night=1 THEN 'Night' ELSE 'Day' END AS period, ROUND(100 * SUM(refund) / SUM(gmv), 3) AS refund_rate_pct FROM orders WHERE post = 1 GROUP BY 1 ORDER BY 1 DESC", lambda d: "Refunds are %.3f%% of GMV at night against %.3f%% by day." % (d.set_index('period').refund_rate_pct['Night'], d.set_index('period').refund_rate_pct['Day']), ["refund","returned","money back"])
add(10, "Q10. How many duplicate rows were removed?", "SELECT value AS duplicate_rows_removed FROM quality WHERE metric = 'duplicate_rows_removed'", lambda d: f"{int(d.iloc[0,0]):,} duplicate order rows were removed during cleaning.", ["duplicate","dedup","twice"])
add(11, "Q11. How many raw rows had UTC timestamps?", "SELECT value AS raw_rows_in_utc FROM quality WHERE metric = 'raw_rows_in_utc'", lambda d: f"{int(d.iloc[0,0]):,} raw rows were stamped in UTC and converted to IST.", ["utc","timezone","time zone","ist"])
add(12, "Q12. Free delivery vs control: night orders per assigned user", "WITH n AS (SELECT grp, COUNT(*) AS night_orders FROM orders WHERE post = 1 AND night = 1 GROUP BY grp) SELECT u.grp, u.users, n.night_orders, ROUND(n.night_orders * 1.0 / u.users, 4) AS night_orders_per_user, ROUND(100 * ((n.night_orders * 1.0 / u.users) / MAX(CASE WHEN u.grp = 'control' THEN n.night_orders * 1.0 / u.users END) OVER () - 1), 2) AS lift_pct FROM exp_users u JOIN n USING (grp) ORDER BY u.grp", lambda d: "Free-delivery users placed %.4f night orders each against %.4f for control, a lift of %.2f%%, but see the weekly view: it fades." % (d.set_index('grp').night_orders_per_user['free_delivery'], d.set_index('grp').night_orders_per_user['control'], d.set_index('grp').lift_pct['free_delivery']), ["experiment","free delivery","control","lift","treatment","ab test"])
add(13, "Extra: weekly lift of free delivery (novelty effect)", "WITH w AS (SELECT date_trunc('week', order_date)::DATE AS week, grp, COUNT(*) AS n FROM orders WHERE post = 1 AND night = 1 AND grp <> 'unassigned' GROUP BY 1, 2) SELECT f.week, ROUND(100 * ((f.n * 1.0 / uf.users) / (c.n * 1.0 / uc.users) - 1), 1) AS lift_pct FROM w f JOIN w c ON c.week = f.week AND c.grp = 'control' JOIN exp_users uf ON uf.grp = 'free_delivery' JOIN exp_users uc ON uc.grp = 'control' WHERE f.grp = 'free_delivery' ORDER BY f.week", lambda d: f"The lift starts at {d.iloc[0,1]}% in week 1 and ends at {round(d.iloc[-1,1]) + 0}% in week {len(d)}: a novelty effect.", ["weekly","novelty","fade","week","trend"])
add(14, "Extra: break-even orders per night store", "WITH s AS (SELECT store_id, order_date, COUNT(*) AS n, AVG(var_cm) AS m FROM orders WHERE post = 1 AND night = 1 GROUP BY 1, 2) SELECT ROUND(AVG(m), 2) AS earned_per_order_before_store_cost, ROUND(2300 / AVG(m), 1) AS break_even_orders_per_night, ROUND(AVG(n), 1) AS actual_orders_per_night FROM s", lambda d: f"A night store needs about {d.iloc[0,1]:.0f} orders a night to cover its ₹2,300 cost but averages {d.iloc[0,2]:.0f}.", ["break-even","breakeven","break even","store cost","needs"])
add(15, "Extra: profit per night by store", "WITH s AS (SELECT store_id, city, order_date, COUNT(*) AS n, AVG(var_cm) AS m FROM orders WHERE post = 1 AND night = 1 GROUP BY 1, 2, 3) SELECT store_id, city, ROUND(AVG(n), 1) AS orders_per_night, ROUND(AVG(n * m - 2300), 0) AS profit_per_night FROM s GROUP BY 1, 2 ORDER BY profit_per_night", lambda d: f"{int((d.profit_per_night>0).sum())} of {len(d)} night stores make a profit; the worst is {d.iloc[0,0]} ({d.iloc[0,1]}) at {rs0(d.iloc[0,3])} a night.", ["store","stores","which store","best store"])
add(16, "Extra: night orders by hour", "SELECT hour, COUNT(*) AS orders FROM orders WHERE post = 1 AND night = 1 GROUP BY hour ORDER BY hour", lambda d: f"The busiest night hour is {int(d.sort_values('orders').iloc[-1,0])}:00 with {int(d.orders.max()):,} orders.", ["hour","busiest","peak","time of night"])
add(17, "Extra: margin per order by city and period", "SELECT city, CASE WHEN night=1 THEN 'Night' ELSE 'Day' END AS period, ROUND(AVG(cm), 2) AS margin_per_order FROM orders WHERE post = 1 GROUP BY 1, 2 ORDER BY 1, 2 DESC", lambda d: "Day margin per order ranges from %s to %s across cities; night ranges from %s to %s." % (rs(d[d.period=='Day'].margin_per_order.min()), rs(d[d.period=='Day'].margin_per_order.max()), rs(d[d.period=='Night'].margin_per_order.min()), rs(d[d.period=='Night'].margin_per_order.max())), ["by city","compare cities","each city"])
QUESTIONS = {q["id"]: q for q in Q}

FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|attach|detach|copy|pragma|install|load|export|import|call|set|read_\w+|glob|parquet|csv|json|http\w*|information_schema|duckdb_\w+|sqlite_\w+)\b", re.I)
def validate_sql(sql: str) -> str:
    """Return a safe single SELECT/WITH statement, or raise ValueError."""
    s = re.sub(r"^\s*```(?:sql)?|```\s*$", "", sql or "", flags=re.I).strip()
    s = re.sub(r"--[^\n]*|/\*.*?\*/", " ", s, flags=re.S).strip().rstrip(";").strip()
    if not s: raise ValueError("Empty query.")
    if ";" in s: raise ValueError("Only one statement is allowed.")
    if not re.match(r"^(select|with)\b", s, re.I): raise ValueError("Only SELECT queries are allowed.")
    bad = FORBIDDEN.search(s)
    if bad: raise ValueError(f"'{bad.group(0)}' is not allowed.")
    return s

def connect(orders: pd.DataFrame, exp_users: pd.DataFrame, quality: pd.DataFrame):
    con = duckdb.connect(); [con.register(n, d) for n, d in (("orders", orders), ("exp_users", exp_users), ("quality", quality))]
    con.execute("SET enable_external_access=false"); con.execute("SET lock_configuration=true"); return con

def run(con, sql: str, limit: int = 200) -> pd.DataFrame:
    return con.execute(f"SELECT * FROM ({validate_sql(sql)}) LIMIT {int(limit)}").df()

def closest(text: str):
    t = (text or "").lower(); scores = [(sum(k in t for k in q["kw"]), q["id"]) for q in Q]; best = max(scores)
    return QUESTIONS[best[1]] if best[0] > 0 else None

API = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_MODELS = ("gemini-2.5-flash", "gemini-2.0-flash")
def _http(url, key, body=None):
    req = urllib.request.Request(url, method="POST" if body is not None else "GET", data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try: return json.load(urllib.request.urlopen(req, timeout=25))
    except urllib.error.HTTPError as e:
        try: msg = json.loads(e.read().decode())["error"]["message"]
        except Exception: msg = str(e.reason)
        err = RuntimeError(f"Google replied {e.code}: {msg[:220]}"); err.code = e.code; raise err
    except Exception as e: raise RuntimeError(f"Could not reach Google ({type(e).__name__}).")

def list_flash_models(key):
    """Ask Google which text models this key can use; newest Flash models first."""
    out = _http(f"{API}/models?pageSize=200", key); names = []
    for m in out.get("models", []):
        n = m.get("name", "").replace("models/", "")
        if "generateContent" in m.get("supportedGenerationMethods", []) and "flash" in n and not re.search(r"tts|image|live|audio|embed|vision|preview-\d|exp", n): names.append(n)
    return sorted(names, key=lambda n: ("lite" in n, [-ord(c) for c in n]))   # newest first, "lite" last

def gemini_sql(question: str, key: str, models=DEFAULT_MODELS) -> str:
    prompt = f"You write DuckDB SQL for an analytics table. Return ONLY one SELECT query, no explanation, no markdown.\n{SCHEMA}\nQuestion: {question}"
    body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0}}
    errors, tried = [], []
    def attempt(m):
        tried.append(m)
        out = _http(f"{API}/models/{m}:generateContent", key, body)
        return re.sub(r"^```(?:sql)?|```$", "", out["candidates"][0]["content"]["parts"][0]["text"].strip(), flags=re.M).strip()
    for m in models:
        try: return attempt(m)
        except Exception as e:
            errors.append(str(e))
            if getattr(e, "code", None) in (400, 401, 403) and "API key" in str(e): raise
    try:                                   # the default model names may be retired: discover current ones
        for m in [x for x in list_flash_models(key) if x not in tried][:3]:
            try: return attempt(m)
            except Exception as e: errors.append(str(e))
    except Exception as e: errors.append(str(e))
    raise RuntimeError(" | ".join(dict.fromkeys(errors))[:400] or "The AI service did not answer.")
