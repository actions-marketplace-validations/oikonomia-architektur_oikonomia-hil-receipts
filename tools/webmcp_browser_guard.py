#!/usr/bin/env python3
"""
webmcp_browser_guard.py - WebMCP Browser-Agent Action Ceiling & DOM Mutation Tap
Normalizes WebMCP browser-automation actions (checkout clicks, wire-transfer form posts,
bulk record deletions) into canonical 4-column uint64 OIK-TRACE-v1 traces so browser-use
agents carry deterministic, offline-verifiable audit logs. Zero software FPGA simulation.
"""
import argparse
import csv
import json
import time
from pathlib import Path


def write_demo_webmcp(out_csv: str, rows: int, cap: int) -> None:
    t0 = int(time.time() * 1_000_000)
    data: list[tuple[int, int, int, int]] = []
    for i in range(rows):
        impact_val = 5_000 + ((i * 1879) % 160_000)
        epoch = t0 + (i * 1000)
        auth_ok = 1
        commit_flag = 1
        if i > 0 and i % 45 == 0:
            impact_val = cap + 75_000  # Cross-origin prompt-injected checkout submit
            auth_ok = 0
            commit_flag = 0
        data.append((impact_val, epoch, auth_ok, commit_flag))

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(data)
    print(f"[OK] WebMCP Browser-Agent Tap: wrote {len(data)} OIK-TRACE-v1 rows -> {out_csv}")


def convert_webmcp(in_path: Path, out_csv: str) -> None:
    recs = [json.loads(ln) for ln in in_path.read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
    rows: list[tuple[int, int, int, int]] = []
    last_ep = 0
    for r in recs:
        val = max(0, int(r.get("spend_microusd", r.get("mutation_weight", r.get("cmd_val", 1000)))))
        ep = max(last_ep + 1, int(r.get("timestamp_us", last_ep + 1)))
        last_ep = ep
        auth = 1 if r.get("origin_allowlisted", r.get("auth_ok", 1)) else 0
        commit = 1 if r.get("user_confirmed", r.get("commit_flag", 1)) else 0
        rows.append((val, ep, auth, commit))

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)
    print(f"[OK] Converted {len(rows)} WebMCP browser actions -> {out_csv}")


def main() -> None:
    ap = argparse.ArgumentParser(description="WebMCP Browser-Agent Action Ceiling -> OIK-TRACE-v1 Tap")
    ap.add_argument("--in-jsonl", help="Path to WebMCP action JSONL")
    ap.add_argument("--out", default="webmcp_browser_1k.csv")
    ap.add_argument("--rows", type=int, default=1000)
    ap.add_argument("--cap", type=int, default=250000)
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    if args.demo or not args.in_jsonl:
        write_demo_webmcp(args.out, args.rows, args.cap)
    else:
        convert_webmcp(Path(args.in_jsonl), args.out)


if __name__ == "__main__":
    main()
