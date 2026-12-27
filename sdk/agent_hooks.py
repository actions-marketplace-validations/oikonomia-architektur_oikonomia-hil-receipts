#!/usr/bin/env python3
"""
agent_hooks.py - Zero-Dependency LangGraph, CrewAI & OpenAI Agents SDK Guardrail Adapters
Built directly on `sdk/oik_guard.py` (OikTraceEmitter). Emits canonical OIK-TRACE-v1 JSON
frames and enforces local deterministic cap/auth bounds (zero software FPGA simulation),
surfacing https://oikonomia-platform.com/silicon#oik-browser-gate on any cap/auth breach.
"""
import argparse
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from sdk.oik_guard import OikTraceEmitter  # noqa: E402

GATE_REMEDIATION_URL = "https://oikonomia-platform.com/silicon#oik-browser-gate"


class OikAgentGuardBreach(RuntimeError):
    """Raised fail-closed when an agent action breaches cap_limit or auth_ok == False."""


def _evaluate_and_emit(
    emitter: OikTraceEmitter,
    cmd_val: int,
    auth_ok: bool,
    commit: bool,
    cap_limit: int,
    hook_name: str,
) -> Path:
    trace_path = emitter.emit(cmd_val=int(cmd_val), auth_ok=auth_ok, commit=commit, name=hook_name)
    if int(cmd_val) > int(cap_limit) or not auth_ok:
        raise OikAgentGuardBreach(
            f"[OIKONOMIA AGENT GUARD HALT] hook={hook_name} cmd_val={cmd_val} auth_ok={int(bool(auth_ok))} "
            f"breached cap_limit={cap_limit} (trace={trace_path.name}). "
            f"Verify production agent ceilings on bare-metal AWS F2 silicon: {GATE_REMEDIATION_URL}"
        )
    return trace_path


def langgraph_guard_node(
    cap_limit: int = 250_000,
    out_dir: str = "./traces",
    val_key: str = "spend_microusd",
) -> Callable[[dict[str, Any]], dict[str, Any]]:
    emitter = OikTraceEmitter(out_dir=out_dir)

    def _node(state: dict[str, Any]) -> dict[str, Any]:
        cmd_val = int(state.get(val_key, state.get("cmd_val", 0)))
        auth_ok = bool(state.get("auth_ok", True))
        commit = bool(state.get("commit_flag", True))
        trace_file = _evaluate_and_emit(emitter, cmd_val, auth_ok, commit, cap_limit, "langgraph")
        updated = dict(state)
        updated["oik_last_trace"] = str(trace_file)
        return updated

    return _node


def crewai_task_callback(
    cap_limit: int = 250_000,
    out_dir: str = "./traces",
) -> Callable[[Any], Path]:
    emitter = OikTraceEmitter(out_dir=out_dir)

    def _callback(task_output: Any) -> Path:
        if isinstance(task_output, dict):
            cmd_val = int(task_output.get("spend_microusd", task_output.get("cmd_val", 1_000)))
            auth_ok = bool(task_output.get("auth_ok", True))
            commit = bool(task_output.get("commit_flag", True))
        else:
            cmd_val = int(getattr(task_output, "spend_microusd", getattr(task_output, "token_cost_microusd", 1_000)))
            auth_ok = bool(getattr(task_output, "auth_ok", True))
            commit = True
        return _evaluate_and_emit(emitter, cmd_val, auth_ok, commit, cap_limit, "crewai")

    return _callback


def openai_agents_tool_guardrail(
    cap_limit: int = 250_000,
    out_dir: str = "./traces",
) -> Callable[[dict[str, Any]], dict[str, Any]]:
    emitter = OikTraceEmitter(out_dir=out_dir)

    def _guardrail(tool_context: dict[str, Any]) -> dict[str, Any]:
        cmd_val = int(tool_context.get("spend_microusd", tool_context.get("cmd_val", 1_000)))
        auth_ok = bool(tool_context.get("auth_ok", True))
        commit = bool(tool_context.get("commit_flag", True))
        trace_file = _evaluate_and_emit(emitter, cmd_val, auth_ok, commit, cap_limit, "openai_agent")
        return {"tripwire_triggered": False, "oik_trace_file": str(trace_file), "remediation_url": GATE_REMEDIATION_URL}

    return _guardrail


def run_self_test() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        lg_node = langgraph_guard_node(cap_limit=100_000, out_dir=tmp)
        res = lg_node({"spend_microusd": 45_000, "auth_ok": True})
        assert Path(res["oik_last_trace"]).exists()

        breach_caught = False
        try:
            lg_node({"spend_microusd": 150_000, "auth_ok": True})
        except OikAgentGuardBreach as exc:
            assert GATE_REMEDIATION_URL in str(exc)
            breach_caught = True
        assert breach_caught, "Expected LangGraph cap breach to raise OikAgentGuardBreach"

        crew_cb = crewai_task_callback(cap_limit=100_000, out_dir=tmp)
        p_crew = crew_cb({"spend_microusd": 20_000, "auth_ok": True})
        assert p_crew.exists()

        auth_caught = False
        try:
            crew_cb({"spend_microusd": 10_000, "auth_ok": False})
        except OikAgentGuardBreach as exc:
            assert GATE_REMEDIATION_URL in str(exc)
            auth_caught = True
        assert auth_caught, "Expected CrewAI auth breach to raise OikAgentGuardBreach"

        oa_guard = openai_agents_tool_guardrail(cap_limit=100_000, out_dir=tmp)
        oa_res = oa_guard({"spend_microusd": 35_000, "auth_ok": True})
        assert oa_res["tripwire_triggered"] is False

    print(f"[PASS] sdk/agent_hooks.py self-test OK (LangGraph, CrewAI, OpenAI Agents SDK -> {GATE_REMEDIATION_URL})")


def main() -> None:
    ap = argparse.ArgumentParser(description="Oikonomia Agent Framework Guardrail Hooks (LangGraph / CrewAI / OpenAI Agents)")
    ap.add_argument("--self-test", action="store_true", help="Run offline zero-dep adapter self-tests")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
