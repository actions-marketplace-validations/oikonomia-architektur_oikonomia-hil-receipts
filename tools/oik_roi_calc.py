#!/usr/bin/env python3
"""
oik_roi_calc.py - Self-Serve Actuarial Insurance Credit & Stripe ACH Margin ROI Calculator
Models two deterministic commercial levers for CFOs, risk managers, and audit partners:
  1. Liability Insurance Premium Credits: 15% conservative / 27% full safe-stop credit payback
     against a $1,500 Retail ($1,200 Wholesale) Certified AWS F2 HIL Replay or $25K-$75K CI/CD tier.
  2. Payment Rail Fee Optimization: Stripe ACH Direct Debit (0.8% capped at $5.00) vs.
     standard Credit Card processing (2.9% + $0.30) across single replays and enterprise contracts.
"""
import argparse
import json
from pathlib import Path

GATE_URL = "https://oikonomia-platform.com/silicon#oik-browser-gate"
FALLBACK_STRIPE = "https://buy.stripe.com/14A28r6oyfzzdXL2dDb7y02"
CONTACT_EMAIL = "contact@oikonomia-platform.com"
AWS_F2_ONDEMAND_COGS = 0.1984


def card_fee(amount_usd: float) -> float:
    return round((amount_usd * 0.029) + 0.30, 2)


def ach_fee(amount_usd: float) -> float:
    return round(min(5.00, amount_usd * 0.008), 2)


def compute_roi(annual_premium_usd: float, replays_per_year: int, contract_usd: float, wholesale: bool) -> dict:
    unit_price = 1200.0 if wholesale else 1500.0
    annual_hil_spend = contract_usd if contract_usd > 0 else (unit_price * replays_per_year)

    credit_15 = round(annual_premium_usd * 0.15, 2)
    credit_27 = round(annual_premium_usd * 0.27, 2)
    net_savings_15 = round(credit_15 - annual_hil_spend, 2)
    net_savings_27 = round(credit_27 - annual_hil_spend, 2)
    payback_days_15 = round((annual_hil_spend / credit_15) * 365.0, 1) if credit_15 > 0 else 0.0
    payback_days_27 = round((annual_hil_spend / credit_27) * 365.0, 1) if credit_27 > 0 else 0.0

    tx_amount = contract_usd if contract_usd > 0 else unit_price
    tx_count = 1 if contract_usd > 0 else replays_per_year
    total_card_fees = round(card_fee(tx_amount) * tx_count, 2)
    total_ach_fees = round(ach_fee(tx_amount) * tx_count, 2)
    ach_fee_savings = round(total_card_fees - total_ach_fees, 2)

    gross_rev = tx_amount * tx_count
    total_aws_cogs = round(AWS_F2_ONDEMAND_COGS * max(1, replays_per_year), 4)
    net_margin_ach_pct = round(((gross_rev - total_ach_fees - total_aws_cogs) / gross_rev) * 100.0, 3) if gross_rev else 0.0
    net_margin_card_pct = round(((gross_rev - total_card_fees - total_aws_cogs) / gross_rev) * 100.0, 3) if gross_rev else 0.0

    return {
        "inputs": {
            "annual_liability_premium_usd": annual_premium_usd,
            "replays_per_year": replays_per_year,
            "tier": "WHOLESALE_PARTNER_1200" if wholesale else ("ENTERPRISE_CONTRACT" if contract_usd > 0 else "RETAIL_SELF_SERVE_1500"),
            "annual_oikonomia_spend_usd": annual_hil_spend,
        },
        "insurance_underwriting_roi": {
            "credit_15pct_usd": credit_15,
            "net_benefit_15pct_usd": net_savings_15,
            "payback_days_15pct": payback_days_15,
            "credit_27pct_usd": credit_27,
            "net_benefit_27pct_usd": net_savings_27,
            "payback_days_27pct": payback_days_27,
        },
        "payment_rail_comparison": {
            "stripe_card_2_9pct_plus_30c_usd": total_card_fees,
            "stripe_ach_0_8pct_capped_5usd": total_ach_fees,
            "ach_fee_savings_usd": ach_fee_savings,
            "aws_f2_ondemand_compute_cogs_usd": total_aws_cogs,
            "net_contribution_margin_card_pct": net_margin_card_pct,
            "net_contribution_margin_ach_pct": net_margin_ach_pct,
        },
        "order_links": {
            "self_serve_gate": GATE_URL,
            "fallback_stripe": FALLBACK_STRIPE,
            "wholesale_enterprise_ach": CONTACT_EMAIL,
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Oikonomia Actuarial Insurance (15%/27%) & Stripe ACH ROI Calculator")
    ap.add_argument("--annual-premium", type=float, default=85000.0, help="Annual robotics/AI/cyber liability premium (USD)")
    ap.add_argument("--replays", type=int, default=1, help="Certified AWS F2 HIL replays per year")
    ap.add_argument("--enterprise-contract", type=float, default=0.0, help="Optional annual Enterprise CI/CD contract (e.g. 25000 or 75000)")
    ap.add_argument("--wholesale", action="store_true", help="Use $1,200 wholesale partner pricing instead of $1,500 retail")
    ap.add_argument("--json-out", help="Optional path to save JSON ROI report")
    args = ap.parse_args()

    res = compute_roi(args.annual_premium, args.replays, args.enterprise_contract, args.wholesale)
    ins = res["insurance_underwriting_roi"]
    pay = res["payment_rail_comparison"]
    inp = res["inputs"]

    print("=" * 76)
    print("OIKONOMIA LAYER-0 | INSURANCE CREDIT (15% / 27%) & STRIPE ACH ROI SUMMARY")
    print("=" * 76)
    print(f"Annual Policy Premium   : ${inp['annual_liability_premium_usd']:,.2f} | Oikonomia Spend: ${inp['annual_oikonomia_spend_usd']:,.2f}")
    print(f"15% Underwriting Credit : ${ins['credit_15pct_usd']:,.2f}/yr -> Net Gain: ${ins['net_benefit_15pct_usd']:,.2f} (Payback: {ins['payback_days_15pct']} days)")
    print(f"27% Safe-Stop Credit    : ${ins['credit_27pct_usd']:,.2f}/yr -> Net Gain: ${ins['net_benefit_27pct_usd']:,.2f} (Payback: {ins['payback_days_27pct']} days)")
    print("-" * 76)
    print(f"Card Fee (2.9% + $0.30) : ${pay['stripe_card_2_9pct_plus_30c_usd']:,.2f} ({pay['net_contribution_margin_card_pct']}% net contribution)")
    print(f"Stripe ACH (0.8% <= $5) : ${pay['stripe_ach_0_8pct_capped_5usd']:,.2f} ({pay['net_contribution_margin_ach_pct']}% net contribution)")
    print(f"Stripe ACH Fee Savings  : ${pay['ach_fee_savings_usd']:,.2f} saved | AWS F2 Compute COGS: ${pay['aws_f2_ondemand_compute_cogs_usd']:.4f}")
    print(f"Self-Serve Storefront   : {GATE_URL} | ACH: {CONTACT_EMAIL}")
    print("=" * 76)

    if args.json_out:
        Path(args.json_out).write_bytes((json.dumps(res, indent=2) + "\n").encode("utf-8"))
        print(f"[OK] Saved JSON ROI model -> {args.json_out}")


if __name__ == "__main__":
    main()
