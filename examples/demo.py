"""Make synthetic order and payment files, with an optional worked analysis."""

import argparse
import csv
from datetime import date, timedelta
from html import escape
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
QUERY = HERE.parent / ".agents/skills/datapilot/scripts/query.py"
START = date(2025, 3, 3)
END = date(2025, 4, 14)
BINDINGS = {"order_status": "fulfilled", "payment_state": "settled",
            "start": START.isoformat(), "end": END.isoformat()}


def write_csv(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(headers)
        writer.writerows(rows)


def make_data(output):
    orders, payments = [], []
    regions = ("North", "South", "West")
    for week, count in enumerate((12, 14, 13, 18, 17, 22)):
        for index in range(count + 2):
            order = f"o{week:02}{index:02}"
            buyer = f"buyer-{index % 15:02}"
            purchased = START + timedelta(days=week * 7 + index % 7)
            status = "fulfilled" if index < count else "cancelled"
            orders.append((order, buyer, regions[index % len(regions)], purchased, status))
            amount = 1_500 + 125 * (index % 10)
            payments.extend(((order, "settled", amount // 2),
                             (order, "settled", amount - amount // 2),
                             (order, "voided", 100)))
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "orders.csv", ["order_id", "buyer_id", "region", "order_date", "status"], orders)
    write_csv(output / "payments.csv", ["order_id", "state", "amount_cents"], payments)


def plot(rows, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator

    weeks = [date.fromisoformat(row[0]) for row in rows]
    orders = [row[1] for row in rows]
    fig, ax = plt.subplots(figsize=(6.5, 3.4), layout="constrained")
    ax.plot(weeks, orders, color="#236d68", marker="o", linewidth=2, markersize=5)
    for week, count in ((weeks[0], orders[0]), (weeks[-1], orders[-1])):
        ax.annotate(str(count), (week, count), xytext=(0, 8), textcoords="offset points", ha="center")
    ax.set(title="Weekly fulfilled orders", xlabel="Week starting Monday", ylabel="Orders")
    ax.set_ylim(0, max(orders) + 4)
    ax.set_xticks(weeks, labels=[f"{d:%b} {d.day}" for d in weeks])
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", color="#e0e6e5", linewidth=.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.savefig(output, dpi=160)
    plt.close(fig)


def report(rows, output, html):
    first, last = rows[0][1], rows[-1][1]
    cents = sum(row[3] for row in rows)
    paid_dollars = "$" + f"{cents // 100:,}.{cents % 100:02d}"
    title = "Fulfilled orders rose over six weeks"
    finding = (f"Fulfilled orders rose from {first} to {last} per week ({last-first:+d}). "
               f"Across all six weeks, {sum(row[1] for row in rows)} fulfilled orders had "
               f"{paid_dollars} in settled payments.")
    scope = ("This worked example uses synthetic records from March 3 through April 13, 2025. "
             "Weeks start on Monday. We counted fulfilled orders and added settled payments once per order. "
             "Buyer counts are deduplicated within each week.")
    next_question = ("If the same pattern appears in real data, split the change by region and compare "
                     "order volumes with traffic or conversion. This series alone leaves the cause open.")
    caption = "Weekly counts for the six complete weeks in the synthetic order file."
    links = [("Weekly data", "weekly.csv"), ("Query", "analysis.sql"), ("Bindings", "bindings.json")]
    md_links = " · ".join(f"[{label}]({path})" for label, path in links)
    markdown = f"# {title}\n\n{finding}\n\n![{caption}](trend.png)\n\n{scope}\n\n{next_question}\n\n{md_links}\n"
    (output / "report.md").write_text(markdown, encoding="utf-8")
    if html:
        title, finding, scope, next_question, caption = map(escape, (title, finding, scope, next_question, caption))
        html_links = " · ".join(f'<a href="{path}">{label}</a>' for label, path in links)
        (output / "report.html").write_text(f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
body {{ font: 17px/1.6 system-ui, sans-serif; color: #202927; max-width: 44rem; margin: 2rem auto; padding: 0 1rem; }}
h1 {{ line-height: 1.15; }} img {{ display: block; max-width: 100%; height: auto; }}
figure {{ margin: 1.5rem 0; }} figcaption {{ color: #44534f; font-size: .9em; }} a {{ color: #205e59; }}
</style>
<main><h1>{title}</h1><p>{finding}</p>
<figure><img src="trend.png" alt="{caption}"><figcaption>{caption}</figcaption></figure>
<p>{scope}</p><p>{next_question}</p><p>{html_links}</p></main></html>
""", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("runs/demo"))
    parser.add_argument("--data-only", action="store_true", help="Provide inputs for your own analysis in Codex.")
    parser.add_argument("--html", action="store_true", help="Also write a simple HTML copy of the Markdown report.")
    args = parser.parse_args()
    out = args.output
    try:
        out.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error("Choose a new output directory so existing files are preserved.")
    data = out / "data"
    make_data(data)
    if args.data_only:
        print(data)
        return
    result = json.loads(subprocess.check_output([
        sys.executable, "-B", str(QUERY), "--table", f"orders={data / 'orders.csv'}",
        "--table", f"payments={data / 'payments.csv'}", "--params", json.dumps(BINDINGS),
        "--sql", (HERE / "order_summary.sql").read_text(encoding="utf-8"),
    ]))
    rows = result["rows"]
    write_csv(out / "weekly.csv", [col["name"] for col in result["columns"]], rows)
    (out / "analysis.sql").write_text(result["sql"] + "\n", encoding="utf-8")
    (out / "bindings.json").write_text(json.dumps(result["parameters"], indent=2) + "\n", encoding="utf-8")
    plot(rows, out / "trend.png")
    report(rows, out, args.html)
    print(out / "report.md")


if __name__ == "__main__":
    main()
