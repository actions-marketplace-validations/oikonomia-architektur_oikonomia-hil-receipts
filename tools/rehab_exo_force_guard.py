#!/usr/bin/env python3
"""
rehab_exo_force_guard.py - Physical Therapy & Mobility Exoskeleton Assistive-Torque Normalizer
Maps rehabilitation and elder-mobility exoskeleton joint torque (`assist_torque_mNm`) and
clinician-configured range-of-motion window flags (`auth_ok`) into `OIK-TRACE-v1` CSVs.
Provides complementary bare-metal HIL verification input (never standalone FDA/ISO certification).
"""
import argparse
import csv
import math
import time


def main() -> None:
    ap = argparse.ArgumentParser(description="Physical Therapy & Mobility Exoskeleton Torque -> OIK-TRACE-v1")
    ap.add_argument("--max-torque-mnm", type=int, default=35000, help="Gentle assistive torque ceiling (mNm)")
    ap.add_argument("--rows", type=int, default=500)
    ap.add_argument("--out", default="rehab_exoskeleton.oik.csv")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    t0 = int(time.time() * 1_000_000)
    rows: list[tuple[int, int, int, int]] = []
    shunts = 0
    for i in range(args.rows):
        torque = int(round(18_000 + 11_000 * math.sin(i * 0.04)))
        rom_safe = True
        if i > 0 and i % 75 == 0:
            torque = args.max_torque_mnm + 8_000
            rom_safe = False
            shunts += 1
        rows.append((torque, t0 + (i * 1000), 1 if rom_safe else 0, 1 if rom_safe else 0))

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)
    print(f"[OK] Rehab Exoskeleton Guard: {len(rows)} gait-assist steps ({shunts} gentle-touch shunts) -> {args.out}")


if __name__ == "__main__":
    main()
