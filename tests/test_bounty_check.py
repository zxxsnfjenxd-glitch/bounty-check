import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bounty_check import (detect_stake_requirement, extract_bounty_amounts,
                          extract_competing_prs, parse_issue_url,
                          parse_url_list, rank_results, score, verdict)

NOW = datetime(2026, 12, 18, tzinfo=timezone.utc)


def repo(**kw):
    base = {"archived": False, "pushed_at": "2026-12-10T00:00:00Z"}
    base.update(kw)
    return base


def issue(**kw):
    base = {"state": "open", "assignees": [],
            "labels": [{"name": "💎 Bounty"}], "comments": 2}
    base.update(kw)
    return base


class TestParse(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(
            parse_issue_url("https://github.com/egoist/codepan/issues/63"),
            ("egoist", "codepan", 63))

    def test_bad(self):
        with self.assertRaises(ValueError):
            parse_issue_url("https://example.com/nope")


class TestScore(unittest.TestCase):
    def test_healthy_scores_high(self):
        pts, _ = score(repo(), issue(), now=NOW)
        self.assertGreaterEqual(pts, 90)
        self.assertEqual(verdict(pts)[0], "WORTH TRYING")

    def test_archived_is_skip(self):
        pts, findings = score(repo(archived=True), issue(), now=NOW)
        self.assertEqual(pts, 0)
        self.assertEqual(verdict(pts)[0], "SKIP")
        self.assertFalse(findings[0][0])

    def test_closed_is_skip(self):
        pts, _ = score(repo(), issue(state="closed"), now=NOW)
        self.assertLess(pts, 45)

    def test_stale_assigned_crowded_penalized(self):
        pts, _ = score(
            repo(pushed_at="2025-01-01T00:00:00Z"),
            issue(assignees=[{"login": "someone"}], labels=[], comments=50),
            now=NOW)
        self.assertLess(pts, 45)

    def test_bilingual_findings(self):
        _, findings = score(repo(), issue(), now=NOW)
        for ok, en, zh in findings:
            self.assertTrue(en and zh)


def xref(num, state="open", is_pr=True):
    src = {"number": num, "state": state}
    if is_pr:
        src["pull_request"] = {"url": "https://api.github.com/x"}
    return {"event": "cross-referenced", "source": {"issue": src}}


class TestCompetingPRs(unittest.TestCase):
    def test_extract_open_prs_only(self):
        events = [xref(875), xref(900, state="closed"),
                  xref(901, is_pr=False), {"event": "commented"},
                  xref(875)]  # duplicate
        self.assertEqual(extract_competing_prs(events), [875])

    def test_extract_empty(self):
        self.assertEqual(extract_competing_prs([]), [])
        self.assertEqual(extract_competing_prs(None), [])

    def test_one_competing_pr_penalized(self):
        base, _ = score(repo(), issue(), now=NOW, competing_prs=[])
        pts, findings = score(repo(), issue(), now=NOW, competing_prs=[875])
        self.assertEqual(base - pts, 40)
        self.assertIn("#875", findings[-1][1])

    def test_two_competing_prs_heavier(self):
        base, _ = score(repo(), issue(), now=NOW, competing_prs=[])
        pts, _ = score(repo(), issue(), now=NOW, competing_prs=[875, 1175])
        self.assertEqual(base - pts, 60)

    def test_unknown_competing_not_scored(self):
        pts, findings = score(repo(), issue(), now=NOW, competing_prs=None)
        self.assertGreaterEqual(pts, 90)
        self.assertFalse(any("PR" in f[1] for f in findings))


class TestAmounts(unittest.TestCase):
    def test_fiat_symbol_and_crypto(self):
        got = extract_bounty_amounts("Bounty: $100 or 50 USDC, bonus 0.5 ETH")
        self.assertEqual(
            [(a["amount"], a["currency"], a["crypto"]) for a in got],
            [(100.0, "USD", False), (50.0, "USDC", True),
             (0.5, "ETH", True)])

    def test_dedupe_and_commas(self):
        got = extract_bounty_amounts("$1,000 reward, yes $1000")
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["amount"], 1000.0)

    def test_none(self):
        self.assertEqual(extract_bounty_amounts("fix the bug please"), [])
        self.assertEqual(extract_bounty_amounts(""), [])
        self.assertEqual(extract_bounty_amounts(None), [])

    def test_amount_finding_in_score(self):
        _, findings = score(repo(), issue(title="[$25] fix it",
                                          body="paid in USDC: 25 USDC"),
                            now=NOW)
        joined = " ".join(f[1] for f in findings)
        self.assertIn("25 USD", joined)
        self.assertIn("25 USDC (crypto)", joined)

    def test_no_amount_finding_when_text_present(self):
        _, findings = score(repo(), issue(title="fix it", body="details"),
                            now=NOW)
        self.assertTrue(any("no amount" in f[1] for f in findings))


