"""User-randomized ITT experiment; all assigned users retained, including zeros."""
import numpy as np
import pandas as pd
from scipy import stats
from answers import c

u = c.sql("""
SELECT e.customer_id, experiment_group g, c.city,
       date_diff('day',signup_date,DATE '2026-09-28') tenure,
       count(o.order_id) FILTER(WHERE NOT post) pre_orders,
       coalesce(sum(gmv) FILTER(WHERE NOT post),0) pre_gmv,
       count(o.order_id) FILTER(WHERE night AND post) night_orders,
       count(o.order_id) FILTER(WHERE NOT night AND post) day_orders,
       count(o.order_id) FILTER(WHERE post) orders,
       coalesce(sum(gmv) FILTER(WHERE night AND post),0) night_gmv,
       coalesce(sum(gmv) FILTER(WHERE post),0) gmv,
       coalesce(sum(var_cm) FILTER(WHERE night AND post),0) night_cm,
       coalesce(sum(var_cm) FILTER(WHERE post),0) total_cm
FROM exp e LEFT JOIN cust c USING(customer_id)
LEFT JOIN fact o USING(customer_id) GROUP BY ALL
""").df()
assert u.customer_id.is_unique and u.city.notna().all(), "Assignment/customer dimension validation failed"
assert set(u.g) == {"free_delivery", "control"}
u["night_conv"] = (u.night_orders > 0).astype(float)
a, b = u[u.g == "free_delivery"], u[u.g == "control"]
cols = ["metric","free","control","diff","ci_low","ci_high","lift_pct","p"]

def row(m, x, y):
    """Welch two-sample test and t-based interval, unit = assigned user."""
    x, y = x.dropna(), y.dropna()
    d = x.mean()-y.mean()
    v1, v0 = x.var()/len(x), y.var()/len(y)
    se = np.sqrt(v1+v0)
    if se > 0:
        df = (v1+v0)**2/(v1**2/(len(x)-1)+v0**2/(len(y)-1))
        crit = stats.t.ppf(.975,df)
        p = 2*stats.t.sf(abs(d/se),df)
    else:
        crit,p = 0, (1 if d==0 else 0)
    lift = 100*d/y.mean() if y.mean()!=0 else np.nan
    return [m,x.mean(),y.mean(),d,d-crit*se,d+crit*se,lift,p]

def ratio(m, num, den):
    """Ratio of totals; delta-method variance clustered at assigned-user level."""
    r=[]
    for z in (a,b):
        if z[den].sum()==0: return [m]+[np.nan]*7
        R=z[num].sum()/z[den].sum()
        r.append((R,(z[num]-R*z[den]).var()/len(z)/z[den].mean()**2))
    d=r[0][0]-r[1][0]; se=np.sqrt(r[0][1]+r[1][1])
    p=2*stats.norm.sf(abs(d/se)) if se>0 else (1 if d==0 else 0)
    return [m,r[0][0],r[1][0],d,d-1.96*se,d+1.96*se,100*d/r[1][0] if r[1][0] else np.nan,p]

bal=pd.DataFrame([row(m,a[m],b[m]) for m in ["tenure","pre_orders","pre_gmv"]],columns=cols)
srm=stats.chisquare([len(a),len(b)]).pvalue
city_p=stats.chi2_contingency(pd.crosstab(u.g,u.city))[1]
eff=pd.DataFrame([row(m,a[m],b[m]) for m in ["night_conv","night_orders","day_orders","orders","night_cm","total_cm"]]
    +[ratio("night_AOV","night_gmv","night_orders"),ratio("AOV_all","gmv","orders"),ratio("CM_per_night_order","night_cm","night_orders")],columns=cols)

w=c.sql("""SELECT week, grp, customer_id, count(*) k FROM fact WHERE night AND post GROUP BY ALL""").df()
weekly=[]
for wk in pd.date_range("2026-09-28",periods=8,freq="7D"):
    z=w[pd.to_datetime(w.week)==wk]
    s=[]
    for g,n in (("free_delivery",len(a)),("control",len(b))):
        k=z[z.grp==g].k
        m=k.sum()/n
        # Sum of squares includes implicit zero-order users; sample variance/n.
        s.append((m,max(0,(k.pow(2).sum()-n*m*m)/(n-1)/n)))
    (m1,v1),(m0,v0)=s
    if m0>0 and m1>0:
        L=m1/m0; se=L*np.sqrt(v1/m1**2+v0/m0**2)
        lift,low,high=100*(L-1),100*(L-1-1.96*se),100*(L-1+1.96*se)
    else: lift=low=high=np.nan
    weekly.append([wk.date(),m1,m0,lift,low,high])
weekly=pd.DataFrame(weekly,columns=["week","free","control","lift_pct","ci_low","ci_high"])

if __name__=="__main__":
    print("Assigned users",len(a),len(b),"SRM p",srm,"City p",city_p)
    print(bal.to_string(index=False))
    print(eff.to_string(index=False))
    print(weekly.to_string(index=False))
