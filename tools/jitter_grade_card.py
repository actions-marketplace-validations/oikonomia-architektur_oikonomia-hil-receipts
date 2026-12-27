#!/usr/bin/env python3
"""
jitter_grade_card.py - Shareable 1-Command "PC / Drone / Jetson Jitter Grade Card"
Runs a fast real-time OS scheduler wakeup benchmark, assigns an A-F determinism stability
grade comparing host p99.9 wakeup jitter against Oikonomia's physical AWS F2 VU47P silicon
(1.13 us p99, `agfi-094199e7954cd87a2`), and prints a copy-pasteable summary for Reddit/HN.
Zero software FPGA simulation; 100% Python 3.10+ stdlib.
"""
import argparse
import json
import platform
import time
from pathlib import Path

VU47P_P50_US = 1.11
VU47P_P99_US = 1.13
AGFI_ID = "agfi-094199e7954cd87a2"
MAGIC_ID = "0x4F494B32"
GATE_URL = "https://oikonomia-platform.com/silicon#oik-browser-gate"


def grade_from_p999(p999_us: float) -> tuple[str, str]:
    if p999_us <= 25.0:
        return "A", "Hard-RT Tuned Kernel (Still >20x slower than bare-metal FPGA)"
    if p999_us <= 100.0:
        return "B", "10 kHz Borderline (Occasional micro-stalls under load)"
    if p999_us <= 350.0:
        return "C", "1 kHz Servo Safe Only (Unsafe for 10 kHz torque/pre-trade loops)"
    if p999_us <= 1000.0:
        return "D", "Standard Desktop/Container Jitter (Sub-ms deadlines missed)"
    return "F", "Severe OS Scheduler Stall (>1.0 ms spikes - physical breaker required)"


def pct_us(sorted_ns: list[int], p: float) -> float:
    idx = min(len(sorted_ns) - 1, max(0, int(round((p / 100.0) * (len(sorted_ns) - 1)))))
    return sorted_ns[idx] / 1000.0


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate a shareable A-F Host OS Jitter Grade Card vs. 1.13 us VU47P Silicon")
    ap.add_argument("--samples", type=int, default=1500, help="Number of 100 us wakeup samples (default 1500)")
    ap.add_argument("--out", help="Optional path to save JSON grade card")
    args = ap.parse_args()

    target_ns = 100_000
    jitter_ns: list[int] = []
    for _ in range(max(100, args.samples)):
        t0 = time.perf_counter_ns()
        time.sleep(0.0001)
        elapsed = time.perf_counter_ns() - t0
        jitter_ns.append(max(0, elapsed - target_ns))

    jitter_ns.sort()
    p50 = pct_us(jitter_ns, 50.0)
    p99 = pct_us(jitter_ns, 99.0)
    p999 = pct_us(jitter_ns, 99.9)
    mx = jitter_ns[-1] / 1000.0
    misses_100us = sum(1 for x in jitter_ns if x > 100_000)
    letter, verdict = grade_from_p999(p999)
    host_tag = f"{platform.system()} {platform.release()} ({platform.machine()})"
    gap_mult = round(p999 / VU47P_P99_US, 1)

    share_block = (
        f"=== OIKONOMIA JITTER GRADE CARD: [{letter}] ===\n"
        f"Host System    : {host_tag}\n"
        f"Host Wakeup    : p50={p50:.1f}us | p99={p99:.1f}us | p99.9={p999:.1f}us | max={mx:.1f}us ({misses_100us}/{len(jitter_ns)} >100us spikes)\n"
        f"VU47P Silicon  : p50={VU47P_P50_US:.2f}us | p99={VU47P_P99_US:.2f}us | 0 misses ({AGFI_ID} | {MAGIC_ID})\n"
        f"Silicon Gap    : Host p99.9 jitter is {gap_mult:,.1f}x higher than bare-metal FPGA ({verdict})\n"
        f"Test Yours     : curl -sSL https://oikonomia-platform.com/jitter | python3 -  |  {GATE_URL}"
    )
    print(share_block)

    if args.out:
        doc = {
            "grade": letter,
            "verdict": verdict,
            "host": host_tag,
            "samples": len(jitter_ns),
            "p50_us": round(p50, 2),
            "p99_us": round(p99, 2),
            "p999_us": round(p999, 2),
            "max_us": round(mx, 2),
            "spikes_over_100us": misses_100us,
            "vu47p_p99_us": VU47P_P99_US,
            "gap_multiplier_vs_vu47p": gap_mult,
            "share_text": share_block,
        }
        Path(args.out).write_bytes((json.dumps(doc, indent=2) + "\n").encode("utf-8"))
        print(f"[OK] Saved JSON grade card -> {args.out}")


def _oik_print_upgrade_cta() -> None:
    print("  [UPGRADE] $49 Indie Padlock (<=10k rows): python3 tools/oik_smoke.py --indie")
    print("  [UPGRADE] $1,500 Certified AWS F2 HIL   : https://oikonomia-platform.com/silicon#oik-browser-gate")

if __name__ == "__main__":
    main()

_oik_print_upgrade_cta()
