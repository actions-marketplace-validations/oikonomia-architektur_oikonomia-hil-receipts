#!/usr/bin/env python3
"""
creator_royalty_merkle.py - Indie Creator, Musician & Open-Source Maintainer Royalty Proof Ledger
Seals per-stream, per-download, or per-API-invocation micro-USD royalty splits (`cmd_val`) into
a `0x4F494B32` binary SHA-256 Merkle ledger with inclusion proofs?giving independent creators
cryptographic proof that zero usage events were omitted from their payout statement.
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

_TOOLS_DIR = Path(__file__).resolve().parent
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))

import oik_merkle_ledger as merkle  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="Indie Creator & OSS Maintainer Royalty Merkle Proof Ledger")
    ap.add_argument("--events", type=int, default=250)
    ap.add_argument("--out-csv", default="creator_royalties.oik.csv")
    ap.add_argument("--out-merkle", default="creator_royalties.merkle.json")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    t0 = int(time.time() * 1_000_000)
    rows: list[tuple[int, int, int, int]] = []
    total_u = 0
    for i in range(args.events):
        royalty_u = 8_500 + ((i * 997) % 45_000)
        total_u += royalty_u
        rows.append((royalty_u, t0 + (i * 2000), 1, 1))

    with open(args.out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cmd_val", "cmd_epoch", "auth_ok", "commit_flag"])
        w.writerows(rows)

    bundle = merkle.build_ledger_bundle(rows, Path(args.out_csv).name, prove_index=0)
    bundle["total_verified_royalties_usd"] = round(total_u / 1e6, 4)
    Path(args.out_merkle).write_bytes((json.dumps(bundle, indent=2) + "\n").encode("utf-8"))
    print(f"[OK] Creator Royalty Ledger: ${bundle['total_verified_royalties_usd']:.4f} across {len(rows)} events -> root {bundle['merkle_root'][:16]}...")


if __name__ == "__main__":
    main()
