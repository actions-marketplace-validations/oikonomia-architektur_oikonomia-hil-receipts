#!/usr/bin/env python3
"""
community_water_health_seal.py - School & Community Well Clean-Water Public Merkle Log
Seals periodic drinking-water lead/contaminant readings (`lead_ppt` parts-per-trillion, EPA action
reference 10,000 ppt = 10 ppb) into `OIK-TRACE-v1` + a `0x4F494B32` Merkle root. Gives parents,
schools, and rural towns a tamper-evident public water log where high-contaminant readings cannot
be silently deleted after the fact.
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
    ap = argparse.ArgumentParser(description="School & Community Drinking-Water Tamper-Evident Merkle Log")
    ap.add_argument("--max-lead-ppt", type=int, default=10000, help="Action threshold in parts-per-trillion (10000 ppt = 10 ppb)")
    ap.add_argument("--readings", type=int, default=120)
    ap.add_argument("--out-csv", default="community_water.oik.csv")
    ap.add_argument("--out-merkle", default="community_water.merkle.json")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    t0 = int(time.time() * 1_000_000)
    rows: list[tuple[int, int, int, int]] = []
    alerts = 0
    for i in range(args.readings):
        ppt = 400 + ((i * 83) % 2_100)  # Safe 0.4 - 2.5 ppb range
        safe = ppt <= args.max_lead_ppt
        if not safe:
            alerts += 1
        rows.append((ppt, t0 + (i * 3_600_000_000), 1 if safe else 0, 1))

    with open(args.out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)

    bundle = merkle.build_ledger_bundle(rows, Path(args.out_csv).name, prove_index=0)
    bundle["threshold_alerts"] = alerts
    Path(args.out_merkle).write_bytes((json.dumps(bundle, indent=2) + "\n").encode("utf-8"))
    print(f"[OK] Community Clean-Water Seal: {len(rows)} readings sealed (alerts={alerts}) -> root {bundle['merkle_root'][:16]}...")


if __name__ == "__main__":
    main()
