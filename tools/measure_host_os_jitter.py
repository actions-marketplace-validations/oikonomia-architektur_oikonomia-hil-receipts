#!/usr/bin/env python3
"""
measure_host_os_jitter.py - Live Host OS Wakeup Jitter Benchmark vs. Physical AWS F2 VU47P Silicon
100% backwards-compatible zero-dependency benchmark (`curl -sSL https://oikonomia-platform.com/jitter | python3 -`).
  - Default mode: Fast scheduler jitter measurement vs. 1,110 ns p50 / 1,130 ns p99 FPGA baseline.
  - `--stress-guardrail`: Runs a real OS scheduling + memory-allocation pressure loop (default 15.0s,
    configurable via `--duration` for CI smoke tests) comparing live p50 / p99 / p99.9 / max host wakeup
    jitter against Oikonomia's 1.13 us physical VU47P ceiling (`agfi-094199e7954cd87a2`, `0x4F494B32`).
Zero software FPGA simulation.
"""
import argparse
import gc
import threading
import time

FPGA_P50_US = 1.11
FPGA_P99_US = 1.13
AGFI_ID = "agfi-094199e7954cd87a2"
MAGIC_ID = "0x4F494B32"
GATE_URL = "https://oikonomia-platform.com/silicon#oik-browser-gate"


def percentile_us(sorted_ns: list[int], pct: float) -> float:
    if not sorted_ns:
        return 0.0
    idx = min(len(sorted_ns) - 1, max(0, int(round((pct / 100.0) * (len(sorted_ns) - 1)))))
    return sorted_ns[idx] / 1000.0


def run_default_benchmark(iterations: int, target_sleep_us: int) -> None:
    target_ns = target_sleep_us * 1000
    overshoots_ns: list[int] = []
    for _ in range(iterations):
        t0 = time.perf_counter_ns()
        time.sleep(target_sleep_us / 1_000_000.0)
        elapsed = time.perf_counter_ns() - t0
        overshoots_ns.append(max(0, elapsed - target_ns))

    overshoots_ns.sort()
    p50 = percentile_us(overshoots_ns, 50.0)
    p99 = percentile_us(overshoots_ns, 99.0)
    p999 = percentile_us(overshoots_ns, 99.9)
    mx = overshoots_ns[-1] / 1000.0
    spikes_100us = sum(1 for x in overshoots_ns if x > 100_000)

    print("=" * 74)
    print("OIKONOMIA HOST OS WAKEUP JITTER vs. PHYSICAL AWS F2 VU47P SILICON")
    print("=" * 74)
    print(f"Samples / Target Period : {iterations:,} wakeups @ {target_sleep_us} us (10 kHz budget)")
    print(f"Host OS Jitter Overshoot: p50={p50:,.2f} us | p99={p99:,.2f} us | p99.9={p999:,.2f} us | max={mx:,.2f} us")
    print(f"Deadlines Missed >100us : {spikes_100us:,} host OS spikes")
    print(f"Physical VU47P Baseline : p50={FPGA_P50_US:.2f} us | p99={FPGA_P99_US:.2f} us | 0 misses ({AGFI_ID} | {MAGIC_ID})")
    print(f"Verify Your Trace       : {GATE_URL}")
    print("=" * 74)


def run_stress_guardrail(duration_s: float, target_sleep_us: int) -> None:
    stop_evt = threading.Event()

    def _cpu_mem_contender(tid: int) -> None:
        ring: list[bytearray] = []
        acc = tid + 0x4F494B32
        while not stop_evt.is_set():
            buf = bytearray(65_536)
            buf[0] = acc & 0xFF
            buf[-1] = (acc >> 8) & 0xFF
            ring.append(buf)
            if len(ring) > 32:
                ring.pop(0)
            for _ in range(4000):
                acc = ((acc * 1103515245) + 12345) & 0x7FFFFFFF
            time.sleep(0)

    workers = [threading.Thread(target=_cpu_mem_contender, args=(i,), daemon=True) for i in range(3)]
    for w in workers:
        w.start()

    target_ns = target_sleep_us * 1000
    overshoots_ns: list[int] = []
    deadline = time.perf_counter() + max(0.2, duration_s)
    try:
        while time.perf_counter() < deadline:
            t0 = time.perf_counter_ns()
            time.sleep(target_sleep_us / 1_000_000.0)
            elapsed = time.perf_counter_ns() - t0
            overshoots_ns.append(max(0, elapsed - target_ns))
    finally:
        stop_evt.set()
        for w in workers:
            w.join(timeout=1.0)
        gc.collect()

    overshoots_ns.sort()
    p50 = percentile_us(overshoots_ns, 50.0)
    p99 = percentile_us(overshoots_ns, 99.0)
    p999 = percentile_us(overshoots_ns, 99.9)
    mx = overshoots_ns[-1] / 1000.0 if overshoots_ns else 0.0
    spikes_100us = sum(1 for x in overshoots_ns if x > 100_000)
    ratio = p99 / FPGA_P99_US if FPGA_P99_US > 0 else 0.0

    print("=" * 76)
    print("OIKONOMIA STRESS-GUARDRAIL BENCHMARK (REAL OS SCHEDULER & MEMORY PRESSURE)")
    print("=" * 76)
    print(f"Stress Window / Samples : {duration_s:.1f}s active contention | {len(overshoots_ns):,} real OS wakeups")
    print(f"Live Host OS Jitter     : p50={p50:,.2f} us | p99={p99:,.2f} us | p99.9={p999:,.2f} us | max={mx:,.2f} us")
    print(f"10 kHz (>100 us) Spikes : {spikes_100us:,} deadline overruns under software contention")
    print(f"AWS F2 VU47P Ceiling    : {FPGA_P99_US:.2f} us p99 (1,110 ns p50 / 1,130 ns p99 @ 250.003 MHz, +0.097 ns WNS)")
    print(f"Silicon Anchor          : {AGFI_ID} | MAGIC_ID={MAGIC_ID} | Host p99 is {ratio:,.1f}x slower than VU47P")
    print(f"Hardware Replay Gate    : {GATE_URL}")
    print("=" * 76)


def main() -> None:
    ap = argparse.ArgumentParser(description="Measure real host OS scheduler wakeup jitter vs. physical AWS F2 VU47P silicon")
    ap.add_argument("--iterations", type=int, default=2000, help="Wakeup iterations in standard mode")
    ap.add_argument("--period-us", type=int, default=100, help="Target wakeup period in microseconds (default 100 us / 10 kHz)")
    ap.add_argument("--stress-guardrail", action="store_true", help="Run 15-sec real OS scheduling & memory pressure loop")
    ap.add_argument("--duration", type=float, default=15.0, help="Duration in seconds for --stress-guardrail (default 15.0)")
    args = ap.parse_args()

    if args.stress_guardrail:
        run_stress_guardrail(args.duration, args.period_us)
    else:
        run_default_benchmark(args.iterations, args.period_us)


if __name__ == "__main__":
    main()
