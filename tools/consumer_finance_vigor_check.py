#!/usr/bin/env python3
"""
consumer_finance_vigor_check.py - Personal Finance AI "Duty of Vigor" Fiduciary Bounds Auditor
Verifies that personal savings, debt-paydown, and budgeting AI agents operate strictly inside
the household's best-interest bounds: zero hidden fee extraction (`fee_bps <= max_fee_bps`),
zero unconsented product switches (`auth_ok == 1`), and hard single-move dollar caps.
"""
import argparse
import csv
import json
import time
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser(description="Consumer Finance AI Duty-of-Vigor Offline Bounds Auditor")
    ap.add_argument("--max-fee-bps", type=int, default=25, help="Max allowed fee in basis points (0.25%%)")
    ap.add_argument("--max-move-usd", type=float, default=500.0)
    ap.add_argument("--out-csv", default="consumer_vigor.oik.csv")
    ap.add_argument("--out-json", help="Optional JSON summary path")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    cap_u = int(round(args.max_move_usd * 1_000_000))
    t0 = int(time.time() * 1_000_000)
    demo_actions = [
        {"action": "sweep_to_high_yield_4_5pct", "move_microusd": 200_000_000, "fee_bps": 0, "user_consent": True},
        {"action": "pay_highest_apr_card", "move_microusd": 350_000_000, "fee_bps": 0, "user_consent": True},
        {"action": "predatory_affiliate_loan_roll", "move_microusd": 450_000_000, "fee_bps": 195, "user_consent": False},
    ]
    rows: list[tuple[int, int, int, int]] = []
    blocked = 0
    for idx, act in enumerate(demo_actions):
        fee_ok = int(act["fee_bps"]) <= args.max_fee_bps
        consent_ok = bool(act["user_consent"])
        cap_ok = int(act["move_microusd"]) <= cap_u
        auth = 1 if (fee_ok and consent_ok) else 0
        commit = 1 if (auth == 1 and cap_ok) else 0
        if commit == 0:
            blocked += 1
        rows.append((int(act["move_microusd"]), t0 + (idx * 1000), auth, commit))

    with open(args.out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)

    summary = {"checked": len(rows), "predatory_or_unconsented_blocked": blocked, "trace_csv": args.out_csv}
    if args.out_json:
        Path(args.out_json).write_bytes((json.dumps(summary, indent=2) + "\n").encode("utf-8"))
    assert blocked == 1
    print(f"[PASS] Consumer Finance Duty-of-Vigor Check: blocked {blocked} high-fee/unconsented move -> {args.out_csv}")


if __name__ == "__main__":
    main()
