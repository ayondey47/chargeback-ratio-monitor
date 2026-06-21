#!/usr/bin/env python3
"""Assess a merchant's chargeback ratio against network program thresholds.

Examples:
    python cli.py --transactions 10000 --chargebacks 120 --network visa
    python cli.py --transactions 5000 --chargebacks 160 --network mastercard --json
"""
import argparse
import json

from chargebacks import MerchantMonth, assess, transactions_to_next_tier


def main(argv=None):
    p = argparse.ArgumentParser(description="Chargeback ratio monitor.")
    p.add_argument("--transactions", type=int, required=True)
    p.add_argument("--chargebacks", type=int, required=True)
    p.add_argument("--network", default="visa", choices=["visa", "mastercard"])
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)

    try:
        month = MerchantMonth(args.transactions, args.chargebacks)
        result = assess(month, args.network)
        remedy = transactions_to_next_tier(month, args.network)
    except ValueError as exc:
        print(f"error: {exc}")
        return 2

    if remedy:
        result["breached_tier"] = remedy[0]
        result["clean_txns_to_exit"] = remedy[1]

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"network        : {result['network']}")
        print(f"ratio          : {result['ratio_pct']:.3f}%  "
              f"({result['chargebacks']}/{result['transactions']})")
        print(f"program tier   : {result['program_tier'] or 'none (compliant)'}")
        if remedy:
            print(f"to exit {remedy[0]}: need ~{remedy[1]:,} more clean txns "
                  f"this period")
    return 0 if result["compliant"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
