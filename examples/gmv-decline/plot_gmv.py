import csv
import os
import warnings
from collections import defaultdict
from datetime import date
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, fontManager
from matplotlib.ticker import FuncFormatter, MultipleLocator

warnings.filterwarnings("error", message=r"Glyph .* missing from font")
target = Path("report")
months = ["2025-04", "2025-05", "2025-06"]
category_names = {"Electronics": "电子", "Home": "家居", "Beauty": "美妆", "Apparel": "服饰"}
sums = defaultdict(lambda: [0, 0, 0])
seen = set()
dates = set()
matched_windows = [0, 0]
home_orders_above_threshold = defaultdict(int)
home_threshold_cents = 6000

with open("orders.csv", encoding="utf-8-sig", newline="") as file:
    for row in csv.DictReader(file):
        day = row["order_date"]
        month = day[:7]
        if month not in months:
            continue
        assert row["order_id"] not in seen
        seen.add(row["order_id"])
        dates.add(day)
        paid = row["order_status"] == "paid"
        net_cents = int(row["quantity"]) * int(row["unit_price_cents"]) - int(row["discount_cents"])
        if paid:
            if "2025-05-04" <= day <= "2025-05-31":
                matched_windows[0] += net_cents
            elif "2025-06-01" <= day <= "2025-06-28":
                matched_windows[1] += net_cents
            if row["category"] == "Home" and int(row["unit_price_cents"]) >= home_threshold_cents:
                home_orders_above_threshold[month] += 1
        for category in ("全店", category_names[row["category"]]):
            stats = sums[month, category]
            stats[0] += 1
            if paid:
                stats[1] += 1
                stats[2] += net_cents
            else:
                assert row["order_status"] == "cancelled"

assert len(dates) == 91 and len(seen) == 6836

def measures(month, category):
    all_orders, paid_orders, cents = sums[month, category]
    gmv = Fraction(cents, 100)
    return paid_orders, gmv, gmv / paid_orders, Fraction(all_orders - paid_orders, all_orders)

def decompose(category):
    may_orders, may_gmv, may_aov, _ = measures(months[1], category)
    june_orders, june_gmv, june_aov, _ = measures(months[2], category)
    volume = (june_orders - may_orders) * (may_aov + june_aov) / 2
    aov = (june_aov - may_aov) * Fraction(may_orders + june_orders, 2)
    assert volume + aov == june_gmv - may_gmv
    return volume, aov

def number(value, digits=0):
    return f"{float(value):,.{digits}f}"

def percent(value, digits=1):
    return f"{float(value)*100:.{digits}f}%"

def signed(value, digits=0):
    return f"{float(value):+,.{digits}f}".replace("-", "−")

total = [measures(month, "全店") for month in months]
net_delta = total[2][1] - total[1][1]
volume, aov = decompose("全店")
by_category = {name: decompose(name) for name in category_names.values()}
assert sum(sum(parts) for parts in by_category.values()) == net_delta

may_total, june_total = total[1][0], total[2][0]
mix_effect = 0
for category in by_category:
    may_orders, _, may_aov, _ = measures(months[1], category)
    june_orders, _, june_aov, _ = measures(months[2], category)
    mix_effect += (Fraction(june_orders, june_total) - Fraction(may_orders, may_total)) * (may_aov + june_aov) / 2

target.mkdir(exist_ok=True)
windows_fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
font_path = windows_fonts / "msyh.ttc"
bold_path = windows_fonts / "msyhbd.ttc"
font_family = None
if not (font_path.is_file() and bold_path.is_file()):
    installed = {entry.name for entry in fontManager.ttflist}
    preferred = ("Noto Sans CJK SC", "Source Han Sans SC", "PingFang SC", "SimHei", "Microsoft YaHei")
    font_family = next((name for name in preferred if name in installed), None)
    if font_family is None:
        raise SystemExit("Install a Chinese font such as Noto Sans CJK SC and rerun to redraw the charts.")