class TestStake(unittest.TestCase):
    def test_detect_en_and_zh(self):
        self.assertTrue(detect_stake_requirement(
            "A deposit is required before claiming."))
        self.assertTrue(detect_stake_requirement("label: fee-needed"))
        self.assertTrue(detect_stake_requirement("参与需要质押"))
        self.assertFalse(detect_stake_requirement("just fix the bug"))

    def test_stake_penalized(self):
        base, _ = score(repo(), issue(title="$10 fix"), now=NOW)
        pts, findings = score(
            repo(), issue(title="$10 fix", body="deposit required: 2 USDC"),
            now=NOW)
        self.assertEqual(base - pts, 30)
        self.assertTrue(any("押金" in f[2] for f in findings))


class TestBatchHelpers(unittest.TestCase):
    def test_parse_url_list(self):
        text = ("# candidates\n"
                "https://github.com/a/b/issues/1\n"
                "\n"
                "  https://github.com/c/d/issues/2  note\n")
        self.assertEqual(parse_url_list(text),
                         ["https://github.com/a/b/issues/1",
                          "https://github.com/c/d/issues/2"])

    def test_rank_best_first_errors_last(self):
        results = [{"score": 40}, {"score": None}, {"score": 90},
                   {"score": 40}]
        ranked = rank_results(results)
        self.assertEqual([r["score"] for r in ranked], [90, 40, 40, None])



class TestAiPolicy(unittest.TestCase):
    def test_banned_en_and_zh(self):
        from bounty_check import detect_ai_policy
        self.assertEqual(detect_ai_policy(
            "No AI-generated pull requests, please."), "banned")
        self.assertEqual(detect_ai_policy(
            "AI-generated contributions are not accepted."), "banned")
        self.assertEqual(detect_ai_policy(
            "禁止使用 AI 生成代码提交 PR"), "banned")

    def test_disclose_en_and_zh(self):
        from bounty_check import detect_ai_policy
        self.assertEqual(detect_ai_policy(
            "Please disclose any AI assistance in your PR."), "disclose")
        self.assertEqual(detect_ai_policy("使用 AI 需披露"), "disclose")

    def test_none_and_ban_wins_over_disclose(self):
        from bounty_check import detect_ai_policy
        self.assertIsNone(detect_ai_policy("fix the parser, $50 bounty"))
        self.assertIsNone(detect_ai_policy(None))
        self.assertEqual(detect_ai_policy(
            "No AI-generated PRs. Disclose AI use if any."), "banned")

    def test_banned_penalized_in_score(self):
        base, _ = score(repo(), issue(title="$10 fix"), now=NOW)
        pts, findings = score(
            repo(), issue(title="$10 fix",
                          body="No AI-generated contributions."),
            now=NOW)
        self.assertEqual(base - pts, 50)
        self.assertTrue(any("BANNED" in f[1] for f in findings))

    def test_disclose_not_penalized(self):
        base, _ = score(repo(), issue(title="$10 fix"), now=NOW)
        pts, findings = score(
            repo(), issue(title="$10 fix",
                          body="Please disclose AI assistance."),
            now=NOW)
        self.assertEqual(pts, base)
        self.assertTrue(any("disclosed" in f[1] for f in findings))

    def test_repo_description_scanned(self):
        pts, _ = score(
            repo(description="No AI-generated PRs accepted"),
            issue(title="$10 fix"), now=NOW)
        base, _ = score(repo(), issue(title="$10 fix"), now=NOW)
        self.assertEqual(base - pts, 50)


class TestTokenHeaders(unittest.TestCase):
    def test_no_token_no_auth_header(self):
        from bounty_check import build_headers
        self.assertNotIn("Authorization", build_headers())
        self.assertNotIn("Authorization", build_headers(None))

    def test_token_adds_bearer(self):
        from bounty_check import build_headers
        self.assertEqual(build_headers("abc123")["Authorization"],
                         "Bearer abc123")


