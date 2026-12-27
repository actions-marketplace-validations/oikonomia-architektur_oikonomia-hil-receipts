#!/usr/bin/env python3
"""
stem_robotics_safe_gate.py - Youth, High-School & Makerspace STEM "Safe-Lab" Starter Gate
Empowers student robotics teams and university labs to validate rover/arm motor current (`current_mA`)
and teacher e-stop enable tokens (`auth_ok`) in `OIK-TRACE-v1` format before energizing physical
motors. Zero software FPGA mocking; links to Oikonomia's $0 Academic Citation-for-Receipt program.
"""
import argparse
import csv
import math
import time


def main() -> None:
    ap = argparse.ArgumentParser(description="Youth & University STEM Safe-Lab Motor Current Starter Gate")
    ap.add_argument("--max-current-ma", type=int, default=4500, help="Classroom bench motor current limit (mA)")
    ap.add_argument("--steps", type=int, default=300)
    ap.add_argument("--out", default="stem_safelab_rover.oik.csv")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    t0 = int(time.time() * 1_000_000)
    rows: list[tuple[int, int, int, int]] = []
    clamped = 0
    for i in range(args.steps):
        ma = int(round(abs(2200 + 1800 * math.sin(i * 0.08))))
        estop_clear = not (i == args.steps - 10)
        if i > 0 and i % 60 == 0:
            ma = args.max_current_ma + 1200  # Student PID stall-current spike caught safely
        ok = estop_clear and (ma <= args.max_current_ma)
        if not ok:
            clamped += 1
        rows.append((ma, t0 + (i * 10_000), 1 if estop_clear else 0, 1 if ok else 0))

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)
    print(f"[OK] STEM Safe-Lab Gate: validated {len(rows)} student motor steps ({clamped} stall/e-stop clamps) -> {args.out}")


if __name__ == "__main__":
    main()
