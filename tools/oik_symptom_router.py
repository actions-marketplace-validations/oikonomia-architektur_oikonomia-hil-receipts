#!/usr/bin/env python3
"""
oik_symptom_router.py - Zero-Brand-Awareness 60-Trigger Symptom & Error Matcher
Matches raw stack traces, runtime error strings, Linux OS jitter spikes, AI agent
runaway loops, or everyday consumer problems (hospital bills, junk fees, dashcam
disputes, water logs) to the exact deterministic Oikonomia tool, 1-line fix, and
$0 -> $49 -> $1,500 verification rail. Zero external dependencies; zero FPGA mocking.
"""
import argparse
import json
import re
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_CATALOG_PATH = _REPO_ROOT / "schemas" / "oik-symptom-router-v1.json"


def load_catalog() -> dict:
    return json.loads(_CATALOG_PATH.read_text(encoding="utf-8"))


def _tokenize(text: str) -> set[str]:
    return {t for t in re.split(r"[^a-z0-9_./+-]+", text.lower()) if len(t) >= 2}


def diagnose_symptom(query: str, top_k: int = 3) -> dict:
    cat = load_catalog()
    q_low = query.lower().strip()
    q_tokens = _tokenize(q_low)
    scored: list[tuple[float, dict]] = []

    for item in cat["triggers"]:
        score = 0.0
        for sig in item.get("raw_error_signatures", []):
            s_low = sig.lower()
            if s_low in q_low:
                score += 12.0
            else:
                overlap = len(q_tokens & _tokenize(s_low))
                score += overlap * 2.5

        hay = " ".join([
            item.get("category", ""),
            item.get("symptom", ""),
            item.get("user_blind_query", ""),
            item.get("tool", ""),
        ]).lower()
        h_tokens = _tokenize(hay)
        score += len(q_tokens & h_tokens) * 1.5

        if score > 0:
            scored.append((round(score, 2), item))

    scored.sort(key=lambda x: (-x[0], x[1]["id"]))
    matches = [
        {
            "match_score": sc,
            "id": it["id"],
            "category": it["category"],
            "symptom": it["symptom"],
            "recommended_tool": it["tool"],
            "instant_fix_command": it["one_liner"],
            "local_repo_command": it["local_cmd"],
            "verification_and_pricing_path": it["tier_escalation"],
        }
        for sc, it in scored[: max(1, top_k)]
    ]

    if not matches:
        matches = [{
            "match_score": 1.0,
            "id": "OIK-SYM-01",
            "category": "default_preflight",
            "symptom": "General deterministic safety, jitter, or spend boundary preflight",
            "recommended_tool": "tools/oik_smoke.py",
            "instant_fix_command": "pip install oikonomia-gate && uvx oikonomia-mcp-preflight",
            "local_repo_command": "python3 tools/oik_smoke.py samples/openshell_agent_spend_ceiling_1k.csv --vertical agent",
            "verification_and_pricing_path": "$0 Smoke (<=1k rows) -> $49 Indie Padlock (<=10k) -> $1,500 Certified Replay",
        }]

    return {
        "schema": "OIK-DIAGNOSIS-v1",
        "query": query,
        "total_catalog_triggers": cat["trigger_count"],
        "top_matches": matches,
        "verify_padlock_url": "https://oikonomia-platform.com/verify",
        "silicon_gate_url": "https://oikonomia-platform.com/silicon#oik-browser-gate",
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Diagnose runtime errors or consumer issues across 60 Oikonomia safety triggers")
    ap.add_argument("--symptom", default="", help="Paste raw error message, stack trace, or plain-English problem")
    ap.add_argument("--top", type=int, default=3, help="Number of top matching tools to return")
    ap.add_argument("--list-all", action="store_true", help="List all 60 indexed symptom IDs and summaries")
    ap.add_argument("--self-test", action="store_true", help="Run deterministic accuracy test across developer + consumer queries")
    ap.add_argument("--out", help="Optional JSON output path")
    args = ap.parse_args()

    if args.list_all:
        cat = load_catalog()
        for t in cat["triggers"]:
            print(f"{t['id']} [{t['category']}] -> {t['tool']} | {t['symptom']}")
        print(f"[OK] Listed {cat['trigger_count']}/60 triggers.")
        return

    if args.self_test:
        cases = [
            ("ROS 2 REQUESTED_DEADLINE_MISSED on /joint_states with 2ms control loop jitter", {"OIK-SYM-02", "OIK-SYM-01"}),
            ("My LangGraph agent hit RateLimitError: 429 in a retry loop and burned $500", {"OIK-SYM-11"}),
            ("Postgres MCP AI agent ran DELETE FROM customers without WHERE", {"OIK-SYM-15"}),
            ("I got an itemized hospital bill charging for medication never given on the chart", {"OIK-SYM-41", "OIK-SYM-35"}),
            ("Duplicate vendor charge and stealth SaaS subscription price hike after canceling", {"OIK-SYM-42"}),
            ("Opposing insurer says I cut 5 seconds out of my dashcam video clip", {"OIK-SYM-36"}),
            ("EU Machinery Regulation 2023/1230 5-year safety intervention log", {"OIK-SYM-31"}),
        ]
        for q, expected_ids in cases:
            res = diagnose_symptom(q, top_k=2)
            got_ids = {m["id"] for m in res["top_matches"]}
            assert got_ids & expected_ids, f"Query '{q}' expected {expected_ids}, got {got_ids}"
        print(f"[PASS] oik_symptom_router.py self-test verified 7/7 developer & zero-awareness consumer queries across 60 triggers.")
        return

    query = args.symptom.strip() or "RateLimitError: 429 agent retry loop spend spike"
    result = diagnose_symptom(query, top_k=args.top)
    rendered = json.dumps(result, indent=2)
    print(rendered)
    if args.out:
        Path(args.out).write_bytes((rendered + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