if __name__ == "__main__":
    unittest.main()


class TestV04Fixes(unittest.TestCase):
    def test_url_host_anchored(self):
        for bad in ("https://evil.com/github.com/a/b/issues/1",
                    "https://github.com.evil.com/a/b/issues/1",
                    "https://github.com/a/b/pull/1"):
            with self.assertRaises(ValueError):
                parse_issue_url(bad)
        self.assertEqual(parse_issue_url("github.com/a/b/issues/7"), ("a", "b", 7))
        self.assertEqual(
            parse_issue_url("https://github.com/a/b/issues/7#issuecomment-1"),
            ("a", "b", 7))

    def test_amount_k_m_suffix(self):
        got = extract_bounty_amounts("Bounty: $5k or 2.5k USDC, pool 1M USDC")
        self.assertEqual([(a["amount"], a["currency"]) for a in got],
                         [(5000.0, "USD"), (2500.0, "USDC"), (1000000.0, "USDC")])
        # currency starting with M must not be eaten as a suffix
        got = extract_bounty_amounts("100 MATIC reward")
        self.assertEqual([(a["amount"], a["currency"]) for a in got],
                         [(100.0, "MATIC")])

    def test_stake_negation_not_flagged(self):
        for ok in ("No deposit required to participate.",
                   "A deposit is not required.",
                   "无需押金，直接提交即可",
                   "no staking needed here"):
            self.assertFalse(detect_stake_requirement(ok), ok)
        # negation for one thing must not hide a real requirement after it
        self.assertTrue(detect_stake_requirement(
            "No deposit required, but staking is required to claim."))
        self.assertTrue(detect_stake_requirement("deposit required: 2 USDC"))

    def test_ai_ban_negation_not_flagged(self):
        from bounty_check import detect_ai_policy
        self.assertIsNone(detect_ai_policy(
            "AI-generated contributions are not banned here."))
        self.assertIsNone(detect_ai_policy("No ban on AI-generated PRs."))
        self.assertEqual(detect_ai_policy(
            "AI-generated contributions are not accepted."), "banned")

    def test_pull_request_scored_as_skip(self):
        pts, findings = score(repo(), issue(pull_request={"url": "x"}), now=NOW)
        self.assertEqual(pts, 0)
        self.assertTrue(any("pull request" in f[1] for f in findings))

    def test_timeline_pagination(self):
        import bounty_check
        pages = {1: [{"event": "commented"}] * 100,
                 2: [xref(875)]}
        orig = bounty_check.fetch_json
        bounty_check.fetch_json = lambda url, token=None: pages[
            int(url.rsplit("page=", 1)[1])]
        try:
            events = bounty_check.fetch_timeline("a", "b", 1)
        finally:
            bounty_check.fetch_json = orig
        self.assertEqual(len(events), 101)
        self.assertEqual(extract_competing_prs(events), [875])


class TestAmountFormsAndStaleness(unittest.TestCase):
    def test_dollar_crypto_is_crypto_not_fiat(self):
        got = extract_bounty_amounts("$100 USDC bounty")
        self.assertEqual([(a["amount"], a["currency"], a["crypto"])
                          for a in got], [(100.0, "USDC", True)])

    def test_currency_first_amount(self):
        got = extract_bounty_amounts("USDC 100 reward, USDT $50 bonus")
        self.assertEqual([(a["amount"], a["currency"]) for a in got],
                         [(100.0, "USDC"), (50.0, "USDT")])

    def test_plain_dollar_still_fiat(self):
        got = extract_bounty_amounts("$100 bounty")
        self.assertEqual([(a["currency"], a["crypto"]) for a in got],
                         [("USD", False)])

    def test_stale_issue_penalized(self):
        fresh, _ = score(repo(), issue(
            updated_at="2026-12-15T00:00:00Z"), now=NOW)
        stale, findings = score(repo(), issue(
            updated_at="2025-01-01T00:00:00Z"), now=NOW)
        self.assertEqual(fresh - stale, 25)
        self.assertTrue(any("untouched" in f[1] for f in findings))

    def test_missing_updated_at_no_penalty(self):
        pts, _ = score(repo(), issue(), now=NOW)
        self.assertGreaterEqual(pts, 90)
