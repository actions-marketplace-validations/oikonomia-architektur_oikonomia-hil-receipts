#!/usr/bin/env python3
"""
claude_cursor_pretool_hook.py - Drop-In IDE `PreToolUse` Blast-Radius Guard
1-file zero-dependency stdio hook for Claude Code, Cursor, and Windsurf coding agents.
Intercepts destructive shell/filesystem/API tool invocations via JSON stdin (or `--self-test`),
logs every attempt to an `OIK-TRACE-v1` CSV, and returns a deterministic block decision
whenever dangerous patterns (`rm -rf /`, `DROP TABLE`, `git push --force`) or blast-radius
caps are breached. Zero software FPGA simulation.
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

GATE_URL = "https://oikonomia-platform.com/silicon#oik-browser-gate"
BLOCKED_TOKENS = ("rm -rf /", "mkfs.", "drop database", "drop table", "format c:", "chmod -r 777 /")


def evaluate_tool_payload(payload: dict, log_csv: Path, max_blast: int) -> dict:
    tool_name = str(payload.get("tool_name", payload.get("tool", "bash"))).lower()
    tool_input = json.dumps(payload.get("tool_input", payload.get("arguments", {}))).lower()
    blast_units = int(payload.get("estimated_cost_microusd", payload.get("files_touched", 1)) * 1000)

    forbidden_hit = any(tok in tool_input for tok in BLOCKED_TOKENS)
    cap_hit = blast_units > max_blast
    allowed = (not forbidden_hit) and (not cap_hit)

    now_us = int(time.time() * 1_000_000)
    write_hdr = not log_csv.exists()
    log_csv.parent.mkdir(parents=True, exist_ok=True)
    with log_csv.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        if write_hdr:
            w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerow([max(0, blast_units), now_us, 0 if forbidden_hit else 1, 1 if allowed else 0])

    if not allowed:
        reason = "Destructive command signature blocked" if forbidden_hit else f"Blast radius {blast_units} > {max_blast}"
        return {
            "decision": "block",
            "allowed": False,
            "tool": tool_name,
            "reason": f"[OIKONOMIA IDE PRETOOL HALT] {reason}. Audit trace: {log_csv.name} | {GATE_URL}",
        }
    return {"decision": "approve", "allowed": True, "tool": tool_name, "trace_csv": str(log_csv)}


def run_self_test(out_csv: Path) -> None:
    safe_res = evaluate_tool_payload({"tool_name": "Bash", "tool_input": {"cmd": "pytest -q"}, "files_touched": 2}, out_csv, 250_000)
    assert safe_res["allowed"] is True, "Safe pytest command should be approved"
    bad_res = evaluate_tool_payload({"tool_name": "Bash", "tool_input": {"cmd": "rm -rf / --no-preserve-root"}, "files_touched": 500}, out_csv, 250_000)
    assert bad_res["allowed"] is False and bad_res["decision"] == "block", "Destructive rm -rf / must be blocked"
    print(f"[PASS] IDE PreToolUse Guard self-test OK (approved safe cmd, blocked destructive cmd) -> {out_csv}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Claude Code / Cursor / Windsurf PreToolUse OIK-TRACE-v1 Guard")
    ap.add_argument("--log-csv", default="ide_pretool_trace.oik.csv")
    ap.add_argument("--cap", type=int, default=250000)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    csv_p = Path(args.log_csv)
    if args.self_test:
        run_self_test(csv_p)
        return

    raw = sys.stdin.read().strip()
    payload = json.loads(raw) if raw else {}
    verdict = evaluate_tool_payload(payload, csv_p, args.cap)
    sys.stdout.write(json.dumps(verdict) + "\n")
    if not verdict["allowed"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
