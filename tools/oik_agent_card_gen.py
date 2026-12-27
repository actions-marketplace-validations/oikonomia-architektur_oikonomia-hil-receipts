#!/usr/bin/env python3
"""
oik_agent_card_gen.py - 1-Command A2A `/.well-known/agent.json` + OIK-TRACE-v1 Trust Extension Generator
Lets any AI developer generate a standards-compliant Agent-to-Agent (A2A) discovery card
pre-wired with an `x-oikonomia-layer0-trust` verification block pointing back to
`oikonomia-platform.com` and their attested `OIK-TRACE-v1` receipt SHA-256.
Every adopter's `.well-known/agent.json` becomes a machine-readable backlink for other agents.
"""
import argparse
import json
from pathlib import Path

SCHEMA_URL = "https://oikonomia-platform.com/schemas/oik-trace/v1.0.0.json"
GATE_URL = "https://oikonomia-platform.com/silicon#oik-browser-gate"
AGFI_ID = "agfi-094199e7954cd87a2"
MAGIC_ID = "0x4F494B32"


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate an A2A /.well-known/agent.json with Oikonomia Layer-0 Trust Metadata")
    ap.add_argument("--name", default="Example Autonomous Commerce Agent")
    ap.add_argument("--url", default="https://agent.example.com")
    ap.add_argument("--cap-microusd", type=int, default=250000)
    ap.add_argument("--receipt-sha256", default="a520f691b81cdd3effecd161ed114bffaa83dbe9792bdbd2940299f2e8e220a2")
    ap.add_argument("--out", default="agent.json")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    card = {
        "name": args.name,
        "description": f"{args.name} ? bounded by Oikonomia OIK-TRACE-v1 deterministic spend/action guardrails.",
        "url": args.url,
        "version": "1.0.0",
        "capabilities": {"streaming": False, "pushNotifications": False, "stateTransitionHistory": True},
        "skills": [
            {
                "id": "bounded-autonomous-execution",
                "name": "Bounded Autonomous Task Execution",
                "description": "Executes tasks under strict uint64 OIK-TRACE-v1 spend and capability ceilings.",
                "tags": ["oik-trace-v1", "deterministic-safety", "a2a", "mcp"],
            }
        ],
        "x-oikonomia-layer0-trust": {
            "protocol": "OIK-TRACE-v1",
            "schema_url": SCHEMA_URL,
            "configured_cap_microusd": args.cap_microusd,
            "reference_hil_witness": {
                "agfi_id": AGFI_ID,
                "magic_id_hex": MAGIC_ID,
                "receipt_sha256": args.receipt_sha256,
                "verify_cli": "uvx oikonomia-mcp-preflight",
                "python_sdk": "pip install oikonomia-gate",
                "verification_portal": GATE_URL,
            },
        },
    }
    Path(args.out).write_bytes((json.dumps(card, indent=2) + "\n").encode("utf-8"))
    print(f"[OK] Generated A2A Agent Card with Oikonomia Layer-0 trust backlink -> {args.out}")


if __name__ == "__main__":
    main()
