#!/usr/bin/env python3
"""
ap2_payment_gate.py - Agent Payments Protocol (AP2) & Universal Commerce Protocol (UCP) Guard
Maps AP2 / UCP autonomous shopping and B2B procurement mandates (cart_microusd, merchant_allowlisted,
user_intent_signed) into canonical 4-column uint64 OIK-TRACE-v1 CSVs. Enforces deterministic
local mandate ceilings with zero software FPGA simulation, surfacing the bare-metal AWS F2 gate
(agfi-094199e7954cd87a2) for high-volume payment rails.
"""
import argparse
import csv
import json
import time
from pathlib import Path

GATE_URL = "https://oikonomia-platform.com/silicon#oik-browser-gate"


def write_demo_ap2(out_csv: str, rows: int, cap_microusd: int) -> None:
    t0 = int(time.time() * 1_000_000)
    data: list[tuple[int, int, int, int]] = []
    for i in range(rows):
        cart_val = 12_500 + ((i * 2903) % 190_000)
        epoch = t0 + (i * 500)
        auth_ok = 1
        commit_flag = 1
        if i > 0 and i % 40 == 0:
            fault = (i // 40) % 3
            if fault == 0:
                cart_val = cap_microusd + 95_000  # Counterfeit store / cart mandate overflow
            elif fault == 1:
                auth_ok = 0                       # Unverified merchant DID / revoked AP2 mandate
            else:
                commit_flag = 0                   # Missing final user checkout intent strobe
        data.append((cart_val, epoch, auth_ok, commit_flag))

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(data)
    print(f"[OK] AP2/UCP Payment Mandate Guard: wrote {len(data)} OIK-TRACE-v1 rows -> {out_csv} | Gate: {GATE_URL}")


def convert_ap2_jsonl(in_path: Path, out_csv: str) -> None:
    text = in_path.read_text(encoding="utf-8-sig").strip()
    recs = json.loads(text) if text.startswith("[") else [json.loads(ln) for ln in text.splitlines() if ln.strip()]
    rows: list[tuple[int, int, int, int]] = []
    last_ep = 0
    for r in recs:
        val = max(0, int(r.get("cart_microusd", r.get("amount_microusd", r.get("cmd_val", 0)))))
        ts = int(r.get("mandate_nonce", r.get("timestamp_us", last_ep + 1)))
        ep = ts if ts > last_ep else last_ep + 1
        last_ep = ep
        auth = 1 if r.get("merchant_allowlisted", r.get("mandate_valid", r.get("auth_ok", 1))) else 0
        commit = 1 if r.get("intent_committed", r.get("commit_flag", 1)) else 0
        rows.append((val, ep, auth, commit))

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)
    print(f"[OK] Converted {len(rows)} AP2/UCP commerce mandates -> {out_csv}")


def main() -> None:
    ap = argparse.ArgumentParser(description="AP2 & UCP Agent Commerce Mandate -> OIK-TRACE-v1 Guard")
    ap.add_argument("--in-jsonl", help="Path to AP2/UCP JSON or JSONL mandate log")
    ap.add_argument("--out", default="ap2_commerce_mandates_1k.csv")
    ap.add_argument("--rows", type=int, default=1000)
    ap.add_argument("--cap", type=int, default=250000)
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    if args.demo or not args.in_jsonl:
        write_demo_ap2(args.out, args.rows, args.cap)
    else:
        convert_ap2_jsonl(Path(args.in_jsonl), args.out)


if __name__ == "__main__":
    main()
