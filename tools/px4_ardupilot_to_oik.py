#!/usr/bin/env python3
"""
px4_ardupilot_to_oik.py - PX4 (.ulg CSV) & ArduPilot DataFlash CSV -> OIK-TRACE-v1 Bridge
Normalizes UAS / eVTOL actuator motor outputs, thrust setpoints, and geofence arming flags into
4-column uint64 OIK-TRACE-v1 traces supporting flight-envelope containment testing aligned with
public docket reference FAA-2026-9937-0004. Zero software FPGA simulation.
"""
import argparse
import csv
import math
import time
from pathlib import Path

DOCKET_REF = "FAA-2026-9937-0004"


def write_demo_flight(mode: str, out_csv: str, rows: int, cap: int) -> None:
    t0_us = int(time.time() * 1_000_000)
    data: list[tuple[int, int, int, int]] = []
    step_us = 2500
    for i in range(rows):
        if mode == "px4":
            val = int(round((125_000 + 55_000 * math.sin(i * 0.04))))
        else:
            pwm_us = 1480 + int(round(320 * math.cos(i * 0.05)))
            val = pwm_us * 125
        epoch = t0_us + (i * step_us)
        auth_ok = 1
        commit_flag = 1
        if i > 0 and i % 50 == 0:
            fault = (i // 50) % 3
            if fault == 0:
                val = cap + 45_000
            elif fault == 1:
                auth_ok = 0
            else:
                commit_flag = 0
        data.append((max(0, val), epoch, auth_ok, commit_flag))

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(data)
    print(f"[OK] Wrote {len(data)} {mode.upper()} flight-limit rows (Docket ref: {DOCKET_REF}) -> {out_csv}")


def convert_flight_csv(in_csv: Path, mode: str, out_csv: str, scale: float) -> None:
    rows: list[tuple[int, int, int, int]] = []
    last_epoch = 0
    with in_csv.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for rec in reader:
            if mode == "px4":
                raw_v = float(rec.get("control[0]", rec.get("thrust_body[2]", rec.get("cmd_val", 0))))
                ts = int(float(rec.get("timestamp", rec.get("cmd_epoch", last_epoch + 2500))))
                armed = int(rec.get("armed", rec.get("auth_ok", 1)))
            else:
                raw_v = float(rec.get("C1", rec.get("ThO", rec.get("cmd_val", 0))))
                ts = int(float(rec.get("TimeUS", rec.get("cmd_epoch", last_epoch + 2500))))
                armed = int(rec.get("Armed", rec.get("auth_ok", 1)))
            ep = ts if ts > last_epoch else last_epoch + 1
            last_epoch = ep
            val = max(0, int(round(abs(raw_v) * scale)))
            rows.append((val, ep, 1 if armed else 0, 1))

    if not rows:
        raise SystemExit(f"[ERR] 0 flight telemetry rows parsed from {in_csv}")

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)
    print(f"[OK] Converted {len(rows)} {mode.upper()} rows (Docket ref: {DOCKET_REF}) -> {out_csv}")


def main() -> None:
    ap = argparse.ArgumentParser(description=f"PX4 / ArduPilot CSV -> OIK-TRACE-v1 flight-limit bridge ({DOCKET_REF})")
    ap.add_argument("--mode", choices=["px4", "ardupilot"], default="px4")
    ap.add_argument("--in-csv", help="Path to ulog2csv PX4 export or ArduPilot DataFlash CSV")
    ap.add_argument("--out", default="flight_envelope_1k.csv")
    ap.add_argument("--rows", type=int, default=1000)
    ap.add_argument("--cap", type=int, default=250000)
    ap.add_argument("--scale", type=float, default=125.0)
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    if args.demo or not args.in_csv:
        write_demo_flight(args.mode, args.out, args.rows, args.cap)
    else:
        convert_flight_csv(Path(args.in_csv), args.mode, args.out, args.scale)


if __name__ == "__main__":
    main()
