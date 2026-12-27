#!/usr/bin/env python3
"""
cloud_gpu_burn_breaker.py - Autonomous Cloud & GPU Spend-Spike Circuit Breaker
Protects indie builders, ML labs, and DevOps teams running Terraform/AWS/GCP/GPU provisioning
agents. Maps projected hourly cluster burn (`hourly_burn_microusd`) into `OIK-TRACE-v1` and
hard-halts runaway multi-node GPU spin-up loops before an overnight $10,000 bill occurs.
"""
import argparse
import csv
import time
from pathlib import Path

GATE_URL = "https://oikonomia-platform.com/silicon#oik-browser-gate"


def run_demo_gpu_breaker(out_csv: str, max_hourly_usd: float) -> None:
    cap_microusd = int(round(max_hourly_usd * 1_000_000))
    t0 = int(time.time() * 1_000_000)
    events = [
        ("cpu-ci-runner-m8g", 50_000),
        ("single-l4-eval-node", 850_000),
        ("aws-f2-6xlarge-hil-burst", 1_980_000),
        ("runaway-8x-h200-cluster-loop", 98_000_000),  # $98/hr -> exceeds $15/hr cap!
    ]
    rows: list[tuple[int, int, int, int]] = []
    tripped = False
    for idx, (inst, rate_u) in enumerate(events):
        ep = t0 + (idx * 1000)
        ok = rate_u <= cap_microusd
        rows.append((rate_u, ep, 1, 1 if ok else 0))
        if not ok:
            tripped = True
            print(f"[GPU BURN BREAKER TRIPPED] Blocked '{inst}' (${rate_u / 1e6:.2f}/hr > ${max_hourly_usd:.2f}/hr ceiling)!")
            break
        print(f"[ALLOW] Provisioned '{inst}' @ ${rate_u / 1e6:.2f}/hr (cap=${max_hourly_usd:.2f}/hr)")

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)
    assert tripped, "Expected runaway GPU cluster request to trip breaker!"
    print(f"[OK] Logged {len(rows)} cloud provisioning checks -> {out_csv} | Gate: {GATE_URL}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Autonomous Cloud & GPU Hourly Burn-Rate Circuit Breaker")
    ap.add_argument("--max-hourly-usd", type=float, default=15.00, help="Max allowed hourly cloud burn (USD/hr)")
    ap.add_argument("--out", default="cloud_gpu_burn.oik.csv")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    run_demo_gpu_breaker(args.out, args.max_hourly_usd)


if __name__ == "__main__":
    main()
