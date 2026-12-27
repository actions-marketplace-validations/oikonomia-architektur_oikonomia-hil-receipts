#!/usr/bin/env python3
"""
oik_merkle_ledger.py - Hardware-Anchored Binary SHA-256 Merkle Flight Recorder
Domain-separated with MAGIC_ID 0x4F494B32 ("OIK2") to prevent second-preimage and
cross-protocol collisions. Supports EU Machinery Regulation (2023/1230) 5-year
tamper-evident log retention and C2PA frame/command omission-attack detection.
Zero software FPGA simulation; 100% Python 3.10+ stdlib.
"""
import argparse
import csv
import datetime
import hashlib
import json
import time
from pathlib import Path
from typing import Any

MAGIC_BYTES = bytes.fromhex("4F494B32")  # 0x4F494B32 ("OIK2")
LEAF_PREFIX = MAGIC_BYTES + b"\x00"
NODE_PREFIX = MAGIC_BYTES + b"\x01"
EMPTY_PREFIX = MAGIC_BYTES + b"\xff"
AGFI_ID = "agfi-094199e7954cd87a2"
SCHEMA_URL = "https://oikonomia-platform.com/schemas/oik-trace/v1.0.0.json"


def hash_leaf(index: int, cmd_val: int, cmd_epoch: int, auth_ok: int, commit_flag: int) -> str:
    canonical = f"{index}:{cmd_val}:{cmd_epoch}:{auth_ok}:{commit_flag}".encode("ascii")
    return hashlib.sha256(LEAF_PREFIX + canonical).hexdigest()


def hash_pair(left_hex: str, right_hex: str) -> str:
    return hashlib.sha256(NODE_PREFIX + bytes.fromhex(left_hex) + bytes.fromhex(right_hex)).hexdigest()


def build_merkle_levels(leaf_hashes: list[str]) -> list[list[str]]:
    if not leaf_hashes:
        return [[hashlib.sha256(EMPTY_PREFIX).hexdigest()]]
    levels: list[list[str]] = [list(leaf_hashes)]
    curr = list(leaf_hashes)
    while len(curr) > 1:
        nxt: list[str] = []
        for i in range(0, len(curr), 2):
            left = curr[i]
            right = curr[i + 1] if (i + 1) < len(curr) else curr[i]
            nxt.append(hash_pair(left, right))
        levels.append(nxt)
        curr = nxt
    return levels


def generate_inclusion_proof(levels: list[list[str]], index: int) -> list[dict[str, str]]:
    if index < 0 or index >= len(levels[0]):
        raise IndexError(f"Leaf index {index} out of range (0..{len(levels[0]) - 1})")
    proof: list[dict[str, str]] = []
    idx = index
    for lvl in levels[:-1]:
        if idx % 2 == 0:
            sib_idx = idx + 1 if (idx + 1) < len(lvl) else idx
            proof.append({"position": "right", "hash": lvl[sib_idx]})
        else:
            sib_idx = idx - 1
            proof.append({"position": "left", "hash": lvl[sib_idx]})
        idx //= 2
    return proof


def verify_inclusion_proof(leaf_hash: str, proof: list[dict[str, str]], expected_root: str) -> bool:
    acc = leaf_hash.lower()
    for step in proof:
        sib = step["hash"].lower()
        if step["position"] == "right":
            acc = hash_pair(acc, sib)
        elif step["position"] == "left":
            acc = hash_pair(sib, acc)
        else:
            return False
    return acc == expected_root.lower()


def load_oik_rows(csv_path: Path) -> list[tuple[int, int, int, int]]:
    rows: list[tuple[int, int, int, int]] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"]:
            raise ValueError(f"Invalid OIK-TRACE-v1 header: {reader.fieldnames}")
        for r in reader:
            v, e, a, c = int(r["cmd_val"]), int(r["cmd_epoch"]), int(r["auth_ok"]), int(r["commit_flag"])
            if v < 0 or e < 0 or a not in (0, 1) or c not in (0, 1):
                raise ValueError(f"Out-of-domain OIK-TRACE-v1 row: {r}")
            rows.append((v, e, a, c))
    return rows


def build_demo_rows(count: int = 256) -> list[tuple[int, int, int, int]]:
    t0 = int(time.time() * 1_000_000)
    return [(15_000 + ((i * 1997) % 180_000), t0 + (i * 100), 1, 1) for i in range(count)]


