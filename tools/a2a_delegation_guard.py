#!/usr/bin/env python3
"""
a2a_delegation_guard.py - Agent-to-Agent (A2A) Sub-Task Budget & Infinite-Loop Breaker
Tracks cumulative cross-agent delegation spend (`spend_microusd`) and hop depth (`max_hops`).
Prevents recursive orchestrator->specialist A2A delegation storms by setting `auth_ok=0` and
`commit_flag=0` when hop depth or budget ceilings are exceeded. Zero software FPGA mocking.
"""
import argparse
import csv
import json
import time
from pathlib import Path

GATE_URL = "https://oikonomia-platform.com/silicon#oik-browser-gate"


def run_demo_a2a(out_csv: str, rows: int, max_hops: int, budget_cap: int) -> None:
    t0 = int(time.time() * 1_000_000)
    data: list[tuple[int, int, int, int]] = []
    halted_chains = 0
    for i in range(rows):
        hop = (i % (max_hops + 3)) + 1
        subtask_spend = 15_000 * hop
        epoch = t0 + (i * 250)
        hop_ok = hop <= max_hops
        spend_ok = subtask_spend <= budget_cap
        auth_ok = 1 if hop_ok else 0
        commit_flag = 1 if (hop_ok and spend_ok) else 0
        if commit_flag == 0:
            halted_chains += 1
        data.append((subtask_spend, epoch, auth_ok, commit_flag))

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(data)
    print(f"[OK] A2A Delegation Loop Breaker: {len(data)} tasks logged ({halted_chains} recursive loops clamped) -> {out_csv}")


def convert_a2a_jsonl(in_path: Path, out_csv: str, max_hops: int, budget_cap: int) -> None:
    recs = [json.loads(ln) for ln in in_path.read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
    rows: list[tuple[int, int, int, int]] = []
    last_ep = 0
    for r in recs:
        hop = int(r.get("hop_depth", 1))
        val = max(0, int(r.get("cumulative_spend_microusd", r.get("cmd_val", 10_000))))
        ep = max(last_ep + 1, int(r.get("timestamp_us", last_ep + 1)))
        last_ep = ep
        auth_ok = 1 if (hop <= max_hops and r.get("agent_card_verified", True)) else 0
        commit = 1 if (auth_ok == 1 and val <= budget_cap) else 0
        rows.append((val, ep, auth_ok, commit))

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)
    print(f"[OK] Converted {len(rows)} A2A delegation tasks -> {out_csv} | Gate: {GATE_URL}")


def main() -> None:
    ap = argparse.ArgumentParser(description="A2A Multi-Agent Sub-Task Budget & Hop-Depth Loop Breaker")
    ap.add_argument("--in-jsonl", help="Path to A2A task delegation JSONL")
    ap.add_argument("--max-hops", type=int, default=6, help="Maximum allowed A2A delegation hop depth")
    ap.add_argument("--cap", type=int, default=250000, help="Sub-task cumulative micro-USD cap")
    ap.add_argument("--rows", type=int, default=1000)
    ap.add_argument("--out", default="a2a_delegation_1k.csv")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    if args.demo or not args.in_jsonl:
        run_demo_a2a(args.out, args.rows, args.max_hops, args.cap)
    else:
        convert_a2a_jsonl(Path(args.in_jsonl), args.out, args.max_hops, args.cap)


if __name__ == "__main__":
    main()
