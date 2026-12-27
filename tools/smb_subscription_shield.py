#!/usr/bin/env python3
"""
smb_subscription_shield.py - Main-Street SMB & Family "Zero-Junk-Fee" Offline CSV Reconciler
100% offline, zero-cloud statement auditor for small businesses, freelancers, and households.
Compares bank/card statement charges against approved vendor contracts to flag:
  1. Duplicate same-cycle vendor charges
  2. Stealth subscription price hikes exceeding contract rate
  3. Zombie charges after cancellation or unapproved junk-fee add-ons
Zero cloud upload; zero financial-advice claims.
"""
import argparse
import csv
import json
from pathlib import Path


def demo_data() -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    contracts = [
        {"vendor": "CLOUD-POS-LITE", "approved_usd": "49.00", "active": "true"},
        {"vendor": "LOCAL-ISP-FIBER", "approved_usd": "79.99", "active": "true"},
        {"vendor": "OLD-CRM-TRIAL", "approved_usd": "29.00", "active": "false"},
    ]
    statement = [
        {"vendor": "CLOUD-POS-LITE", "date": "2026-12-01", "amount_usd": "49.00"},
        {"vendor": "CLOUD-POS-LITE", "date": "2026-12-01", "amount_usd": "49.00"},   # Duplicate charge!
        {"vendor": "LOCAL-ISP-FIBER", "date": "2026-12-03", "amount_usd": "104.99"}, # Stealth +$25 junk-fee hike!
        {"vendor": "OLD-CRM-TRIAL", "date": "2026-12-05", "amount_usd": "99.00"},    # Billed after cancel!
        {"vendor": "UNKNOWN-SAAS-ADDON", "date": "2026-12-09", "amount_usd": "19.95"},
    ]
    return contracts, statement


def audit_subscriptions(contracts: list[dict[str, str]], statement: list[dict[str, str]]) -> dict:
    cmap = {
        "".join(c for c in r["vendor"].upper() if c.isalnum()): {
            "approved": float(r["approved_usd"]),
            "active": r.get("active", "true").strip().lower() == "true",
        }
        for r in contracts
    }
    seen: set[tuple[str, str, str]] = set()
    flags: list[dict] = []
    recoverable = 0.0

    for idx, tx in enumerate(statement, start=1):
        vkey = "".join(c for c in tx["vendor"].upper() if c.isalnum())
        amt = float(tx["amount_usd"])
        dt = tx["date"].strip()
        sig = (vkey, dt, f"{amt:.2f}")

        if sig in seen:
            recoverable += amt
            flags.append({"line": idx, "type": "DUPLICATE_CHARGE", "vendor": tx["vendor"], "overcharge_usd": amt})
            continue
        seen.add(sig)

        if vkey not in cmap:
            recoverable += amt
            flags.append({"line": idx, "type": "UNAPPROVED_VENDOR_OR_JUNK_FEE", "vendor": tx["vendor"], "overcharge_usd": amt})
            continue

        rule = cmap[vkey]
        if not rule["active"]:
            recoverable += amt
            flags.append({"line": idx, "type": "ZOMBIE_POST_CANCEL_CHARGE", "vendor": tx["vendor"], "overcharge_usd": amt})
        elif amt > rule["approved"] + 0.01:
            diff = round(amt - rule["approved"], 2)
            recoverable += diff
            flags.append({"line": idx, "type": "STEALTH_PRICE_HIKE", "vendor": tx["vendor"], "overcharge_usd": diff})

    return {
        "schema": "OIK-SMB-SUBSCRIPTION-SHIELD-v1",
        "offline_zero_cloud": True,
        "lines_checked": len(statement),
        "issues_flagged": len(flags),
        "estimated_recoverable_usd": round(recoverable, 2),
        "findings": flags,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Offline Main-Street SMB & Family Zero-Junk-Fee Subscription Shield")
    ap.add_argument("--contracts-csv", help="Approved vendor CSV (vendor,approved_usd,active)")
    ap.add_argument("--statement-csv", help="Statement CSV (vendor,date,amount_usd)")
    ap.add_argument("--out", help="Optional JSON report path")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    if args.demo or not (args.contracts_csv and args.statement_csv):
        contracts, statement = demo_data()
    else:
        with open(args.contracts_csv, encoding="utf-8-sig", newline="") as f1:
            contracts = list(csv.DictReader(f1))
        with open(args.statement_csv, encoding="utf-8-sig", newline="") as f2:
            statement = list(csv.DictReader(f2))

    rep = audit_subscriptions(contracts, statement)
    print(f"[PASS] SMB Subscription Shield: flagged {rep['issues_flagged']} junk/zombie charges (${rep['estimated_recoverable_usd']:.2f} recoverable)")
    if args.out:
        Path(args.out).write_bytes((json.dumps(rep, indent=2) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