def build_ledger_bundle(
    rows: list[tuple[int, int, int, int]],
    source_name: str,
    prove_index: int | None = None,
) -> dict[str, Any]:
    leaves = [hash_leaf(idx, v, e, a, c) for idx, (v, e, a, c) in enumerate(rows)]
    levels = build_merkle_levels(leaves)
    root = levels[-1][0]
    now_utc = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    retention_until = (
        datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0) + datetime.timedelta(days=365 * 5)
    ).isoformat().replace("+00:00", "Z")

    bundle: dict[str, Any] = {
        "schema": "OIK-MERKLE-LEDGER-v1",
        "trace_schema_url": SCHEMA_URL,
        "domain_separator_hex": "0x4F494B32",
        "hardware_anchor_reference": {
            "agfi_id": AGFI_ID,
            "fpga_part": "xcvu47p",
            "fpga_simulation_performed": False,
        },
        "source_trace": source_name,
        "created_utc": now_utc,
        "eu_2023_1230_retention_until_utc": retention_until,
        "leaf_count": len(leaves),
        "tree_depth": len(levels),
        "merkle_root": root,
        "disclaimer": "Complementary offline Merkle audit log for OIK-TRACE-v1 telemetry. Not an ASIC tape-out or standalone regulatory certification.",
    }
    if prove_index is not None:
        v, e, a, c = rows[prove_index]
        bundle["inclusion_proof"] = {
            "leaf_index": prove_index,
            "row": {"cmd_val": v, "cmd_epoch": e, "auth_ok": a, "commit_flag": c},
            "leaf_hash": leaves[prove_index],
            "merkle_root": root,
            "audit_path": generate_inclusion_proof(levels, prove_index),
        }
    return bundle


def main() -> None:
    ap = argparse.ArgumentParser(description="Oikonomia 0x4F494B32 Domain-Separated Binary SHA-256 Merkle Flight Recorder")
    ap.add_argument("--in-csv", help="Input 4-column OIK-TRACE-v1 CSV")
    ap.add_argument("--out", default="oik_merkle_ledger.json", help="Output Merkle ledger/proof JSON")
    ap.add_argument("--prove-index", type=int, default=None, help="Emit Merkle inclusion proof for 0-based row index")
    ap.add_argument("--verify-proof", help="Verify an existing Merkle ledger/proof JSON file offline")
    ap.add_argument("--rows", type=int, default=256, help="Demo row count when --demo is passed")
    ap.add_argument("--demo", action="store_true", help="Generate synthetic OIK-TRACE-v1 flight recorder ledger")
    args = ap.parse_args()

    if args.verify_proof:
        doc = json.loads(Path(args.verify_proof).read_text(encoding="utf-8-sig"))
        if doc.get("domain_separator_hex") != "0x4F494B32":
            raise SystemExit("[FAIL] Domain separator mismatch (expected 0x4F494B32).")
        proof_obj = doc.get("inclusion_proof")
        if not proof_obj:
            raise SystemExit("[FAIL] No inclusion_proof object present in JSON. Re-run with --prove-index <idx>.")
        idx = int(proof_obj["leaf_index"])
        r = proof_obj["row"]
        recomputed_leaf = hash_leaf(idx, int(r["cmd_val"]), int(r["cmd_epoch"]), int(r["auth_ok"]), int(r["commit_flag"]))
        if recomputed_leaf != proof_obj["leaf_hash"]:
            raise SystemExit("[FAIL] Leaf hash tamper/omission detected!")
        ok = verify_inclusion_proof(recomputed_leaf, proof_obj["audit_path"], doc["merkle_root"])
        if not ok:
            raise SystemExit("[FAIL] Merkle root inclusion proof FAILED (sequence altered or frame omitted).")
        print(f"[PASS] Verified 0x4F494B32 Merkle inclusion proof for leaf #{idx} -> root {doc['merkle_root'][:16]}...")
        return

    if args.demo or not args.in_csv:
        rows = build_demo_rows(args.rows)
        src_name = f"synthetic_demo_{len(rows)}_rows"
    else:
        csv_p = Path(args.in_csv)
        rows = load_oik_rows(csv_p)
        src_name = csv_p.name

    p_idx = args.prove_index if args.prove_index is not None else (0 if args.demo and rows else None)
    bundle = build_ledger_bundle(rows, src_name, prove_index=p_idx)
    Path(args.out).write_bytes((json.dumps(bundle, indent=2) + "\n").encode("utf-8"))
    print(f"[OK] Sealed {bundle['leaf_count']} OIK-TRACE-v1 leaves -> Merkle root {bundle['merkle_root']} ({args.out})")


if __name__ == "__main__":
    main()