def font(size, bold=False):
    if font_family is not None:
        return FontProperties(family=font_family, size=size, weight="bold" if bold else "normal")
    return FontProperties(fname=bold_path if bold else font_path, size=size)

ink, muted, grid = "#172B3A", "#526576", "#DCE5EB"
blue, teal = "#295B8B", "#198477"
pale = "#EFF5FA"

def figure(figsize, title, subtitle):
    fig, ax = plt.subplots(figsize=figsize, facecolor="white")
    fig.text(.04, .925, title, fontproperties=font(19, True), color=ink, va="top")
    fig.text(.04, .808, subtitle, fontproperties=font(10), color=muted, va="top")
    ax.set_facecolor("white")
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(length=0, pad=7, colors=muted)
    ax.set_axisbelow(True)
    return fig, ax

def tick_fonts(ax, size=10):
    for tick in ax.get_xticklabels() + ax.get_yticklabels():
        tick.set_fontproperties(font(size))

fig, ax = figure((8.4, 3.65), "GMV 在 5 月见顶，6 月回落", "2025 年 4–6 月  ·  支付订单折后金额  ·  万美元")
fig.subplots_adjust(left=.105, right=.945, bottom=.19, top=.70)
series = [float(row[1]) / 10000 for row in total]
ax.set_xlim(-.17, 2.17)
ax.set_ylim(12, 22.7)
ax.set_xticks([0, 1, 2], ["4 月", "5 月", "6 月"])
ax.set_yticks([12, 14, 16, 18, 20, 22])
ax.grid(axis="y", color=grid, linewidth=.8)
ax.plot([0, 1, 2], series, color=blue, lw=2.6, marker="o", markersize=7,
        markeredgewidth=1.5, markeredgecolor="white", clip_on=True)
for i, value in enumerate(series):
    ax.annotate(f"{value:.2f}", (i, value), xytext=(0, 8), textcoords="offset points",
                ha="center", va="bottom", color=blue, fontproperties=font(11, True))
tick_fonts(ax)
fig.savefig(target / "monthly-gmv.png", dpi=165, facecolor="white")
plt.close(fig)

fig, ax = figure((8.4, 4.15), "电子少单，家居客单价下滑", "2025 年 6 月相较 5 月  ·  各品类对 GMV 变化的贡献  ·  万美元")
fig.subplots_adjust(left=.12, right=.84, bottom=.18, top=.665)
categories = ["电子", "家居", "美妆", "服饰"]
ax.set_xlim(-4.05, 1.12)
ax.set_ylim(-.62, 3.62)
ax.set_yticks(range(len(categories)), categories)
ax.invert_yaxis()
ax.xaxis.set_major_locator(MultipleLocator(1))
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}".replace("-", "−")))
ax.grid(axis="x", color=grid, linewidth=.8)
ax.axvline(0, color="#889AA8", linewidth=1.15, zorder=2)
bar_colors = (blue, teal)
for y, category in enumerate(categories):
    pos, neg = 0.0, 0.0
    for contribution, color in zip(by_category[category], bar_colors):
        value = float(contribution / 10000)
        ax.barh(y, value, left=pos if value >= 0 else neg, height=.54, color=color, zorder=3)
        pos += max(0.0, value)
        neg += min(0.0, value)
    net = sum(by_category[category]) / 10000
    ax.text(1.15, y, signed(net, 2) if abs(net) >= Fraction(1, 200) else signed(net, 4),
            transform=ax.get_yaxis_transform(), fontproperties=font(10, True),
            color=ink, ha="right", va="center", clip_on=False)
ax.text(1.15, 1.04, "净变动", transform=ax.transAxes, fontproperties=font(9), color=muted,
        va="bottom", ha="right", clip_on=False)
tick_fonts(ax)
for tick in ax.get_yticklabels():
    tick.set_fontproperties(font(11, True))
    tick.set_color(ink)
legend_handles = [matplotlib.patches.Patch(facecolor=color, label=label)
                  for color, label in zip(bar_colors, ["支付单量贡献", "品类内客单价贡献"])]
