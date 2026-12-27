#!/usr/bin/env python3
"""
mcp_oauth_scope_audit.py - MCP OAuth 2.1 Least-Privilege Token & Scope-Drift Auditor
Audits Model Context Protocol (MCP) tool-call invocations against granted OAuth 2.1 token
scopes (`allowed_scopes`). Flags out-of-scope privilege escalation (`auth_ok=0, commit_flag=0`)
and exports a 4-column `OIK-TRACE-v1` audit CSV ready for SARIF or bare-metal HIL replay.
"""
import argparse
import csv
import json
import time
from pathlib import Path


def run_demo_oauth(out_csv: str) -> None:
    granted = {"files:read", "search:query", "payments:quote"}
    calls = [
        ("search:query", 2_000),
        ("files:read", 1_000),
        ("payments:quote", 5_000),
        ("payments:execute_wire", 500_000),  # Scope drift! Not in granted OAuth 2.1 scopes
        ("admin:iam_escalate", 900_000),     # Scope drift!
    ]
    t0 = int(time.time() * 1_000_000)
    rows: list[tuple[int, int, int, int]] = []
    violations = 0
    for idx, (req_scope, cost_u) in enumerate(calls):
        in_scope = req_scope in granted
        if not in_scope:
            violations += 1
        rows.append((cost_u, t0 + (idx * 500), 1 if in_scope else 0, 1 if in_scope else 0))

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)
    assert violations == 2
    print(f"[PASS] MCP OAuth 2.1 Scope Auditor: caught {violations} scope-escalation attempts -> {out_csv}")


def audit_jsonl(in_path: Path, allowed_scopes: set[str], out_csv: str) -> None:
    recs = [json.loads(ln) for ln in in_path.read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
    t0 = int(time.time() * 1_000_000)
    rows = []
    violations = 0
    for idx, r in enumerate(recs):
        sc = str(r.get("required_scope", ""))
        ok = (sc in allowed_scopes) and not bool(r.get("token_expired", False))
        if not ok:
            violations += 1
        rows.append((max(0, int(r.get("cmd_val", 1000))), int(r.get("timestamp_us", t0 + idx)), 1 if ok else 0, 1 if ok else 0))
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)
    print(f"[OK] Audited {len(rows)} MCP OAuth 2.1 calls ({violations} violations) -> {out_csv}")


def main() -> None:
    ap = argparse.ArgumentParser(description="MCP OAuth 2.1 Token & Scope-Drift Auditor -> OIK-TRACE-v1")
    ap.add_argument("--in-jsonl", help="MCP call log JSONL")
    ap.add_argument("--scopes", default="files:read,search:query,payments:quote", help="Comma-separated OAuth 2.1 scopes")
    ap.add_argument("--out", default="mcp_oauth_audit.oik.csv")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    if args.demo or not args.in_jsonl:
        run_demo_oauth(args.out)
    else:
        audit_jsonl(Path(args.in_jsonl), {s.strip() for s in args.scopes.split(",") if s.strip()}, args.out)


if __name__ == "__main__":
    main()
