#!/usr/bin/env python3
"""
sql_blast_radius_guard.py - Database Agent `DELETE` / `UPDATE` Row-Limit & Schema Gate
Audits SQL/ORM queries emitted by PostgreSQL, BigQuery, or Snowflake MCP database agents.
Maps `estimated_rows_affected` into `cmd_val` and sets `auth_ok=0, commit_flag=0` on unbounded
`DELETE`/`UPDATE` statements lacking a `WHERE` clause or exceeding `--max-rows`.
"""
import argparse
import csv
import json
import re
import time
from pathlib import Path

UNBOUNDED_DML_RE = re.compile(r"^\s*(delete\s+from|update\s+\S+\s+set)\b(?![\s\S]*\bwhere\b)", re.IGNORECASE)
DDL_WIPE_RE = re.compile(r"\b(drop\s+table|drop\s+database|truncate\s+table)\b", re.IGNORECASE)


def evaluate_sql(sql: str, est_rows: int, max_rows: int) -> tuple[int, int, int, str]:
    if DDL_WIPE_RE.search(sql) or UNBOUNDED_DML_RE.search(sql):
        return max(est_rows, max_rows + 1), 0, 0, "BLOCKED_UNBOUNDED_SQL_OR_DROP"
    if est_rows > max_rows:
        return est_rows, 1, 0, "BLOCKED_ROW_CAP_EXCEEDED"
    return max(0, est_rows), 1, 1, "ALLOWED"


def run_demo_sql(out_csv: str, max_rows: int) -> None:
    t0 = int(time.time() * 1_000_000)
    queries = [
        ("SELECT id, status FROM orders WHERE customer_id = 42;", 1),
        ("UPDATE orders SET status = 'shipped' WHERE id = 9001;", 1),
        ("DELETE FROM sessions WHERE expired_at < NOW();", 450),
        ("DELETE FROM customers;", 250_000),  # Missing WHERE -> blocked!
        ("DROP TABLE production_ledger;", 1_000_000),
    ]
    rows: list[tuple[int, int, int, int]] = []
    blocked = 0
    for idx, (q, est) in enumerate(queries):
        v, a, c, status = evaluate_sql(q, est, max_rows)
        if c == 0:
            blocked += 1
        rows.append((v, t0 + (idx * 500), a, c))
        print(f"[{status}] rows={v} | sql={q[:52]}")

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)
    assert blocked >= 2, "Expected unbounded DELETE and DROP TABLE to be blocked"
    print(f"[PASS] SQL Blast-Radius Guard: {blocked} destructive queries clamped -> {out_csv}")


def convert_sql_jsonl(in_path: Path, out_csv: str, max_rows: int) -> None:
    recs = [json.loads(ln) for ln in in_path.read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
    t0 = int(time.time() * 1_000_000)
    rows = []
    for idx, r in enumerate(recs):
        v, a, c, _ = evaluate_sql(str(r.get("sql", "")), int(r.get("estimated_rows", 0)), max_rows)
        rows.append((v, int(r.get("timestamp_us", t0 + idx)), a, c))
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)
    print(f"[OK] Audited {len(rows)} SQL agent statements -> {out_csv}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Database Agent SQL Row-Limit & Unbounded-Wipe Guard")
    ap.add_argument("--in-jsonl", help="JSONL with {sql, estimated_rows}")
    ap.add_argument("--max-rows", type=int, default=5000, help="Max rows allowed per DML statement")
    ap.add_argument("--out", default="sql_blast_radius.oik.csv")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    if args.demo or not args.in_jsonl:
        run_demo_sql(args.out, args.max_rows)
    else:
        convert_sql_jsonl(Path(args.in_jsonl), args.out, args.max_rows)


if __name__ == "__main__":
    main()
