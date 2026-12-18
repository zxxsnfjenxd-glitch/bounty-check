#!/usr/bin/env python3
"""Tests: python3 -m unittest test_query -v  (or python3 test_query.py)"""
import csv
import re
import unittest
from datetime import date
from pathlib import Path

import query

HERE = Path(__file__).resolve().parent
ROWS = query.load_rows(HERE / "bounties.csv")
COLUMNS = ["platform", "project", "currency", "amount_text", "amount_max_usd",
           "kyc_required", "deposit_required", "registration_required",
           "payment_record", "status", "verified_date", "notes"]


class TestDataset(unittest.TestCase):
    def test_at_least_50_rows(self):
        self.assertGreaterEqual(len(ROWS), 50)

    def test_schema(self):
        with open(HERE / "bounties.csv", newline="", encoding="utf-8") as f:
            self.assertEqual(next(csv.reader(f)), COLUMNS)
        for r in ROWS:
            self.assertEqual(set(r), set(COLUMNS))
            self.assertTrue(r["platform"] and r["project"] and r["currency"])

    def test_enums_and_dates(self):
        for r in ROWS:
            for col in ("kyc_required", "deposit_required", "registration_required"):
                self.assertIn(r[col], query.TRI, r)
            self.assertIn(r["status"], query.STATUSES, r)
            self.assertIn(r["payment_record"], query.PAYMENTS, r)
            date.fromisoformat(r["verified_date"])  # raises if invalid
            if r["amount_max_usd"]:
                self.assertGreaterEqual(float(r["amount_max_usd"]), 0)

    def test_no_duplicate_platform_project(self):
        keys = [(r["platform"].lower(), r["project"].lower()) for r in ROWS]
        self.assertEqual(len(keys), len(set(keys)))

    def test_no_replacement_chars(self):
        self.assertNotIn("\ufffd", (HERE / "bounties.csv").read_text(encoding="utf-8"))


class TestFilters(unittest.TestCase):
    def test_currency_exact_token(self):
        usdc = query.filter_rows(ROWS, currency="usdc")
        self.assertTrue(usdc)
        self.assertTrue(all("USDC" in query.currency_tokens(r["currency"]) for r in usdc))
        # USDT must not match a USDC query and vice versa
        self.assertTrue(all("USDT" in query.currency_tokens(r["currency"])
                            for r in query.filter_rows(ROWS, currency="USDT")))

    def test_kyc_deposit_registration(self):
        got = query.filter_rows(ROWS, currency="USDC", kyc="no", deposit="no", registration="no")
        self.assertTrue(got)
        for r in got:
            self.assertEqual((r["kyc_required"], r["deposit_required"], r["registration_required"]),
                             ("no", "no", "no"))

    def test_unknown_is_not_no(self):
        no_kyc = query.filter_rows(ROWS, kyc="no")
        self.assertTrue(all(r["kyc_required"] == "no" for r in no_kyc))
        self.assertLess(len(no_kyc), len(ROWS))

    def test_status_and_payment(self):
        watch = query.filter_rows(ROWS, status="watch", payment="verified")
        self.assertTrue(watch)
        self.assertTrue(all(r["status"] == "watch" and r["payment_record"] == "verified" for r in watch))

    def test_search_case_insensitive(self):
        self.assertTrue(query.filter_rows(ROWS, search="SLOP"))
        self.assertEqual(query.filter_rows(ROWS, search="zzz-no-such-thing-zzz"), [])

    def test_min_max_usd_excludes_unknown(self):
        got = query.filter_rows(ROWS, min_max_usd=1000)
        self.assertTrue(got)
        self.assertTrue(all(float(r["amount_max_usd"]) >= 1000 for r in got))

    def test_combined_filters_narrow(self):
        all_usdc = query.filter_rows(ROWS, currency="USDC")
        narrowed = query.filter_rows(ROWS, currency="USDC", status="watch")
        self.assertLess(len(narrowed), len(all_usdc))


class TestReadme(unittest.TestCase):
    def test_donation_addresses_present(self):
        readme = (HERE / "README.md").read_text(encoding="utf-8")
        self.assertIn("0xA1F1941506de0ba53f35EEF613EEB40AB5a38CAf", readme)
        self.assertIn("TDu5so5PQ1myMa8BCm77onFMkUWFXh3ie2", readme)

    def test_no_private_key_material(self):
        for name in ("README.md", "bounties.csv", "query.py"):
            text = (HERE / name).read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"(?i)private[_ ]?key\s*[:=]\s*\S+", text), name)
            self.assertIsNone(re.search(r"(?i)mnemonic\s*[:=]\s*\S+", text), name)


if __name__ == "__main__":
    unittest.main()
