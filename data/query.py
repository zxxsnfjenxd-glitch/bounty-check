#!/usr/bin/env python3
"""Query bounties.csv — zero dependencies, Python 3.8+.

Examples:
  python3 query.py --currency USDC --kyc no --deposit no
  python3 query.py --currency USDC --registration no --payment verified
  python3 query.py --status watch --json
  python3 query.py --search slop --count
  python3 query.py --list-currencies
"""
import argparse
import csv
import json
import sys
from pathlib import Path

DEFAULT_CSV = Path(__file__).resolve().parent / "bounties.csv"
TRI = ("yes", "no", "unknown")
STATUSES = ("excluded", "watch", "closed", "paused")
PAYMENTS = ("verified", "none_found", "unknown")


def load_rows(path=DEFAULT_CSV):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def currency_tokens(value):
    return {t.strip().upper() for t in value.replace(";", "/").split("/") if t.strip()}


def filter_rows(rows, currency=None, kyc=None, deposit=None, registration=None,
                status=None, payment=None, search=None, min_max_usd=None):
    out = []
    for r in rows:
        if currency and currency.upper() not in currency_tokens(r["currency"]):
            continue
        if kyc and r["kyc_required"] != kyc:
            continue
        if deposit and r["deposit_required"] != deposit:
            continue
        if registration and r["registration_required"] != registration:
            continue
        if status and r["status"] != status:
            continue
        if payment and r["payment_record"] != payment:
            continue
        if search and search.lower() not in (r["platform"] + " " + r["project"] + " " + r["notes"]).lower():
            continue
        if min_max_usd is not None:
            try:
                if float(r["amount_max_usd"]) < min_max_usd:
                    continue
            except (TypeError, ValueError):
                continue  # unknown amount never passes a minimum filter
        out.append(r)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Filter the bounty dataset (bounties.csv).")
    ap.add_argument("--csv", default=str(DEFAULT_CSV), help="path to bounties.csv")
    ap.add_argument("--currency", help="exact currency token, e.g. USDC, USDT, BTC, XMR")
    ap.add_argument("--kyc", choices=TRI, help="kyc_required equals")
    ap.add_argument("--deposit", choices=TRI, help="deposit_required equals (deposit/entry fee/stake/bond)")
    ap.add_argument("--registration", choices=TRI, help="registration_required equals")
    ap.add_argument("--status", choices=STATUSES)
    ap.add_argument("--payment", choices=PAYMENTS, help="payment_record equals")
    ap.add_argument("--search", help="substring match on platform/project/notes (case-insensitive)")
    ap.add_argument("--min-max-usd", type=float, help="amount_max_usd >= value (unknown amounts excluded)")
    ap.add_argument("--json", action="store_true", help="output JSON array")
    ap.add_argument("--count", action="store_true", help="output only the match count")
    ap.add_argument("--list-currencies", action="store_true", help="list currency tokens with counts")
    args = ap.parse_args(argv)

    try:
        rows = load_rows(args.csv)
    except OSError as e:
        print(f"error: cannot read {args.csv}: {e}", file=sys.stderr)
        return 2

    if args.list_currencies:
        counts = {}
        for r in rows:
            for tok in currency_tokens(r["currency"]):
                counts[tok] = counts.get(tok, 0) + 1
        for tok in sorted(counts, key=lambda t: (-counts[t], t)):
            print(f"{tok}\t{counts[tok]}")
        return 0

    matched = filter_rows(rows, currency=args.currency, kyc=args.kyc, deposit=args.deposit,
                          registration=args.registration, status=args.status,
                          payment=args.payment, search=args.search,
                          min_max_usd=args.min_max_usd)
    if args.count:
        print(len(matched))
    elif args.json:
        print(json.dumps(matched, ensure_ascii=False, indent=2))
    else:
        for r in matched:
            print(f"{r['platform']} | {r['project']} | {r['currency']} {r['amount_text']} | "
                  f"kyc={r['kyc_required']} deposit={r['deposit_required']} "
                  f"reg={r['registration_required']} payment={r['payment_record']} "
                  f"status={r['status']} verified={r['verified_date']}")
        print(f"# {len(matched)} row(s)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
