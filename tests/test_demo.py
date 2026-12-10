"""Verify the example against an independent row-by-row calculation."""

from collections import Counter
import csv
from datetime import date, timedelta
from pathlib import Path
import subprocess
import sys


def test_demo_report_matches_source_and_preserves_existing_files(tmp_path):
    repo = Path(__file__).resolve().parents[1]
    out = tmp_path / "sample"
    cmd = [sys.executable, str(repo / "examples/demo.py"), "--output", str(out), "--html"]
    subprocess.run(cmd, capture_output=True, check=True)
    with (out / "data/payments.csv").open(newline="", encoding="utf-8") as file:
        paid = Counter()
        for row in csv.DictReader(file):
            if row["state"] == "settled":
                paid[row["order_id"]] += int(row["amount_cents"])
    with (out / "data/orders.csv").open(newline="", encoding="utf-8") as file:
        fulfilled = [r for r in csv.DictReader(file) if r["status"] == "fulfilled"]
    expected = []
    for i in range(6):
        start = date(2025, 3, 3) + timedelta(weeks=i)
        rows = [r for r in fulfilled if start <= date.fromisoformat(r["order_date"]) < start + timedelta(days=7)]
        expected.append([start.isoformat(), str(len(rows)), str(len({r["buyer_id"] for r in rows})),
                         str(sum(paid[r["order_id"]] for r in rows))])
    with (out / "weekly.csv").open(newline="", encoding="utf-8") as file:
        result = csv.reader(file)
        assert next(result) == ["week_start", "orders", "weekly_buyers", "paid_cents"]
        assert list(result) == expected

    md = (out / "report.md").read_text(encoding="utf-8")
    html = (out / "report.html").read_text(encoding="utf-8")
    for report in (md, html):
        assert f"{len(fulfilled)} fulfilled orders" in report
        assert "rose from 12 to 22" in report
        assert "$1,908.75" in report
        assert "trend.png" in report
    assert (out / "trend.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert "http:" not in html and "https:" not in html
    retry = subprocess.run(cmd, capture_output=True, check=False)
    assert retry.returncode != 0
    assert (out / "report.md").read_text(encoding="utf-8") == md
