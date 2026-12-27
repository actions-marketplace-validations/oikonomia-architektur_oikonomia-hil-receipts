#!/usr/bin/env python3
"""
family_mar_bill_check.py - Zero-PHI Offline Family Hospital-Bill & MAR Discrepancy Triage
100% offline, pure-stdlib local CSV reconciler helping everyday families and patient advocates
compare an itemized hospital medication bill (`--bill-csv`) against a Medication Administration
Record (`--mar-csv`). Deterministically flags:
  1. Billed-but-not-administered doses (or held/refused MAR statuses still charged)
  2. Duplicate billing timestamps / over-billed unit counts
  3. Timestamp mismatches exceeding the configured administration window
ZERO cloud upload, ZERO network calls, ZERO medical or legal advice claims.
"""
import argparse
import csv
import datetime
import json
from collections import defaultdict
from pathlib import Path

ADMINISTERED_STATUSES = {"given", "administered", "completed", "infused"}
UNADMINISTERED_STATUSES = {"held", "refused", "cancelled", "missed", "not given", "discontinued"}


def parse_ts_minutes(ts_str: str) -> int:
    clean = ts_str.strip().replace("Z", "")
    dt = datetime.datetime.fromisoformat(clean)
    return int(dt.timestamp() // 60)


def norm_med(code: str) -> str:
    return "".join(ch for ch in code.strip().upper() if ch.isalnum())


def load_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def demo_datasets() -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    mar = [
        {"med_code": "CEFTRIAXONE-1G", "timestamp": "2026-11-10T08:05:00", "qty": "1", "status": "GIVEN"},
        {"med_code": "ONDANSETRON-4MG", "timestamp": "2026-11-10T12:00:00", "qty": "1", "status": "HELD"},
        {"med_code": "ACETAMINOPHEN-650MG", "timestamp": "2026-11-10T14:00:00", "qty": "1", "status": "GIVEN"},
    ]
    bill = [
        {"med_code": "CEFTRIAXONE-1G", "timestamp": "2026-11-10T08:10:00", "qty": "1", "charge_usd": "185.00"},
        {"med_code": "CEFTRIAXONE-1G", "timestamp": "2026-11-10T08:10:00", "qty": "1", "charge_usd": "185.00"},
        {"med_code": "ONDANSETRON-4MG", "timestamp": "2026-11-10T12:05:00", "qty": "1", "charge_usd": "94.00"},
        {"med_code": "KETOROLAC-15MG", "timestamp": "2026-11-10T16:30:00", "qty": "1", "charge_usd": "142.00"},
        {"med_code": "ACETAMINOPHEN-650MG", "timestamp": "2026-11-10T19:45:00", "qty": "1", "charge_usd": "38.00"},
    ]
    return mar, bill


def reconcile(mar_rows: list[dict[str, str]], bill_rows: list[dict[str, str]], window_min: int = 60) -> dict:
    mar_by_med: dict[str, list[dict]] = defaultdict(list)
    for idx, r in enumerate(mar_rows, start=1):
        med = norm_med(r.get("med_code", r.get("medication", "")))
        status = r.get("status", "GIVEN").strip().lower()
        mar_by_med[med].append({
            "mar_row": idx,
            "ts_raw": r["timestamp"],
            "ts_min": parse_ts_minutes(r["timestamp"]),
            "qty": int(float(r.get("qty", "1"))),
            "status": status,
            "matched": False,
        })

    findings: list[dict] = []
    seen_bill_keys: set[tuple[str, str, str]] = set()
    flagged_usd = 0.0

    for b_idx, b in enumerate(bill_rows, start=1):
        med = norm_med(b.get("med_code", b.get("medication", "")))
        ts_raw = b["timestamp"].strip()
        ts_min = parse_ts_minutes(ts_raw)
        qty = int(float(b.get("qty", "1")))
        charge = float(b.get("charge_usd", b.get("amount_usd", "0")))
        dup_key = (med, ts_raw, f"{charge:.2f}")

        if dup_key in seen_bill_keys:
            flagged_usd += charge
            findings.append({
                "bill_row": b_idx,
                "type": "DUPLICATE_BILLING_LINE",
                "med_code": med,
                "billed_timestamp": ts_raw,
                "charge_usd": charge,
                "detail": "Identical medication, timestamp, and charge appears multiple times on itemized bill.",
            })
            continue
        seen_bill_keys.add(dup_key)

        candidates = mar_by_med.get(med, [])
        if not candidates:
            flagged_usd += charge
            findings.append({
                "bill_row": b_idx,
                "type": "BILLED_NOT_ON_MAR",
                "med_code": med,
                "billed_timestamp": ts_raw,
                "charge_usd": charge,
                "detail": "Medication billed on statement has zero matching entries in the MAR.",
            })
            continue

        unmatched = [c for c in candidates if not c["matched"]]
        if not unmatched:
            flagged_usd += charge
            findings.append({
                "bill_row": b_idx,
                "type": "EXCESS_BILLED_DOSES",
                "med_code": med,
                "billed_timestamp": ts_raw,
                "charge_usd": charge,
                "detail": "More doses billed than total administrations recorded on MAR.",
            })
            continue

        closest = min(unmatched, key=lambda c: abs(c["ts_min"] - ts_min))
        closest["matched"] = True
        delta_min = abs(closest["ts_min"] - ts_min)

        if closest["status"] in UNADMINISTERED_STATUSES or closest["status"] not in ADMINISTERED_STATUSES:
            flagged_usd += charge
            findings.append({
                "bill_row": b_idx,
                "type": "BILLED_FOR_UNADMINISTERED_DOSE",
                "med_code": med,
                "billed_timestamp": ts_raw,
                "charge_usd": charge,
                "detail": f"MAR row #{closest['mar_row']} status is '{closest['status'].upper()}' (not administered), yet dose was billed.",
            })
        elif delta_min > window_min or qty > closest["qty"]:
            flagged_usd += charge
            findings.append({
                "bill_row": b_idx,
                "type": "TIMESTAMP_OR_QTY_MISMATCH",
                "med_code": med,
                "billed_timestamp": ts_raw,
                "charge_usd": charge,
                "detail": f"Billed time differs by {delta_min} min from MAR ({closest['ts_raw']}) or billed qty ({qty}) > MAR qty ({closest['qty']}).",
            })

    return {
        "schema": "OIK-FAMILY-MAR-BILL-TRIAGE-v1",
        "offline_zero_cloud_upload": True,
        "mar_rows_checked": len(mar_rows),
        "bill_rows_checked": len(bill_rows),
        "discrepancies_flagged": len(findings),
        "total_questioned_charges_usd": round(flagged_usd, 2),
        "findings": findings,
        "disclaimer": (
            "100% offline administrative billing/MAR math check only. Zero PHI leaves your device. "
            "Does NOT constitute medical advice, clinical diagnosis, or legal advice. Request an itemized "
            "audit with your hospital billing department or visit https://oikonomia-platform.com/records."
        ),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="100% Offline Zero-PHI Family Hospital-Bill & MAR Discrepancy Triage")
    ap.add_argument("--mar-csv", help="Local MAR CSV (columns: med_code,timestamp,qty,status)")
    ap.add_argument("--bill-csv", help="Local itemized bill CSV (columns: med_code,timestamp,qty,charge_usd)")
    ap.add_argument("--window-min", type=int, default=60, help="Allowed MAR vs. bill timestamp tolerance in minutes")
    ap.add_argument("--out", help="Optional path to save local JSON discrepancy report")
    ap.add_argument("--demo", action="store_true", help="Run offline synthetic hospital bill vs. MAR reconciliation demo")
    args = ap.parse_args()

    if args.demo or not (args.mar_csv and args.bill_csv):
        mar_rows, bill_rows = demo_datasets()
    else:
        mar_rows = load_csv_rows(Path(args.mar_csv))
        bill_rows = load_csv_rows(Path(args.bill_csv))

    report = reconcile(mar_rows, bill_rows, window_min=args.window_min)
    print("=" * 76)
    print("OIKONOMIA OFFLINE FAMILY HOSPITAL-BILL & MAR DISCREPANCY CHECK (ZERO CLOUD)")
    print("=" * 76)
    print(f"MAR Entries Checked     : {report['mar_rows_checked']} | Itemized Bill Lines: {report['bill_rows_checked']}")
    print(f"Discrepancies Flagged   : {report['discrepancies_flagged']} | Questioned Charges : ${report['total_questioned_charges_usd']:,.2f}")
    for f in report["findings"]:
        print(f"  - [Row {f['bill_row']}] {f['type']} ({f['med_code']} | ${f['charge_usd']:,.2f}): {f['detail']}")
    print("-" * 76)
    print(f"Note: {report['disclaimer']}")
    print("=" * 76)

    if args.out:
        Path(args.out).write_bytes((json.dumps(report, indent=2) + "\n").encode("utf-8"))
        print(f"[OK] Wrote local offline discrepancy report -> {args.out}")


if __name__ == "__main__":
    main()
