#!/usr/bin/env python3
"""Lint a SQL DDL file (CREATE TABLE, CREATE INDEX, ALTER TABLE ... ADD) for data model rules.

Usage:
    python check_ddl.py schema.sql

Rules: primary key on every table, foreign keys covered by an index, required-looking
columns not nullable (id, created_at, updated_at are FAIL; name, email, status and
similar are WARN), created_at and updated_at on every table, snake_case names,
no float money columns, timestamps with time zone, ON DELETE stated on foreign keys.

Each rule prints OK, WARN or FAIL with the offending items. Score: OK counts 1,
WARN counts 0.5, FAIL counts 0, over all rules. Exit code is always 0.
"""
import argparse
import re

REQUIRED_NAMES = {"id", "created_at", "updated_at"}
REQUIRED_LIKE = {"name", "email", "title", "status", "slug", "currency", "code", "amount_minor"}
MONEY_NAME = re.compile(r"(amount|price|total|cost|fee|balance)(_|$)", re.I)
FLOAT_TYPES = re.compile(r"^(float|float4|float8|real|double|double precision)\b", re.I)
SNAKE = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$")
CONSTRAINT_WORDS = re.compile(
    r"\b(NOT\s+NULL|NULL|PRIMARY\s+KEY|UNIQUE|REFERENCES|DEFAULT|CHECK|CONSTRAINT|GENERATED|COLLATE)\b", re.I)
TABLE_CONSTRAINT = re.compile(r"^(CONSTRAINT\s+\S+\s+)?(PRIMARY\s+KEY|UNIQUE|FOREIGN\s+KEY|CHECK|EXCLUDE)\b", re.I)


def strip_comments(sql):
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    return re.sub(r"--[^\n]*", " ", sql)


def split_top(text, sep=","):
    parts, depth, cur = [], 0, ""
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == sep and depth == 0:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return parts


def bare(name):
    name = name.strip().strip('"`[]')
    return name.split(".")[-1]


def cols_of(group):
    return [bare(re.split(r"\s+", c.strip())[0]) for c in split_top(group) if c.strip()]


def new_table():
    return {"columns": {}, "pk": [], "indexes": [], "fks": []}


def add_table_constraint(table, item):
    m = re.search(r"PRIMARY\s+KEY\s*\(([^)]*)\)", item, re.I)
    if m:
        table["pk"] = cols_of(m.group(1))
        table["indexes"].append(table["pk"])
    m = re.search(r"UNIQUE\s*\(([^)]*)\)", item, re.I)
    if m:
        table["indexes"].append(cols_of(m.group(1)))
    m = re.search(r"FOREIGN\s+KEY\s*\(([^)]*)\)\s*REFERENCES\s+([\w.\"`]+)", item, re.I)
    if m:
        on_delete = re.search(r"ON\s+DELETE\s+(CASCADE|SET\s+NULL|SET\s+DEFAULT|RESTRICT|NO\s+ACTION)", item, re.I)
        table["fks"].append({"cols": cols_of(m.group(1)), "ref": bare(m.group(2)),
                             "on_delete": bool(on_delete)})


def parse_column(table, item):
    name_m = re.match(r'^([\w"`\[\]]+)\s*(.*)$', item, re.S)
    if not name_m:
        return
    name = bare(name_m.group(1))
    rest = name_m.group(2)
    type_m = CONSTRAINT_WORDS.search(rest)
    col_type = (rest[:type_m.start()] if type_m else rest).strip()
    nullable = not (re.search(r"\bNOT\s+NULL\b", rest, re.I) or re.search(r"\bPRIMARY\s+KEY\b", rest, re.I))
    table["columns"][name] = {"type": col_type, "nullable": nullable}
    if re.search(r"\bPRIMARY\s+KEY\b", rest, re.I):
        table["pk"] = [name]
        table["indexes"].append([name])
    if re.search(r"\bUNIQUE\b", rest, re.I):
        table["indexes"].append([name])
    ref = re.search(r"REFERENCES\s+([\w.\"`]+)", rest, re.I)
    if ref:
        on_delete = re.search(r"ON\s+DELETE\s+(CASCADE|SET\s+NULL|SET\s+DEFAULT|RESTRICT|NO\s+ACTION)", rest, re.I)
        table["fks"].append({"cols": [name], "ref": bare(ref.group(1)), "on_delete": bool(on_delete)})


