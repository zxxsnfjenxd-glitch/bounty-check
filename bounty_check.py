#!/usr/bin/env python3
"""bounty-check: vet a GitHub issue before you spend hours on its bounty.

Checks (via the public GitHub API, no token needed):
  - repo archived?            (archived repos cannot accept PRs)
  - repo recently pushed?     (stale repos rarely merge)
  - issue still open?
  - already assigned?
  - bounty-ish labels present?
  - how crowded is the discussion?
  - bounty amount / currency mentioned? (crypto vs fiat)
  - stake / deposit required to participate? (a common trap)
  - open PRs already referencing the issue? (competing attempts)

Outputs a 0-100 score and a plain verdict, in English or Chinese.
Batch mode scores many issues and prints a ranked leaderboard.
Stdlib only. Usage:
    python3 bounty_check.py https://github.com/owner/repo/issues/123 [--zh] [--json]
    python3 bounty_check.py URL1 URL2 URL3 [--zh] [--json]   # ranked
    python3 bounty_check.py --file candidates.txt [--zh]     # one URL per line
"""
import argparse
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone

ISSUE_RE = re.compile(r"github\.com/([^/]+)/([^/]+)/issues/(\d+)")
BOUNTY_WORDS = ("bounty", "reward", "paid", "💎", "💰", "$")

CRYPTO = {"BTC", "ETH", "USDC", "USDT", "SOL", "DAI", "MATIC", "POL",
          "ARB", "OP", "BNB", "XRP", "DOGE", "LTC", "NEAR", "AVAX"}
FIAT = {"USD", "EUR", "GBP", "CNY", "JPY", "INR"}
SYMBOLS = {"$": "USD", "€": "EUR", "£": "GBP", "¥": "CNY"}
# "$100" / "€50.5"  and  "100 USDC" / "0.5 ETH" / "100 dollars"
_AMOUNT_RE = re.compile(
    r"(?P<sym>[$€£¥])\s?(?P<sym_amt>\d[\d,]*(?:\.\d+)?)"
    r"|(?P<amt>\d[\d,]*(?:\.\d+)?)\s?(?P<cur>"
    + "|".join(sorted(CRYPTO | FIAT)) + r"|dollars?)\b",
    re.IGNORECASE)
_STAKE_RE = re.compile(
    r"\b(stake|staking|deposit)\b[^.\n]{0,40}\b(required|must|need|fee)\b"
    r"|\b(required|must|need)\b[^.\n]{0,40}\b(stake|deposit)\b"
    r"|fee-needed|押金|质押|保证金",
    re.IGNORECASE)


def extract_bounty_amounts(text: str) -> list:
    """Amounts mentioned in issue title/body/labels. Pure function.

    Returns [{"amount": float, "currency": str, "crypto": bool}],
    de-duplicated, in order of appearance. Heuristic: any amount
    mentioned is reported; the caller decides if it is the bounty.
    """
    out, seen = [], set()
    for m in _AMOUNT_RE.finditer(text or ""):
        if m.group("sym"):
            currency = SYMBOLS[m.group("sym")]
            amount = float(m.group("sym_amt").replace(",", ""))
        else:
            cur = m.group("cur").upper()
            currency = "USD" if cur.startswith("DOLLAR") else cur
            amount = float(m.group("amt").replace(",", ""))
        key = (amount, currency)
        if key in seen or amount <= 0:
            continue
        seen.add(key)
        out.append({"amount": amount, "currency": currency,
                    "crypto": currency in CRYPTO})
    return out


def detect_stake_requirement(text: str) -> bool:
    """True if the text demands a stake/deposit to participate.

    Learned the hard way: some bounty bots close your PR unless you
    pay a deposit within an hour. Pure function.
    """
    return bool(_STAKE_RE.search(text or ""))


def parse_url_list(text: str) -> list:
    """Issue URLs from a file body: one per line, '#' comments, blanks ok."""
    urls = []
    for line in (text or "").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            urls.append(line.split()[0])
    return urls


def rank_results(results: list) -> list:
    """Sort batch results best-first; errors (score None) go last."""
    return sorted(results,
                  key=lambda r: (r.get("score") is None,
                                 -(r.get("score") or 0)))


