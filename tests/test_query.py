"""Exercises the actual file reader, restricted SELECT and CLI boundary."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import duckdb
import pytest

import query


def arguments(path, sql=None, params=None, **overrides):
    values = dict(table=[f"orders={path}"], sql=sql, params=json.dumps(params or {}), csv_text=False)
    return argparse.Namespace(**(values | overrides))


@pytest.fixture
def orders(tmp_path):
    path = tmp_path / "orders.csv"
    path.write_text(
        "order_id,buyer,order_date,amount,status\n"
        "1,A,2025-03-03,10.10,fulfilled\n2,A,2025-03-09,20.05,fulfilled\n"
        "3,B,2025-03-10,99.99,fulfilled\n4,C,2025-03-06,50.10,cancelled\n"
        "5,,2025-03-08,4.40,fulfilled\n", encoding="utf-8",
    )
    return path


def test_window_count_dedup_decimal_and_source_integrity(orders):
    original = hashlib.sha256(orders.read_bytes()).hexdigest()
    sql = """
        SELECT DATE_TRUNC('week', order_date) AS week, COUNT(*) AS orders,
               COUNT(DISTINCT buyer) AS buyers, SUM(CAST(amount AS DECIMAL(12, 2))) AS total
        FROM orders WHERE status = $status AND order_date >= CAST($start AS DATE)
             AND order_date < CAST($end AS DATE) GROUP BY week
    """
    result = json.loads(query.execute(arguments(orders, sql, {
        "status": "fulfilled", "start": "2025-03-03", "end": "2025-03-10",
    })))
    assert result["rows"] == [["2025-03-03", 3, 1, "34.55"]]
    assert result["parameters"]["end"] == "2025-03-10"
    assert hashlib.sha256(orders.read_bytes()).hexdigest() == original


def test_preaggregation_left_join_and_window_with_parquet(orders, tmp_path):
    payments = tmp_path / "payments.parquet"
    with duckdb.connect() as db:
        db.execute("CREATE TABLE p (order_id INTEGER, cents INTEGER)")
        db.execute("INSERT INTO p VALUES (1, 200),(1, 800),(2, 100),(2, 1900)")
        db.execute("COPY p TO ? (FORMAT PARQUET)", [str(payments)])
    original = payments.read_bytes()
    sql = """
        WITH paid AS (
            SELECT order_id, SUM(cents) AS cents FROM payments GROUP BY order_id
        )
        SELECT o.order_id, COALESCE(p.cents, 0) AS cents,
               ROW_NUMBER() OVER (ORDER BY o.order_id) AS position
        FROM orders AS o LEFT JOIN paid AS p ON p.order_id = o.order_id
        WHERE o.order_id <= 3 ORDER BY position
    """
    spec = arguments(orders, sql, table=[f"orders={orders}", f"payments={payments}"])
    assert json.loads(query.execute(spec))["rows"] == [[1, 1000, 1], [2, 2000, 2], [3, 0, 3]]
    assert payments.read_bytes() == original


def test_inspection_without_source_rows_and_preserve_padded_ids(tmp_path):
    source = tmp_path / "data.csv"
    source.write_text("Customer Code,qty\n001,3\n1,3\n", encoding="utf-8")
    info = json.loads(query.execute(arguments(source, csv_text=True)))
    assert info == {"orders": {"rows": 2, "columns": [
        {"name": "Customer Code", "type": "VARCHAR"}, {"name": "qty", "type": "VARCHAR"},
    ]}}
    result = query.execute(arguments(source, 'SELECT COUNT(DISTINCT "Customer Code") AS buyers FROM orders',
                                     csv_text=True))
    assert json.loads(result)["rows"] == [[2]]


@pytest.mark.parametrize("statement", [
    "SELECT order_id FROM unknown",
    "SELECT unknown FROM orders",
    "SELECT * FROM orders",
    "SELECT order_id FROM main.orders",
    "SELECT order_id FROM orders; SELECT buyer FROM orders",
    "SELECT order_id FROM orders LIMIT 1; DELETE FROM orders",
    "DELETE FROM orders",
    "COPY orders TO 'sentinel.csv'",
    "SET enable_external_access=true",
    "SELECT order_id FROM read_csv($path)",
    "SELECT getenv($name) FROM orders",
    "SELECT * FROM duckdb_settings()",
    "SELECT order_id FROM orders CROSS JOIN orders AS again",
    "SELECT order_id FROM orders USING SAMPLE 1",
    "SELECT order_id FROM orders WHERE status = 'fulfilled'",
])
def test_unapproved_queries_fail_closed(orders, statement):
    with pytest.raises(ValueError):
        query.execute(arguments(orders, statement))


def test_named_bindings_are_exact_and_values_are_data(orders):
    sql = "SELECT COUNT(*) AS n FROM orders WHERE status = $value"
    text_value = "fulfilled' OR TRUE --"
    assert json.loads(query.execute(arguments(orders, sql, {"value": text_value})))["rows"] == [[0]]
    for params in ({}, {"val": "fulfilled"}, {"value": "fulfilled", "extra": True}):
        with pytest.raises(ValueError, match="exactly match"):
            query.execute(arguments(orders, sql, params))


def test_failed_input_is_explicit(tmp_path):
    source = tmp_path / "bad.csv"
    source.write_bytes(b"order_id,amount\n1,4\n2,3,EXTRA\n3,5\n")
    with pytest.raises(ValueError, match="Could not read table"):
        query.execute(arguments(source))
    with pytest.raises(ValueError, match="could not be resolved"):
        query.execute(arguments(tmp_path / "*.csv"))


@pytest.mark.parametrize("row", ["short", "long"])
def test_response_limits_fail_without_returning_partial_rows(tmp_path, row):
    source = tmp_path / "many.csv"
    values = ["x"] * (query.RESULT_ROWS + 1) if row == "short" else ["X" * (query.RESULT_BYTES + 100)]
    source.write_text("content\n" + "\n".join(values) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="row or byte limit"):
        query.execute(arguments(source, "SELECT content FROM orders"))


def test_cli_success_and_error_have_separate_streams(orders):
    cmd = [sys.executable, "-B", str(Path(query.__file__)), "--table", f"orders={orders}", "--sql"]
    okay = subprocess.run([*cmd, "SELECT COUNT(*) AS n FROM orders"], capture_output=True, check=True)
    assert json.loads(okay.stdout)["rows"] == [[5]]
    assert not okay.stderr
    wrong = subprocess.run([*cmd, "SELECT COUNT(*) AS n FROM external"], capture_output=True, check=False)
    assert wrong.returncode != 0 and not wrong.stdout and b"supplied tables" in wrong.stderr
