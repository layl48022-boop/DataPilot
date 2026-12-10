import csv
from collections import defaultdict
from fractions import Fraction
with open("orders.csv", encoding="utf-8-sig", newline="") as f:
    totals = defaultdict(lambda: [0, 0])
    seen = set()
    for row in csv.DictReader(f):
        month = row["order_date"][:7]
        if month not in ("2025-05", "2025-06") or row["order_status"] != "paid":
            continue
        assert row["order_id"] not in seen
        seen.add(row["order_id"])
        net = int(row["quantity"]) * int(row["unit_price_cents"]) - int(row["discount_cents"])
        for c in [row["category"], "Total"]:
            totals[month, c][0] += 1
            totals[month, c][1] += net
cats = ["Total", "Electronics", "Home", "Beauty", "Apparel"]
def values(c,m):
    n, g = totals[m,c]
    return n, Fraction(g,100), Fraction(g,100*n)
overall = None
category_diffs = []
for c in cats:
    n0,g0,a0 = values(c,"2025-05")
    n1,g1,a1 = values(c,"2025-06")
    volume = (n1-n0)*(a0+a1)/2
    aov = (a1-a0)*Fraction(n0+n1,2)
    delta = g1-g0
    assert volume+aov == delta
    if c=="Total":
        overall = delta
        print("overall_volume_and_aov_pct", float(volume/delta*100), float(aov/delta*100))
    else:
        category_diffs.append(delta)
    print(c, n0, n1, *(round(float(v),4) for v in [a0,a1,g0,g1,delta,volume,aov,delta/overall*100]))
assert sum(category_diffs)==overall
n0,_,t0 = values("Total","2025-05")
n1,_,t1 = values("Total","2025-06")
mix, within = Fraction(0),Fraction(0)
for c in cats[1:]:
    k0,_,a0=values(c,"2025-05")
    k1,_,a1=values(c,"2025-06")
    s0,s1=Fraction(k0,n0), Fraction(k1,n1)
    mix += (s1-s0)*(a0+a1)/2
    within += (a1-a0)*(s0+s1)/2
    print("share",c,float(s0*100),float(s1*100))
assert mix+within==t1-t0
print("aov_split_per_order",float(mix),float(within),float(t1-t0),float(mix/(mix+within)*100))
print("aov_split_gmv",float(mix*Fraction(n0+n1,2)),float(within*Fraction(n0+n1,2)))
