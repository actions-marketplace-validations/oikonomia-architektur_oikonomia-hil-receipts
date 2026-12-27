#!/usr/bin/env python3
"""
c2pa_omission_seal.py - Dashcam, Bodycam & Creator "No-Delete" Evidence Seal
Maps a sequential stream of video/audio chunk SHA-256 hashes (or a --demo 60-second, 30-fps
1,800-frame dashcam clip) into strictly sequential `OIK-TRACE-v1` rows + a `0x4F494B32`
domain-separated binary Merkle root via `tools/oik_merkle_ledger.py`. Proves mathematically
that no intermediate frames were selectively deleted ("omission attack" defense).
"""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

_TOOLS_DIR = Path(__file__).resolve().parent
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))

import oik_merkle_ledger as merkle  # noqa: E402


def frame_sha_to_uint64(sha_hex: str) -> int:
    return int(sha_hex[:16], 16)


def generate_demo_dashcam_hashes(seconds: int = 60, fps: int = 30) -> list[str]:
    total_frames = seconds * fps
    return [hashlib.sha256(f"OIK-DASHCAM-DEMO-FRAME:{idx}".encode("ascii")).hexdigest() for idx in range(total_frames)]


def hashes_to_oik_rows(frame_hashes: list[str], fps: int = 30) -> list[tuple[int, int, int, int]]:
    step_us = max(1, int(round(1_000_000 / max(1, fps))))
    base_epoch = 1_700_000_000_000_000
    rows: list[tuple[int, int, int, int]] = []
    for idx, h in enumerate(frame_hashes):
        clean = h.strip().lower()
        if len(clean) != 64:
            raise ValueError(f"Frame {idx}: expected 64-char SHA-256 hex, got {h!r}")
        cmd_val = frame_sha_to_uint64(clean)
        cmd_epoch = base_epoch + (idx * step_us)
        rows.append((cmd_val, cmd_epoch, 1, 1))
    return rows


def verify_against_seal(seal_doc: dict, candidate_hashes: list[str], fps: int = 30) -> tuple[bool, str]:
    expected_count = int(seal_doc["frame_count"])
    if len(candidate_hashes) != expected_count:
        return False, f"OMISSION DETECTED: expected {expected_count} frames, found {len(candidate_hashes)} frames."
    rows = hashes_to_oik_rows(candidate_hashes, fps=fps)
    leaves = [merkle.hash_leaf(i, v, e, a, c) for i, (v, e, a, c) in enumerate(rows)]
    root = merkle.build_merkle_levels(leaves)[-1][0]
    if root != seal_doc["merkle_root"]:
        return False, f"TAMPER / REORDER DETECTED: Merkle root {root[:16]}... != sealed {seal_doc['merkle_root'][:16]}..."
    return True, "INTACT - Zero omitted or reordered frames."


def main() -> None:
    ap = argparse.ArgumentParser(description="Dashcam, Bodycam & Creator C2PA Omission-Attack Evidence Seal")
    ap.add_argument("--hashes-file", help="Newline-delimited file of sequential frame/chunk SHA-256 hex digests")
    ap.add_argument("--fps", type=int, default=30, help="Frame/chunk rate (default 30 fps)")
    ap.add_argument("--seconds", type=int, default=60, help="Demo clip length in seconds (default 60s = 1,800 frames)")
    ap.add_argument("--out-seal", default="c2pa_no_delete_seal.json", help="Output Merkle omission seal JSON")
    ap.add_argument("--out-csv", help="Optional path to also write the 4-column OIK-TRACE-v1 CSV")
    ap.add_argument("--verify-hashes", help="Verify a candidate hashes file against --out-seal")
    ap.add_argument("--demo", action="store_true", help="Seal a 60-second dashcam clip & run live 1-frame omission detection test")
    args = ap.parse_args()

    if args.verify_hashes:
        seal_doc = json.loads(Path(args.out_seal).read_text(encoding="utf-8-sig"))
        cand = [ln.strip() for ln in Path(args.verify_hashes).read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
        ok, msg = verify_against_seal(seal_doc, cand, fps=int(seal_doc.get("fps", args.fps)))
        if not ok:
            raise SystemExit(f"[FAIL] {msg}")
        print(f"[PASS] {msg} (Merkle root: {seal_doc['merkle_root'][:16]}...)")
        return

    if args.demo or not args.hashes_file:
        frame_hashes = generate_demo_dashcam_hashes(seconds=args.seconds, fps=args.fps)
        src_label = f"demo_dashcam_{args.seconds}s_{args.fps}fps"
    else:
        frame_hashes = [ln.strip() for ln in Path(args.hashes_file).read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
        src_label = Path(args.hashes_file).name

    rows = hashes_to_oik_rows(frame_hashes, fps=args.fps)
    if args.out_csv:
        with open(args.out_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
            w.writerows(rows)

    ledger = merkle.build_ledger_bundle(rows, src_label, prove_index=len(rows) // 2 if rows else None)
    seal = {
        "schema": "OIK-C2PA-OMISSION-SEAL-v1",
        "domain_separator_hex": "0x4F494B32",
        "hardware_anchor_agfi": "agfi-094199e7954cd87a2",
        "source_clip": src_label,
        "fps": args.fps,
        "frame_count": len(frame_hashes),
        "merkle_root": ledger["merkle_root"],
        "midpoint_inclusion_proof": ledger.get("inclusion_proof"),
    }
    Path(args.out_seal).write_bytes((json.dumps(seal, indent=2) + "\n").encode("utf-8"))
    print(f"[OK] Sealed {len(frame_hashes):,} sequential frames -> Merkle root {seal['merkle_root'][:16]}... ({args.out_seal})")

    if args.demo and len(frame_hashes) > 5:
        ok_intact, _ = verify_against_seal(seal, frame_hashes, fps=args.fps)
        assert ok_intact, "Intact stream failed self-verification!"
        tampered = frame_hashes[:50] + frame_hashes[51:]
        ok_omitted, reason = verify_against_seal(seal, tampered, fps=args.fps)
        assert not ok_omitted, "Omitted frame was not caught!"
        print(f"[PASS] Omission-attack self-check caught deleted frame #50: {reason}")


if __name__ == "__main__":
    main()
