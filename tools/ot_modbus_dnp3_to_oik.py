#!/usr/bin/env python3
"""
ot_modbus_dnp3_to_oik.py - Cyclic 50 ms Modbus TCP & DNP3 OT/ICS Setpoint Normalizer
Normalizes industrial PLC register writes (Modbus FC06/FC16) and substation analog output
commands (DNP3 Group 41 CROB/Analog Output) into 4-column uint64 OIK-TRACE-v1 CSVs to support
IEC 62443-2-1:2024 and NIST SP 800-82 Rev. 3 compensating hardware-boundary evidence on
legacy/unpatchable OT infrastructure. Defensive safety boundary only; zero FPGA mocking.
"""
import argparse
import csv
import json
import math
import time
from pathlib import Path

POLL_CYCLE_US = 50_000


def write_demo_ot(protocol: str, out_csv: str, rows: int, cap: int) -> None:
    t0_us = int(time.time() * 1_000_000)
    data: list[tuple[int, int, int, int]] = []
    for i in range(rows):
        if protocol == "modbus":
            setpoint = int(round(115_000 + 45_000 * math.sin(i * 0.06)))
        else:
            setpoint = int(round(140_000 + 50_000 * math.cos(i * 0.05)))
        epoch = t0_us + (i * POLL_CYCLE_US)
        auth_ok = 1
        commit_flag = 1
        if i > 0 and i % 40 == 0:
            fault = (i // 40) % 4
            if fault == 0:
                setpoint = cap + 85_000
            elif fault == 1:
                epoch = data[-1][1]
            elif fault == 2:
                auth_ok = 0
            else:
                commit_flag = 0
        data.append((max(0, setpoint), epoch, auth_ok, commit_flag))

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(data)
    print(
        f"[OK] Wrote {len(data)} cyclic 50ms {protocol.upper()} rows "
        f"(IEC 62443-2-1:2024 / NIST 800-82r3 compensating control trace) -> {out_csv}"
    )


def convert_ot_log(in_file: Path, protocol: str, out_csv: str, scale: float) -> None:
    text = in_file.read_text(encoding="utf-8-sig").strip()
    records = json.loads(text) if text.startswith("[") else [json.loads(ln) for ln in text.splitlines() if ln.strip()]
    rows: list[tuple[int, int, int, int]] = []
    last_epoch = 0
    for rec in records:
        if protocol == "modbus":
            raw_v = float(rec.get("register_val", rec.get("holding_reg", rec.get("cmd_val", 0))))
            sbo_ok = int(rec.get("fc_write_commit", rec.get("commit_flag", 1)))
        else:
            raw_v = float(rec.get("g41_setpoint", rec.get("analog_out", rec.get("cmd_val", 0))))
            sbo_ok = int(rec.get("sbo_operate_valid", rec.get("commit_flag", 1)))
        ts = int(rec.get("timestamp_us", rec.get("cmd_epoch", last_epoch + POLL_CYCLE_US)))
        ep = ts if ts > last_epoch else (ts if rec.get("replay_detected") else last_epoch + POLL_CYCLE_US)
        last_epoch = max(last_epoch, ep)
        auth = 1 if rec.get("session_auth_ok", rec.get("auth_ok", 1)) else 0
        rows.append((max(0, int(round(abs(raw_v) * scale))), max(0, ep), auth, 1 if sbo_ok else 0))

    if not rows:
        raise SystemExit(f"[ERR] 0 OT setpoint records parsed from {in_file}")

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)
    print(f"[OK] Converted {len(rows)} {protocol.upper()} cyclic setpoint records -> {out_csv}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Cyclic 50ms Modbus TCP / DNP3 -> OIK-TRACE-v1 normalizer")
    ap.add_argument("--protocol", choices=["modbus", "dnp3"], default="modbus")
    ap.add_argument("--in-jsonl", help="Path to sanitized Modbus TCP or DNP3 JSON/JSONL capture")
    ap.add_argument("--out", default="ot_compensating_control_1k.csv")
    ap.add_argument("--rows", type=int, default=1000)
    ap.add_argument("--cap", type=int, default=250000)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    if args.demo or not args.in_jsonl:
        write_demo_ot(args.protocol, args.out, args.rows, args.cap)
    else:
        convert_ot_log(Path(args.in_jsonl), args.protocol, args.out, args.scale)


if __name__ == "__main__":
    main()
