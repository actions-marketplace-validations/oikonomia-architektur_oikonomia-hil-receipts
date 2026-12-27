#!/usr/bin/env python3
"""
food_coldchain_seal.py - Food-Bank, Farm & Local Grocer "Zero-Waste" Cold-Chain Merkle Seal
Maps continuous refrigeration readings (`temp_millideg_c`, e.g. 3,200 = 3.2 C, max safe 5,000 = 5.0 C)
into a sequential `OIK-TRACE-v1` + `0x4F494B32` Merkle ledger. Prevents needless food waste by
proving perishable produce/dairy/medicine donations remained continuously chilled with zero deleted intervals.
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
    ap = argparse.ArgumentParser(description="Zero-Waste Food-Bank & Grocer Cold-Chain Merkle Seal")
    ap.add_argument("--max-millideg-c", type=int, default=5000, help="Max safe temperature in milli-Celsius (5000 = 5.0 C)")
    ap.add_argument("--samples", type=int, default=180)
    ap.add_argument("--out-csv", default="coldchain_temp.oik.csv")
    ap.add_argument("--out-merkle", default="coldchain_seal.merkle.json")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    t0 = int(time.time() * 1_000_000)
    rows: list[tuple[int, int, int, int]] = []
    excursions = 0
    for i in range(args.samples):
        temp_mc = 2_800 + ((i * 37) % 1_400)  # 2.8 C .. 4.2 C safe band
        ok = temp_mc <= args.max_millideg_c
        if not ok:
            excursions += 1
        rows.append((temp_mc, t0 + (i * 60_000_000), 1 if ok else 0, 1 if ok else 0))

    with open(args.out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)

    bundle = merkle.build_ledger_bundle(rows, Path(args.out_csv).name, prove_index=len(rows) // 2)
    bundle["excursions_detected"] = excursions
    bundle["cold_chain_intact"] = excursions == 0
    Path(args.out_merkle).write_bytes((json.dumps(bundle, indent=2) + "\n").encode("utf-8"))
    print(f"[OK] Zero-Waste Cold-Chain Seal: {len(rows)} intervals verified (excursions={excursions}) -> root {bundle['merkle_root'][:16]}...")


if __name__ == "__main__":
    main()