def parse_issue_url(url: str):
    m = ISSUE_RE.search(url)
    if not m:
        raise ValueError(f"not a GitHub issue URL: {url}")
    return m.group(1), m.group(2), int(m.group(3))


def days_since(iso: str, now=None) -> int:
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    now = now or datetime.now(timezone.utc)
    return max(0, (now - dt).days)


def extract_competing_prs(events) -> list:
    """Open PR numbers cross-referencing the issue, from timeline events.

    Pure function. A merged/closed PR no longer competes; an open one
    usually means someone already solved it (learned the hard way:
    charter#872 already had PR #875 when we submitted a duplicate).
    """
    prs = []
    for e in events or []:
        if e.get("event") != "cross-referenced":
            continue
        src = (e.get("source") or {}).get("issue") or {}
        if "pull_request" not in src:
            continue
        if src.get("state") != "open":
            continue
        num = src.get("number")
        if isinstance(num, int) and num not in prs:
            prs.append(num)
    return prs


def score(repo: dict, issue: dict, now=None, competing_prs=None):
    """Return (score 0-100, list of (ok, en, zh) findings). Pure function."""
    findings = []
    pts = 100

    if repo.get("archived"):
        pts -= 100
        findings.append((False, "repo is ARCHIVED - PRs cannot be opened",
                         "仓库已归档，无法提交 PR"))
    else:
        findings.append((True, "repo not archived", "仓库未归档"))

    pushed_days = days_since(repo["pushed_at"], now) if repo.get("pushed_at") else 9999
    if pushed_days <= 30:
        findings.append((True, f"repo pushed {pushed_days}d ago (active)",
                         f"仓库 {pushed_days} 天前有提交（活跃）"))
    elif pushed_days <= 180:
        pts -= 20
        findings.append((False, f"repo pushed {pushed_days}d ago (slow)",
                         f"仓库 {pushed_days} 天前有提交（偏慢）"))
    else:
        pts -= 45
        findings.append((False, f"repo pushed {pushed_days}d ago (likely stale)",
                         f"仓库 {pushed_days} 天前有提交（疑似停更）"))

    if issue.get("state") != "open":
        pts -= 100
        findings.append((False, "issue is closed", "issue 已关闭"))
    else:
        findings.append((True, "issue open", "issue 开放中"))

    assignees = issue.get("assignees") or []
    if assignees:
        pts -= 25
        names = ", ".join(a.get("login", "?") for a in assignees)
        findings.append((False, f"already assigned to {names}",
                         f"已被指派给 {names}"))
    else:
        findings.append((True, "not assigned", "无人认领"))

    labels = [l.get("name", "") for l in issue.get("labels") or []]
    if any(any(w in l.lower() for w in BOUNTY_WORDS) for l in labels):
        findings.append((True, f"bounty-like label: {labels}", f"有悬赏类标签：{labels}"))
    else:
        pts -= 15
        findings.append((False, "no bounty-like label - verify the reward is real",
                         "没有悬赏类标签，需核实奖金是否真实"))

    comments = issue.get("comments", 0)
    if comments >= 30:
        pts -= 15
        findings.append((False, f"{comments} comments (crowded / contested)",
                         f"{comments} 条评论（竞争激烈）"))
    elif comments >= 10:
        pts -= 5
        findings.append((False, f"{comments} comments (some competition)",
                         f"{comments} 条评论（有一定竞争）"))
    else:
        findings.append((True, f"{comments} comments (quiet)", f"{comments} 条评论（安静）"))

    text = " ".join([issue.get("title") or "", issue.get("body") or ""]
                    + labels)
    amounts = extract_bounty_amounts(text)
    if amounts:
        desc = ", ".join(
            f"{a['amount']:g} {a['currency']}"
            f"{' (crypto)' if a['crypto'] else ''}" for a in amounts)
        findings.append((True, f"amount mentioned: {desc}",
                         f"提及金额：{desc}"))
    elif issue.get("title") or issue.get("body"):
        findings.append((False,
                         "no amount found in title/body - verify payout",
                         "标题/正文未找到金额，需核实奖金"))
    if detect_stake_requirement(text):
        pts -= 30
        findings.append((False,
                         "stake/deposit required to participate (-30)",
                         "参与需押金/质押（-30）"))

    if competing_prs is not None:
        if competing_prs:
            pts -= 40 if len(competing_prs) == 1 else 60
            refs = ", ".join(f"#{n}" for n in competing_prs)
            findings.append((False,
                             f"{len(competing_prs)} open PR(s) already reference "
                             f"this issue: {refs} (competing attempt)",
                             f"已有 {len(competing_prs)} 个开放 PR 引用此 issue："
                             f"{refs}（已有竞争者）"))
        else:
            findings.append((True, "no open PR references this issue yet",
                             "尚无开放 PR 引用此 issue"))

    return max(0, min(100, pts)), findings


