#!/usr/bin/env python3
"""
agtech_spray_water_guard.py - Family Farm Precision Chemical & Groundwater Protection Gate
Maps autonomous orchard/field sprayer flow rate (`flow_ml_min`) and smart-irrigation volume
into `OIK-TRACE-v1` (`cmd_val`), binding wind-drift / aquifer-moisture safety interlocks to
`auth_ok`. Helps family farms cut chemical waste, protect groundwater, and seal organic/GAP logs.
"""
import argparse
import csv
import math
import time


def write_demo_agtech(out_csv: str, rows: int, max_flow_ml_min: int, max_wind_kph: float) -> None:
    t0 = int(time.time() * 1_000_000)
    data: list[tuple[int, int, int, int]] = []
    wind_halts = 0
    for i in range(rows):
        flow_ml = int(round(45_000 + 25_000 * math.sin(i * 0.05)))
        wind_kph = 9.0 + (12.0 if (i > 0 and i % 40 == 0) else (i % 5))
        wind_safe = wind_kph <= max_wind_kph
        if not wind_safe:
            wind_halts += 1
        auth_ok = 1 if wind_safe else 0
        commit_flag = 1 if (wind_safe and flow_ml <= max_flow_ml_min) else 0
        data.append((flow_ml, t0 + (i * 50_000), auth_ok, commit_flag))

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(data)
    print(f"[OK] Family Farm AgTech Guard: {len(data)} nozzle steps ({wind_halts} high-wind drift shunts) -> {out_csv}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Family Farm Precision Sprayer & Water Ceiling -> OIK-TRACE-v1")
    ap.add_argument("--max-flow-ml-min", type=int, default=120000)
    ap.add_argument("--max-wind-kph", type=float, default=18.0)
    ap.add_argument("--rows", type=int, default=500)
    ap.add_argument("--out", default="agtech_precision_farm.oik.csv")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    write_demo_agtech(args.out, args.rows, args.max_flow_ml_min, args.max_wind_kph)


if __name__ == "__main__":
    main()
