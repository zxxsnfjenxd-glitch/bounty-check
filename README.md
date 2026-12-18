# bounty-check

Vet a GitHub bounty issue in 5 seconds, before you spend hours on it.
5 秒筛掉不值得做的 GitHub 悬赏题，动手之前先查。

Born from real losses: a solved bounty whose repo turned out to be
archived (PR impossible), stale repos that never merge, issues already
crowded with competing attempts, and bounty bots that demand a deposit
before they let you participate.

源于真实踩坑：做完才发现仓库已归档（根本开不了 PR）、停更仓库永不合并、
已有竞争 PR 的题、以及要求先交押金才能参与的悬赏机器人。

## Usage / 用法

```bash
# single issue / 单个 issue
python3 bounty_check.py https://github.com/owner/repo/issues/123
python3 bounty_check.py https://github.com/owner/repo/issues/123 --zh
python3 bounty_check.py https://github.com/owner/repo/issues/123 --json

# batch: ranked leaderboard, best first / 批量：排行榜，分数从高到低
python3 bounty_check.py URL1 URL2 URL3 --zh
python3 bounty_check.py --file candidates.txt --json   # one URL per line, '#' = comment
```

No dependencies, no token needed (public GitHub API; unauthenticated
rate limit applies — batch mode uses ~3 requests per issue).
Python 3.9+.

零依赖、无需 token（公开 GitHub API，有未认证限流；批量模式每个
issue 约 3 次请求）。Python 3.9+。

## What it checks / 检查项

| Check / 检查 | Why / 原因 |
|---|---|
| Repo archived / 仓库归档 | Archived repos cannot accept PRs at all / 归档仓库无法提交 PR |
| Last push age / 最近提交 | Stale repos rarely review or merge / 停更仓库很少合并 |
| Issue open / issue 开放 | Closed = bounty gone / 关闭即悬赏失效 |
| Assignees / 已被指派 | Already claimed = likely wasted work / 已有人认领多半白干 |
| Bounty-like labels / 悬赏标签 | No label = verify the reward actually exists / 无标签需核实奖金 |
| Comment count / 评论数 | Crowded issues usually have competing PRs / 热闹的题通常已有竞争者 |
| Amount & currency / 金额与币种 | Extracts `$100`, `$5k`, `50 USDC`, `2.5k USDC`, `0.5 ETH`, `$100 USDC`（判加密非美元）, `USDC 100`… from title/body/labels, flags crypto vs fiat; no amount found = verify payout / 从标题/正文/标签提取金额并区分加密货币与法币；找不到金额需核实 |
| Stake / deposit required / 押金质押 | Some bots close your PR unless you pay a deposit first (-30) / 有些机器人要求先交押金否则关 PR（-30） |
| Open PRs referencing the issue / 竞争 PR | Someone already solved it; a duplicate PR rarely wins (1 PR: -40, 2+: -60). Timeline is paginated (up to 500 events) so late cross-references are not missed / 已有人做完，重复 PR 很难赢（1 个 -40，2 个以上 -60）；时间线分页拉取（至多 500 条），靠后的引用不会漏 |
| PR passed as issue / 误传 PR | The issues API also returns PRs; a PR number scores 0 / issues API 也会返回 PR，传 PR 编号直接 0 分 |
| AI-contribution policy / AI 贡献政策 | Some repos ban AI-generated PRs outright (-50) or require disclosure; scanned from issue text + repo description (not CONTRIBUTING.md, so no mention ≠ allowed) / 有些仓库明文禁止 AI 生成 PR（-50）或要求披露；只扫 issue 文本与仓库描述，不扫 CONTRIBUTING.md，没提及不等于允许 |

Output: a 0–100 score plus a verdict — `WORTH TRYING` / `RISKY` / `SKIP`
（值得一试 / 有风险 / 跳过）. Batch mode prints a ranked leaderboard;
`--json` gives a single object for one URL, an array (best first) for many.

输出 0–100 分与结论。批量模式输出排行榜；`--json` 单个返回对象、
多个返回按分数排序的数组。单个 issue 失败不会中断整批，错误排在最后；
重复 URL 自动去重省限流；全部检查失败时退出码为 1（方便 cron 告警），
否则为 0。否定句不会误报："no deposit required"/"无需押金" 不扣押金分，
"AI contributions are not banned" 不判 AI 禁令。

## Bonus dataset / 附带数据集

[`data/`](data/) — a 196-row snapshot (verified 2026-12-18) of
crypto-paying bounty programs/platforms with payout currency, KYC,
deposit, registration and verified-payment fields, plus a zero-dep
filter CLI: `python3 data/query.py --currency USDC --kyc no --deposit no`.
Snapshot, not live data — re-verify before chasing anything. See
[`data/README.md`](data/README.md).

附带 196 行加密悬赏数据集（2026-12-18 核实快照，非实时）：付款币种、
KYC、押金、注册门槛、真实付款记录，带零依赖查询脚本。

## Tests / 测试

```bash
python3 -m unittest discover -s tests -v   # 40 tests
```

## Roadmap

- Check bounty platform funding (IssueHunt / Algora badges)
- Also scan CONTRIBUTING.md for the AI-contribution policy

## Support / Donations 捐赠支持

If this tool saved you time or money, a crypto tip is welcome — it
funds further maintenance. / 如果这个工具帮你省了时间或钱，欢迎加密
货币打赏，支持后续维护。

- **USDC / USDT on Base** (EVM): `0xA1F1941506de0ba53f35EEF613EEB40AB5a38CAf`
- **USDT on TRON (TRC-20)**: `TDu5so5PQ1myMa8BCm77onFMkUWFXh3ie2`

Please double-check the chain before sending — funds sent on the
wrong chain may be unrecoverable. / 发送前请核对链，错链转账可能
无法找回。

## License

MIT