def verdict(pts: int):
    if pts >= 75:
        return ("WORTH TRYING", "值得一试")
    if pts >= 45:
        return ("RISKY - check manually", "有风险，需人工核实")
    return ("SKIP", "跳过")


def fetch_json(url: str):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "bounty-check/0.2",
    })
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def check_one(url: str) -> dict:
    """Fetch and score one issue; errors are captured, not raised."""
    try:
        owner, repo_name, num = parse_issue_url(url)
        repo = fetch_json(f"https://api.github.com/repos/{owner}/{repo_name}")
        issue = fetch_json(
            f"https://api.github.com/repos/{owner}/{repo_name}/issues/{num}")
        try:
            events = fetch_json(
                f"https://api.github.com/repos/{owner}/{repo_name}"
                f"/issues/{num}/timeline?per_page=100")
            competing = extract_competing_prs(events)
        except Exception:
            competing = None  # unknown; score without it rather than guess
        pts, findings = score(repo, issue, competing_prs=competing)
        en_v, zh_v = verdict(pts)
        text = " ".join([issue.get("title") or "", issue.get("body") or ""]
                        + [l.get("name", "") for l in issue.get("labels") or []])
        return {
            "url": url, "ref": f"{owner}/{repo_name}#{num}",
            "score": pts, "verdict": en_v, "verdict_zh": zh_v,
            "amounts": extract_bounty_amounts(text),
            "stake_required": detect_stake_requirement(text),
            "competing_prs": competing,
            "findings": [{"ok": ok, "en": en, "zh": zh}
                         for ok, en, zh in findings],
        }
    except Exception as e:
        return {"url": url, "ref": url, "score": None, "error": str(e)}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Vet GitHub bounty issues.")
    ap.add_argument("urls", nargs="*",
                    help="https://github.com/owner/repo/issues/N ...")
    ap.add_argument("--file", help="file with one issue URL per line")
    ap.add_argument("--zh", action="store_true", help="Chinese output")
    ap.add_argument("--json", action="store_true", help="JSON output")
    args = ap.parse_args(argv)

    urls = list(args.urls)
    if args.file:
        with open(args.file, encoding="utf-8") as fh:
            urls += parse_url_list(fh.read())
    if not urls:
        ap.error("give at least one issue URL or --file")

    results = rank_results([check_one(u) for u in urls])
    lang = "zh" if args.zh else "en"

    if args.json:
        print(json.dumps(results[0] if len(results) == 1 else results,
                          ensure_ascii=False, indent=2))
        return 0

    if len(results) == 1:
        r = results[0]
        if r["score"] is None:
            print(f"{r['url']}  ERROR: {r['error']}")
            return 1
        print(f"{r['ref']}  score={r['score']}/100  "
              f"{r['verdict_zh'] if args.zh else r['verdict']}")
        for f in r["findings"]:
            print(f"  {'✓' if f['ok'] else '✗'} {f[lang]}")
        return 0

    # Batch: ranked leaderboard, best first.
    print("排行榜（分数从高到低）" if args.zh else "Leaderboard (best first)")
    for i, r in enumerate(results, 1):
        if r["score"] is None:
            print(f"{i:>2}. ERROR  {r['url']}  ({r['error']})")
            continue
        amounts = ", ".join(f"{a['amount']:g} {a['currency']}"
                            for a in r["amounts"]) or "-"
        print(f"{i:>2}. {r['score']:>3}/100  {r['ref']}  "
              f"[{amounts}]  "
              f"{r['verdict_zh'] if args.zh else r['verdict']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
