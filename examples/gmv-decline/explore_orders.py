import csv
from datetime import date, timedelta
from collections import Counter, defaultdict
from statistics import median
with open("orders.csv", newline="", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))
for r in rows:
    r["date"] = date.fromisoformat(r["order_date"])
    for k in ["quantity", "unit_price_cents", "discount_cents"]:
        r[k] = int(r[k])
    r["gross"] = r["quantity"] * r["unit_price_cents"]
    r["net"] = r["gross"] - r["discount_cents"]
cats = sorted({r["category"] for r in rows})
assert all(len({r["date"] for r in rows if r["category"] == c})==91 for c in cats)
def pct(cur,prev):
    return round(100*(cur/prev-1),3)
def totals(g):
    p = [r for r in g if r["order_status"] == "paid"]
    qty = sum(r["quantity"] for r in p)
    gross = sum(r["gross"] for r in p)
    net = sum(r["net"] for r in p)
    return dict(n=len(p), total=len(g), GMV=net/100, AOV=net/100/len(p), qpo=qty/len(p), gross_unit=gross/100/qty, disc_po=(gross-net)/100/len(p), cancel=100*(len(g)-len(p))/len(g))
group = {(m,c):[r for r in rows if r["date"].month==m and (r["category"]==c or c=="Total")] for m in range(4,7) for c in cats+["Total"]}
metrics = {k: totals(g) for k,g in group.items()}
for c in cats+["Total"]:
    for prev,cur in [(4,5),(5,6),(4,6)]:
        b,a = metrics[prev,c], metrics[cur,c]
        print(c,prev,cur,"change", {k:pct(a[k],b[k]) for k in ["n","total","GMV","AOV","qpo","gross_unit","disc_po"]}, "dGMV", round(a["GMV"]-b["GMV"],2))
    if c!="Total":
        print(c, "details", *[{k:round(v,4) for k,v in metrics[m,c].items()} for m in (4,5,6)])
    else:
        print("daily GMV",*[round(metrics[m,c]["GMV"]/d,4) for m,d in [(4,30),(5,31),(6,30)]])
print("aligned weeks: columns = April, May, June (each 28 days, then June vs May percent)")
for c in cats+["Total"]:
    compact = []
    for start in [date(2025,4,6),date(2025,5,4),date(2025,6,1)]:
        p = totals([r for r in rows if start<=r["date"]<start+timedelta(days=28) and (c=="Total" or r["category"]==c)])
        compact.append({k:round(p[k],4) for k in ["n","GMV","AOV","gross_unit"]})
    print(c,compact,{k:pct(compact[2][k],compact[1][k]) for k in compact[1]})
for c,key in [("Electronics","n"),("Home","gross_unit")]:
    print("week breakdown",c,key)
    for m,d in [(5,4),(6,1)]:
        print(m, [round(totals([r for r in group[m,c] if d+7*i<=r["date"].day<d+7*(i+1)])[key],3) for i in range(4)])
print("home unit price by month")
for m in range(4,7):
    a=sorted([r["unit_price_cents"]/100 for r in group[m,"Home"] if r["order_status"]=="paid"])
    print(m,[a[round(i*(len(a)-1))] for i in (0,.10,.25,.50,.75,.9,1)],sum(x>=60 for x in a),len(a))
print("mix and within-category contributions to AOV (using May AOV for mix)")
mix = sum((metrics[6,c]["n"]/metrics[6,"Total"]["n"]-metrics[5,c]["n"]/metrics[5,"Total"]["n"])*metrics[5,c]["AOV"] for c in cats)
within = sum(metrics[6,c]["n"]/metrics[6,"Total"]["n"]*(metrics[6,c]["AOV"]-metrics[5,c]["AOV"]) for c in cats)
print(mix, within, mix+within)
assert abs(mix+within-(metrics[6,"Total"]["AOV"]-metrics[5,"Total"]["AOV"])) < 1e-8
print("size of declines Electronics/Home, offset Beauty/Apparel")
diffs={c:metrics[6,c]["GMV"]-metrics[5,c]["GMV"] for c in cats}
overall=metrics[6,"Total"]["GMV"]-metrics[5,"Total"]["GMV"]
assert abs(sum(diffs.values())-overall)<1e-8
print(diffs,overall,{c:round(v/overall*100,2) for c,v in diffs.items()})
print("total and QoQ")
print(totals(rows))
