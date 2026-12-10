"""A small SELECT subset shared by SQLGlot and DuckDB."""

import re

import sqlglot
from sqlglot import exp
from sqlglot.errors import ErrorLevel, SqlglotError
from sqlglot.optimizer.qualify import qualify
from sqlglot.optimizer.scope import Scope, traverse_scope

NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,62}", re.ASCII)
NODES = set("""
    Select CTE With Subquery From Table TableAlias Alias Column Identifier Join Where
    Group Having Order Ordered Limit Distinct Star Count Sum Avg Min Max Coalesce
    Nullif Paren EQ NEQ GT GTE LT LTE And Or Not Is In Null Boolean Add Sub Mul Div
    Cast DataType DataTypeParam Placeholder Literal Case If Window WindowSpec
    RowNumber Rank DenseRank Lag Lead Neg Between TimestampTrunc Extract Var Round
""".split())
CLAUSES = {
    exp.Select: {"expressions", "from_", "joins", "with_", "where", "group",
                 "having", "order", "limit", "distinct"},
    exp.Table: {"this", "alias"},
    exp.CTE: {"this", "alias"},
}
WINDOWS = {"Sum", "Count", "Min", "Max", "Avg", "RowNumber", "Rank", "DenseRank", "Lag", "Lead"}
DATE_PARTS = {"YEAR", "QUARTER", "MONTH", "WEEK", "DAY", "HOUR", "MINUTE", "SECOND"}
CAST_TYPES = re.compile(r"(?:BIGINT|DATE|TIMESTAMP|DOUBLE|BOOLEAN|VARCHAR|DECIMAL\([1-9][0-9]?, [0-9]{1,2}\))")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def parse_select(sql):
    statements = sqlglot.parse(sql, read="duckdb")
    check(len(statements) == 1 and type(statements[0]) is exp.Select,
          "Use exactly one SELECT statement.")
    tree = statements[0]
    for index, node in enumerate(tree.walk()):
        check(index < 512 and type(node).__name__ in NODES,
              "SQL uses syntax or a function outside the supported SELECT subset.")
        clauses = CLAUSES.get(type(node))
        check(clauses is None or all(k in clauses for k, v in node.args.items() if v),
              "SQL clause options are outside the supported subset.")

        if isinstance(node, exp.Identifier):
            check(0 < len(node.name) <= 128 and node.name.isprintable(),
                  "Identifiers must be short, printable names.")
        if isinstance(node, exp.Placeholder):
            check(NAME.fullmatch(node.name), "Use named parameters such as $start.")
        if isinstance(node, (exp.Table, exp.Column)):
            check(not node.args.get("db") and not node.args.get("catalog"),
                  "Use the supplied table names without a database or schema prefix.")
        if isinstance(node, exp.Table):
            check(isinstance(node.this, exp.Identifier), "Only supplied tables and CTEs may be queried.")
        if isinstance(node, exp.Join):
            check(node.side in {"", "LEFT", "RIGHT"} and node.kind in {"", "INNER", "OUTER"}
                  and not node.args.get("method") and node.args.get("on") is not None and not node.args.get("using"),
                  "Use a JOIN with an explicit ON condition.")
        if isinstance(node, exp.With):
            check(not node.args.get("recursive"), "Recursive CTEs are disabled.")
        if isinstance(node, exp.Star):
            check(isinstance(node.parent, exp.Count) and not any(node.args.values()),
                  "List the columns you need. COUNT(*) is supported.")
        if isinstance(node, exp.Literal):
            check(not node.is_string and re.fullmatch(r"[0-9]{1,12}(\.[0-9]{1,6})?", node.this),
                  "Bind text, dates and nontrivial numeric values as named parameters.")
        if isinstance(node, exp.DataType):
            check(CAST_TYPES.fullmatch(node.sql(dialect="duckdb")), "This CAST target is unsupported.")
        if isinstance(node, exp.Var):
            check(isinstance(node.parent, (exp.TimestampTrunc, exp.Extract)) and node.name.upper() in DATE_PARTS,
                  "Use a supported DATE_TRUNC or EXTRACT date part.")
        if isinstance(node, exp.Window):
            check(type(node.this).__name__ in WINDOWS and node.args.get("order") is not None
                  and node.args.get("alias") is None and str(node.args.get("over")).upper() == "OVER",
                  "Use a supported window function with ORDER BY inside OVER.")
        if isinstance(node, exp.WindowSpec):
            check(str(node.args.get("kind")).upper() == "ROWS" and not node.args.get("exclude"),
                  "Explicit window frames must use ROWS without EXCLUDE.")
    return tree


def checked_query(sql, schema):
    """Check names and render the same reviewed expression for DuckDB."""
    check(0 < len(sql.strip()) and len(sql) <= 8192, "SQL must contain at most 8,192 characters.")
    try:
        tree = parse_select(sql)
        sources = [
            source
            for scope in traverse_scope(tree)
            for _, source in scope.selected_sources.values()
            if not isinstance(source, Scope)
        ]
        check(sources and all(isinstance(source, exp.Table) and source.name.lower() in schema for source in sources),
              "Query must read the supplied tables.")
        qualify(tree.copy(), dialect="duckdb", schema=schema, infer_schema=False,
                validate_qualify_columns=True, allow_partial_qualification=False)
        canonical = tree.sql(dialect="duckdb", comments=False, unsupported_level=ErrorLevel.RAISE)
        roundtrip = parse_select(canonical)
        params = {node.name for node in tree.find_all(exp.Placeholder)}
        check(roundtrip.sql(dialect="duckdb", comments=False) == canonical
              and {node.name for node in roundtrip.find_all(exp.Placeholder)} == params,
              "Unable to round-trip the checked SQL.")
        return canonical, params
    except (SqlglotError, RecursionError) as exc:
        raise ValueError("SQL syntax or table/column resolution failed.") from exc
