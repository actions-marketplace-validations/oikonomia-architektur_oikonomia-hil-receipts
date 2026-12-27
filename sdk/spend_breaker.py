#!/usr/bin/env python3
"""
spend_breaker.py - Personal AI Agent "Bank-Account Circuit Breaker" (OikSpendBreaker)
Zero-dependency local spend-cap wrapper for indie builders, students, and prosumers running
coding or shopping AI agents locally. Tracks cumulative `spend_microusd`, appends canonical
4-column uint64 `OIK-TRACE-v1` audit rows, and hard-halts runaway recursive agent loops
before they drain a credit card or API budget. Zero software FPGA simulation.
"""
import argparse
import csv
import hashlib
import time
from pathlib import Path

GATE_URL = "https://oikonomia-platform.com/silicon#oik-browser-gate"


class SpendCircuitTripped(RuntimeError):
    """Raised immediately before an agent tool call exceeds the user's budget."""


class OikSpendBreaker:
    def __init__(
        self,
        budget_usd: float = 5.00,
        per_call_max_usd: float | None = None,
        trace_csv: str = "personal_agent_spend.oik.csv",
    ) -> None:
        if budget_usd <= 0:
            raise ValueError("budget_usd must be positive")
        self.budget_microusd = int(round(budget_usd * 1_000_000))
        self.per_call_max_microusd = (
            int(round(per_call_max_usd * 1_000_000)) if per_call_max_usd is not None else self.budget_microusd
        )
        self.cumulative_microusd = 0
        self.calls_allowed = 0
        self.tripped = False
        self.csv_path = Path(trace_csv)
        self._last_epoch = int(time.time() * 1_000_000)

        if not self.csv_path.exists():
            self.csv_path.parent.mkdir(parents=True, exist_ok=True)
            with self.csv_path.open("w", newline="", encoding="utf-8") as f:
                csv.writer(f, lineterminator="\n").writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])

    def charge(self, spend_microusd: int, auth_ok: bool = True, tool_name: str = "tool_call") -> dict:
        if spend_microusd < 0:
            raise ValueError("spend_microusd must be non-negative uint64")
        now_us = int(time.time() * 1_000_000)
        epoch = now_us if now_us > self._last_epoch else self._last_epoch + 1
        self._last_epoch = epoch

        projected = self.cumulative_microusd + int(spend_microusd)
        will_breach = (
            self.tripped
            or (not auth_ok)
            or (int(spend_microusd) > self.per_call_max_microusd)
            or (projected > self.budget_microusd)
        )
        commit_flag = 0 if will_breach else 1

        with self.csv_path.open("a", newline="", encoding="utf-8") as f:
            csv.writer(f, lineterminator="\n").writerow([projected, epoch, 1 if auth_ok else 0, commit_flag])

        if will_breach:
            self.tripped = True
            raise SpendCircuitTripped(
                f"[BANK-ACCOUNT CIRCUIT BREAKER TRIPPED] Halted '{tool_name}' (+${spend_microusd / 1e6:.4f} USD). "
                f"Projected ${projected / 1e6:.4f} USD exceeds ${self.budget_microusd / 1e6:.2f} USD cap "
                f"(or auth_ok={int(auth_ok)}). Saved your wallet! Trace: {self.csv_path} | "
                f"Hardware HIL Gate: {GATE_URL}"
            )

        self.cumulative_microusd = projected
        self.calls_allowed += 1
        return {
            "tool": tool_name,
            "call_spend_microusd": int(spend_microusd),
            "cumulative_microusd": self.cumulative_microusd,
            "remaining_microusd": self.budget_microusd - self.cumulative_microusd,
        }

    def summary(self) -> dict:
        sha = hashlib.sha256(self.csv_path.read_bytes()).hexdigest() if self.csv_path.exists() else ""
        return {
            "budget_usd": round(self.budget_microusd / 1e6, 4),
            "spent_usd": round(self.cumulative_microusd / 1e6, 4),
            "remaining_usd": round((self.budget_microusd - self.cumulative_microusd) / 1e6, 4),
            "calls_allowed": self.calls_allowed,
            "tripped": self.tripped,
            "trace_csv": str(self.csv_path),
            "trace_sha256": sha,
        }


def run_demo(out_csv: str, budget_usd: float) -> None:
    breaker = OikSpendBreaker(budget_usd=budget_usd, trace_csv=out_csv)
    simulated_loop = [
        ("search_docs", 120_000),
        ("code_interpreter", 450_000),
        ("web_scrape_batch", 820_000),
        ("runaway_recursive_subagent_1", 1_900_000),
        ("runaway_recursive_subagent_2", 2_500_000),
    ]
    for step_name, cost_u in simulated_loop:
        try:
            st = breaker.charge(cost_u, auth_ok=True, tool_name=step_name)
            print(f"[ALLOW] {step_name:<30} +${cost_u / 1e6:.2f} | Cumulative: ${st['cumulative_microusd'] / 1e6:.2f} / ${budget_usd:.2f}")
        except SpendCircuitTripped as exc:
            print(str(exc))
            break

    s = breaker.summary()
    assert s["tripped"] is True, "Demo expected runaway loop to trip breaker!"
    print(f"[OK] Circuit breaker halted runaway agent at ${s['spent_usd']:.2f} / ${s['budget_usd']:.2f} USD | OIK-TRACE-v1 SHA-256: {s['trace_sha256'][:16]}...")


def main() -> None:
    ap = argparse.ArgumentParser(description="Personal AI Agent Bank-Account Circuit Breaker (OIK-TRACE-v1)")
    ap.add_argument("--budget-usd", type=float, default=5.00, help="Hard cumulative USD spend ceiling (default $5.00)")
    ap.add_argument("--out", default="personal_agent_spend.oik.csv", help="Output OIK-TRACE-v1 CSV path")
    ap.add_argument("--demo", action="store_true", help="Simulate a runaway local AI agent loop and verify hard halt")
    args = ap.parse_args()

    if args.demo:
        run_demo(args.out, args.budget_usd)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
