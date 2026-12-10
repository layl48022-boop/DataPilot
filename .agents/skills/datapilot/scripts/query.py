"""Inspect explicitly supplied files or run a checked, bounded DuckDB SELECT."""

import argparse
import datetime as dt
import decimal
import json
import math
from pathlib import Path
import subprocess
import sys

import duckdb

from checked_sql import NAME, check, checked_query

RESULT_BYTES = 256_000
RESULT_ROWS = 1_000
TIMEOUT_SECONDS = 30


def load_inputs(items):
    tables = {}
    for item in items:
        name, separator, filename = item.partition("=")
        check(separator and NAME.fullmatch(name) and name.islower() and name not in tables,
              "Provide each input once as --table lowercase_name=path.")
        try:
            path = Path(filename).resolve(strict=True)
        except (OSError, RuntimeError) as exc:
            raise ValueError("An input file could not be resolved.") from exc
        check(path.is_file() and path.suffix.lower() in {".csv", ".parquet"}
              and not path.drive.startswith("\\\\") and not any(c in str(path) for c in "*?[]"),
              "Use an explicit local CSV or Parquet file, without wildcards.")
        tables[name] = path.as_posix()
    check(0 < len(tables) <= 16, "Supply between 1 and 16 local files.")
    return tables


def json_value(value):
    if isinstance(value, (dt.date, dt.datetime, dt.time)):
        return value.isoformat()
    if isinstance(value, decimal.Decimal) and value.is_finite():
        return str(value)
    raise TypeError("Result includes a value that cannot be exported as a scalar.")


def encode(value):
    return json.dumps(value, ensure_ascii=False, default=json_value,
                      allow_nan=False, separators=(",", ":"))


def columns_from(cursor):
    return [{"name": column[0], "type": str(column[1])} for column in cursor.description]


def inspect(db, schema):
    return {
        table: {
            "rows": db.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0],
            "columns": [{"name": name, "type": kind} for name, kind in columns.items()],
        }
        for table, columns in schema.items()
    }


def select(db, schema, sql, params):
    canonical, names = checked_query(sql, schema)
    check(names == params.keys(), "Named bindings must exactly match the SQL parameters.")
    for statement in (sql, canonical):
        parsed = db.extract_statements(statement)
        check(len(parsed) == 1 and parsed[0].type == duckdb.StatementType.SELECT
              and parsed[0].named_parameters == names,
              "DuckDB and the SQL checker disagree on the statement or bindings.")
    cursor = db.execute(canonical, params)
    columns = columns_from(cursor)
    check(1 <= len(columns) <= 32, "Select between 1 and 32 result columns.")
    check(len({column["name"].lower() for column in columns}) == len(columns),
          "Use distinct result column names.")
    rows = []
    result = {"sql": canonical, "parameters": params, "columns": columns, "rows": rows}
    size = len(encode(result).encode("utf-8"))
    while (row := cursor.fetchone()) is not None:
        size += len(encode(row).encode("utf-8")) + 1
        check(len(rows) < RESULT_ROWS and size <= RESULT_BYTES,
              "Result exceeds the row or byte limit. Aggregate or narrow the result.")
        rows.append(row)
    return result


def execute(args):
    inputs = load_inputs(args.table)
    params = json.loads(args.params)
    check(isinstance(params, dict) and len(params) <= 32, "Parameters must be a small JSON object.")
    for key, value in params.items():
        check(NAME.fullmatch(key) and (value is None or type(value) in (str, int, float, bool))
              and len(str(value)) <= 1024 and (type(value) is not float or math.isfinite(value)),
              "Each parameter must be a bounded JSON scalar.")
    check(args.sql is not None or not params, "Bindings require a SQL query.")

    settings = {
        "threads": 1, "memory_limit": "256MB", "temp_directory": "",
        "max_temp_directory_size": "0MB", "autoload_known_extensions": False,
        "autoinstall_known_extensions": False, "allow_community_extensions": False,
        "allow_unsigned_extensions": False, "python_enable_replacements": False,
        "allow_persistent_secrets": False,
    }
    with duckdb.connect(":memory:", config=settings) as db:
        schema = {}
        for table, path in inputs.items():
            # The only commands allowed to open files are fixed readers with bound local paths.
            if path.lower().endswith(".csv"):
                reader = "read_csv(?, delim=',', header=true, skip=0, strict_mode=true, sample_size=-1, all_varchar=?)"
                bindings = [path, args.csv_text]
            else:
                reader = "read_parquet(?)"
                bindings = [path]
            try:
                db.execute(f'CREATE TABLE "{table}" AS SELECT * FROM {reader}', bindings)
            except duckdb.OutOfMemoryException:
                raise
            except duckdb.Error as exc:
                raise ValueError(f"Could not read table {table} with the configured CSV/Parquet reader.") from exc
            fields = columns_from(db.execute(f'SELECT * FROM "{table}" LIMIT 0'))
            schema[table] = {field["name"]: field["type"] for field in fields}
        db.execute("SET enable_external_access = false")
        db.execute("SET lock_configuration = true")
        result = inspect(db, schema) if args.sql is None else select(db, schema, args.sql, params)
        output = encode(result).encode("utf-8")
        check(len(output) <= RESULT_BYTES, "Result exceeds the output byte limit.")
        return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", action="append", required=True, metavar="NAME=LOCAL_FILE")
    parser.add_argument("--sql", help="One checked SELECT. Omit to list tables, columns and row counts.")
    parser.add_argument("--params", default="{}", help="Named bindings as a JSON object.")
    parser.add_argument("--csv-text", action="store_true", help="Preserve CSV fields as text, e.g. padded IDs.")
    if sys.argv[1:2] == ["--worker"]:
        try:
            output = execute(parser.parse_args(sys.argv[2:]))
        except duckdb.OutOfMemoryException:
            parser.exit(2, "DataPilot: DuckDB memory budget exceeded. Use a smaller extract.\n")
        except duckdb.Error:
            parser.exit(2, "DataPilot: DuckDB could not execute the checked SELECT. Review its types or expressions.\n")
        except (TypeError, ValueError) as exc:
            parser.exit(2, f"DataPilot: {exc}\n")
        sys.stdout.buffer.write(output + b"\n")
        return 0

    parser.parse_args()
    command = [sys.executable, "-B", __file__, "--worker", *sys.argv[1:]]
    try:
        child = subprocess.run(command, capture_output=True, timeout=TIMEOUT_SECONDS, check=False)
    except subprocess.TimeoutExpired:
        parser.exit(2, "DataPilot: Single-query time limit exceeded. Use a smaller extract.\n")
    sys.stdout.buffer.write(child.stdout)
    sys.stderr.buffer.write(child.stderr)
    return child.returncode


if __name__ == "__main__":
    raise SystemExit(main())