def parse(sql):
    tables = {}
    for stmt in strip_comments(sql).split(";"):
        s = " ".join(stmt.split())
        if not s:
            continue
        m = re.match(r"^CREATE\s+(?:TEMP(?:ORARY)?\s+|UNLOGGED\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w.\"`]+)\s*\((.*)\)\s*(\S.*)?$",
                     s, re.I)
        if m:
            name = bare(m.group(1))
            table = tables.setdefault(name, new_table())
            for item in split_top(m.group(2)):
                if TABLE_CONSTRAINT.match(item):
                    add_table_constraint(table, item)
                else:
                    parse_column(table, item)
            continue
        m = re.match(r"^CREATE\s+(?:UNIQUE\s+)?INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?(?:[\w\"`.]+\s+)?ON\s+(?:ONLY\s+)?"
                     r"([\w.\"`]+)\s*(?:USING\s+\w+\s*)?\((.*?)\)\s*(WHERE.*)?$", s, re.I)
        if m:
            name = bare(m.group(1))
            tables.setdefault(name, new_table())["indexes"].append(cols_of(m.group(2)))
            continue
        m = re.match(r"^ALTER\s+TABLE\s+(?:ONLY\s+)?(?:IF\s+EXISTS\s+)?([\w.\"`]+)\s+ADD\s+(.*)$", s, re.I)
        if m:
            table = tables.setdefault(bare(m.group(1)), new_table())
            add_table_constraint(table, m.group(2))
    return tables


def snake_names(tables):
    bad_tables = [t for t in tables if not SNAKE.match(t)]
    bad_cols = [f"{t}.{c}" for t, tb in tables.items() for c in tb["columns"] if not SNAKE.match(c)]
    return bad_tables, bad_cols


def rule_primary_keys(tables):
    bad = [t for t, tb in tables.items() if not tb["pk"]]
    if bad:
        return "FAIL", f"primary key: tables without one: {', '.join(sorted(bad))}"
    return "OK", f"primary key: all {len(tables)} tables have one"


def covered(fk_cols, indexes):
    # Unquoted SQL identifiers are case-insensitive, so compare lowercased.
    first = fk_cols[0].lower()
    return any(idx and idx[0].lower() == first for idx in indexes)


def rule_fk_indexes(tables):
    bad = []
    for t, tb in tables.items():
        for fk in tb["fks"]:
            if not covered(fk["cols"], tb["indexes"]):
                bad.append(f"{t}.{fk['cols'][0]}")
    if bad:
        return "FAIL", f"foreign keys without a leading index: {', '.join(sorted(set(bad)))}"
    fk_total = sum(len(tb["fks"]) for tb in tables.values())
    return "OK", f"foreign keys: all {fk_total} covered by an index"


def rule_required_nullable(tables):
    hard, soft = [], []
    for t, tb in tables.items():
        for c, info in tb["columns"].items():
            if not info["nullable"]:
                continue
            if c in REQUIRED_NAMES:
                hard.append(f"{t}.{c}")
            elif c in REQUIRED_LIKE:
                soft.append(f"{t}.{c}")
    if hard:
        return "FAIL", f"required columns nullable: {', '.join(sorted(hard))}"
    if soft:
        return "WARN", f"required-looking columns nullable, confirm they are optional: {', '.join(sorted(soft))}"
    return "OK", "required-looking columns are NOT NULL"