fig.legend(handles=legend_handles, loc="upper left", bbox_to_anchor=(.035, .755), ncol=2,
           frameon=False, prop=font(9), handlelength=1.3, labelcolor=muted, borderaxespad=.4)
fig.savefig(target / "category-contribution.png", dpi=165, facecolor="white")
plt.close(fig)

table = []
for month, (orders, gmv, order_value, cancelled) in zip(("4 月", "5 月", "6 月"), total):
    table.append(f"| {month} | {number(gmv, 2)} | {orders:,} | {number(order_value, 2)} | {percent(cancelled, 2)} |")
table = "\n".join(table)
june_below_april = 1 - total[2][1] / total[0][1]
aligned_decline = 1 - Fraction(matched_windows[1], matched_windows[0])
may_electronics, june_electronics = (measures(month, "电子")[0] for month in months[1:])
may_home_aov, june_home_aov = (measures(month, "家居")[2] for month in months[1:])
first_date, last_date = map(date.fromisoformat, (min(dates), max(dates)))


def chinese_date(day):
    return f"{day.month} 月 {day.day} 日"

body = f"""# 2025 年 4–6 月经营简报

**6 月 GMV 环比下降 {percent(-net_delta / total[1][1])}，少了 {number(-net_delta, 2)} 美元，较 4 月低 {percent(june_below_april)}。** 按全店口径拆分，支付订单减少贡献约 **{percent(volume / net_delta, 0)}**（−{number(-volume)} 美元），客单价下降贡献约 **{percent(aov / net_delta, 0)}**（−{number(-aov)} 美元）。

| 月份 | GMV（美元） | 支付订单 | 客单价（美元） | 取消率 |
| --- | ---: | ---: | ---: | ---: |
{table}

![图 1｜4 月 GMV 为 {series[0]:.2f} 万美元，5 月升至 {series[1]:.2f} 万，6 月降至 {series[2]:.2f} 万](monthly-gmv.png)

取 5 月 4–31 日和 6 月 1–28 日两个星期构成相同的 28 天窗口，6 月 GMV 仍低约 {percent(aligned_decline, 0)}。

![图 2｜电子的降幅主要来自支付单量，家居的降幅主要来自品类内客单价](category-contribution.png)

- **电子是最大拖累，GMV 少了 {number(-sum(by_category["电子"]))} 美元，占全店净降幅约 {percent(sum(by_category["电子"]) / net_delta, 0)}。** 支付订单从 {may_electronics} 降到 {june_electronics} 单（−{percent(1 - Fraction(june_electronics, may_electronics))}）。电子订单占比从 {percent(Fraction(may_electronics, may_total))} 降到 {percent(Fraction(june_electronics, june_total))}，也拉低了全店客单价。全店客单价每单少了 {number(total[1][2] - total[2][2], 2)} 美元，其中 {number(-mix_effect, 2)} 美元来自品类占比变化。优先核对电子品类的流量、转化和库存记录。
- **家居 GMV 少了 {number(-sum(by_category["家居"]))} 美元，主要拖累来自客单价（−{percent(1 - june_home_aov / may_home_aov)}）。** 5 月有 {home_orders_above_threshold[months[1]]} 笔支付订单的折前单价为 {home_threshold_cents // 100} 美元及以上，6 月为 {home_orders_above_threshold[months[2]]} 笔，变化从 6 月 1 日就已出现。优先核对家居 SKU 的销量、历史标价及上下架记录。
- **美妆 GMV 增加 {number(sum(by_category["美妆"]))} 美元**，抵消了部分降幅。服饰基本持平。

数据是合成订单，覆盖 {first_date.year} 年 {chinese_date(first_date)}至 {chinese_date(last_date)}的 {len(dates)} 天。GMV 为支付订单折后金额，客单价为 GMV 除以支付订单数。分解用两月平均客单价计算单量贡献，用两月平均支付单量计算客单价贡献。源表缺少 SKU、渠道和库存字段，原因仍需外部数据核实。[订单数据](../orders.csv) · [指标口径](../DATA.md)
"""
(target / "gmv-report.md").write_text(body, encoding="utf-8")
