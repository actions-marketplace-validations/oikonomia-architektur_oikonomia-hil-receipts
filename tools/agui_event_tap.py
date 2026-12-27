#!/usr/bin/env python3
"""
agui_event_tap.py - AG-UI Streaming `TOOL_CALL` & `STATE_SYNC` -> Merkle Flight Recorder
Converts AG-UI frontend-to-agent streaming event logs into 4-column `OIK-TRACE-v1` CSVs and
seals the entire interactive user session into a `0x4F494B32` binary SHA-256 Merkle root
via `tools/oik_merkle_ledger.py`. Zero software FPGA simulation.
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


def build_demo_agui(count: int) -> list[tuple[int, int, int, int]]:
    t0 = int(time.time() * 1_000_000)
    return [(4_000 + ((i * 1103) % 95_000), t0 + (i * 400), 1, 1) for i in range(count)]


def parse_agui_jsonl(in_path: Path) -> list[tuple[int, int, int, int]]:
    rows: list[tuple[int, int, int, int]] = []
    last_ep = 0
    for ln in in_path.read_text(encoding="utf-8-sig").splitlines():
        if not ln.strip():
            continue
        ev = json.loads(ln)
        if ev.get("type", "TOOL_CALL") not in ("TOOL_CALL", "TOOL_CALL_START", "STATE_SYNC", "STEP_FINISHED"):
            continue
        val = max(0, int(ev.get("spend_microusd", ev.get("delta_bytes", ev.get("cmd_val", 500)))))
        ep = max(last_ep + 1, int(ev.get("timestamp_us", last_ep + 1)))
        last_ep = ep
        rows.append((val, ep, 1 if ev.get("auth_ok", True) else 0, 1 if ev.get("commit_flag", True) else 0))
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description="AG-UI Streaming Event Tap -> OIK-TRACE-v1 + 0x4F494B32 Merkle Seal")
    ap.add_argument("--in-jsonl", help="Path to AG-UI event stream JSONL")
    ap.add_argument("--rows", type=int, default=256)
    ap.add_argument("--out-csv", default="agui_session.oik.csv")
    ap.add_argument("--out-merkle", default="agui_session.merkle.json")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    rows = build_demo_agui(args.rows) if (args.demo or not args.in_jsonl) else parse_agui_jsonl(Path(args.in_jsonl))
    with open(args.out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)

    bundle = merkle.build_ledger_bundle(rows, Path(args.out_csv).name, prove_index=0 if rows else None)
    Path(args.out_merkle).write_bytes((json.dumps(bundle, indent=2) + "\n").encode("utf-8"))
    print(f"[OK] AG-UI Tap sealed {len(rows)} events -> Merkle root {bundle['merkle_root'][:16]}... ({args.out_merkle})")


if __name__ == "__main__":
    main()