def rule_timestamps(tables):
    bad = []
    for t, tb in tables.items():
        for c in ("created_at", "updated_at"):
            if c not in tb["columns"]:
                bad.append(f"{t} lacks {c}")
    if bad:
        return "WARN", f"timestamps: {'; '.join(sorted(bad))}"
    return "OK", "timestamps: created_at and updated_at on every table"


def rule_table_naming(tables):
    bad_tables, _ = snake_names(tables)
    plural = [t for t in tables if t.endswith("s") and not t.endswith(("ss", "us", "is"))]
    singular = [t for t in tables if t not in plural]
    notes = []
    if bad_tables:
        notes.append(f"not snake_case: {', '.join(sorted(bad_tables))}")
    if plural and singular:
        notes.append(f"mixed plural and singular names, e.g. {singular[0]} and {plural[0]}")
    if notes:
        return "WARN", "table naming: " + "; ".join(notes)
    return "OK", "table naming: snake_case and one plural style"


def rule_column_naming(tables):
    _, bad_cols = snake_names(tables)
    if bad_cols:
        return "WARN", f"column naming: not snake_case: {', '.join(sorted(bad_cols)[:8])}"
    return "OK", "column naming: snake_case throughout"


def rule_money_float(tables):
    bad = [f"{t}.{c}" for t, tb in tables.items() for c, i in tb["columns"].items()
           if MONEY_NAME.search(c) and FLOAT_TYPES.match(i["type"])]
    if bad:
        return "FAIL", f"money as float: {', '.join(sorted(bad))}, use integer minor units"
    return "OK", "money: no float columns named as amounts"


def rule_timestamp_tz(tables):
    bad = []
    for t, tb in tables.items():
        for c, i in tb["columns"].items():
            typ = i["type"].lower()
            if c.endswith("_at") and typ.startswith("timestamp") and "time zone" not in typ and "timestamptz" not in typ:
                bad.append(f"{t}.{c}")
    if bad:
        return "WARN", f"timestamps without time zone: {', '.join(sorted(bad))}"
    return "OK", "timestamps: every *_at column carries a time zone"


def rule_fk_on_delete(tables):
    bad = [f"{t}.{fk['cols'][0]}" for t, tb in tables.items() for fk in tb["fks"] if not fk["on_delete"]]
    if bad:
        return "WARN", f"foreign keys without ON DELETE: {', '.join(sorted(set(bad)))}"
    return "OK", "foreign keys: ON DELETE stated on every one"


RULES = [rule_primary_keys, rule_fk_indexes, rule_required_nullable, rule_timestamps, rule_table_naming,
         rule_column_naming, rule_money_float, rule_timestamp_tz, rule_fk_on_delete]


def score(res):
    total = len(res)
    ok = sum(1 for s, _ in res if s == "OK")
    warn = sum(1 for s, _ in res if s == "WARN")
    return round(100 * (ok + 0.5 * warn) / total) if total else 0


def main():
    ap = argparse.ArgumentParser(description="Lint a SQL DDL file for data model rules.")
    ap.add_argument("ddl", help="path to the .sql file")
    args = ap.parse_args()
    try:
        with open(args.ddl, encoding="utf-8") as fh:
            sql = fh.read()
    except OSError as exc:
        print(f"Could not read {args.ddl}: {exc}")
        print("Score: 0/100")
        return 0

    tables = parse(sql)
    print(f"DDL lint: {args.ddl}, {len(tables)} tables found")
    if not tables:
        print("[FAIL] no CREATE TABLE statements found")
        print("Score: 0/100")
        return 0
    print()
    res = [rule(tables) for rule in RULES]
    for status, msg in res:
        print(f"[{status:<4}] {msg}")
    ok = sum(1 for s, _ in res if s == "OK")
    warn = sum(1 for s, _ in res if s == "WARN")
    fail = sum(1 for s, _ in res if s == "FAIL")
    print()
    print(f"OK {ok}  WARN {warn}  FAIL {fail}  of {len(res)} rules")
    print(f"Score: {score(res)}/100")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
