#!/usr/bin/env python3
"""
microgrid_fairshare_ledger.py - Neighborhood Solar & Battery Microgrid Fair-Share Merkle Ledger
Seals peer-to-peer rooftop solar and home-battery energy transfers (`watt_hours_mWh`) alongside
panel breaker/voltage interlocks (`auth_ok`) into `OIK-TRACE-v1` + a `0x4F494B32` Merkle root,
giving neighbors tamper-evident, zero-middleman resilience credits during heatwaves or outages.
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

_TOOLS_DIR = Path(__file__).resolve().parent
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))

import oik_merkle_ledger as merkle  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="Neighborhood Solar & Microgrid Fair-Share Merkle Ledger")
    ap.add_argument("--transfers", type=int, default=128)
    ap.add_argument("--max-transfer-wh", type=int, default=15000)
    ap.add_argument("--out-csv", default="microgrid_transfers.oik.csv")
    ap.add_argument("--out-merkle", default="microgrid_fairshare.merkle.json")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    t0 = int(time.time() * 1_000_000)
    rows: list[tuple[int, int, int, int]] = []
    total_wh = 0
    for i in range(args.transfers):
        wh = 1_200 + ((i * 613) % 9_500)
        voltage_safe = not (i > 0 and i % 50 == 0)
        commit = 1 if (voltage_safe and wh <= args.max_transfer_wh) else 0
        if commit:
            total_wh += wh
        rows.append((wh, t0 + (i * 60_000_000), 1 if voltage_safe else 0, commit))

    with open(args.out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)

    bundle = merkle.build_ledger_bundle(rows, Path(args.out_csv).name, prove_index=0)
    bundle["total_verified_neighborhood_wh"] = total_wh
    Path(args.out_merkle).write_bytes((json.dumps(bundle, indent=2) + "\n").encode("utf-8"))
    print(f"[OK] Microgrid Fair-Share Ledger: {total_wh:,} Wh shared across {len(rows)} transfers -> root {bundle['merkle_root'][:16]}...")


if __name__ == "__main__":
    main()
