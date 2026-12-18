# bounty-check — 发布包（未发布 / NOT PUBLISHED）

> 本文件只是发布前的准备材料。未经用户批准，不推送、不建仓、不发布。

## GitHub 仓库建议

- **仓库名**：`bounty-check`
- **Description（英文，GitHub 上限 350 字符）**：
  `Vet a GitHub bounty issue in 5 seconds: archived/stale repos, competing PRs, stake/deposit traps, bounty amount & currency (crypto vs fiat). 0-100 score + verdict, batch leaderboard, EN/中文, stdlib only.`
- **Topics**：`github` `bounty` `open-source` `cli` `python` `crypto-bounty`
  `issue-triage` `developer-tools` `no-dependencies`
- **License**：MIT（已有 LICENSE）
- **默认分支**：`main`；建议开启 Issues，关闭 Wiki/Projects（小工具用不上）

## 发布说明 / Release notes（v0.2.0 草稿）

### bounty-check v0.2.0

Vet a GitHub bounty issue before you spend hours on it — now in batch.

**New**
- **Batch mode + leaderboard**: pass multiple URLs or `--file candidates.txt`
  (one URL per line); results ranked best-first, per-issue errors captured
  instead of aborting the batch. `--json` returns an array for batches.
- **Amount & currency extraction**: finds `$100`, `50 USDC`, `0.5 ETH` etc.
  in title/body/labels and flags crypto vs fiat; warns when no amount is
  mentioned at all.
- **Stake/deposit trap detection** (-30): flags issues that demand a
  deposit/stake to participate (EN + 中文：押金/质押/保证金，`fee-needed`).

**Already in v0.1**
- Archived/stale repo, closed issue, assignees, bounty labels, comment
  crowding, and competing open PRs (1: -40, 2+: -60) via timeline
  cross-references. 0–100 score, EN/中文 verdicts, `--json`, stdlib only.

中文：批量扫描出排行榜；自动提取悬赏金额与币种（区分加密货币/法币）；
检测押金/质押陷阱（-30）。其余检查同 v0.1。

## CHANGELOG

### v0.2.0 — 2026-12-18（本地，未发布）
- 新增批量模式：多 URL / `--file`，排行榜输出，`--json` 数组
- 新增金额与币种提取（crypto 标记：BTC/ETH/USDC/USDT/SOL/DAI 等）
- 新增押金/质押要求检测（-30，中英双语关键词）
- 单个 `--json` 新增字段 `ref` / `verdict_zh` / `amounts` / `stake_required`（向后兼容）
- 测试 12 → 21，全部通过

### v0.1.0 — 2026-12-18（本地，未发布）
- 首版：归档/停更/关闭/指派/标签/评论数检查，0–100 打分，中英双语，`--json`
- 竞争 PR 检测（timeline cross-reference，1 个 -40 / 2 个以上 -60）

## 发布检查清单（发布前逐项确认，需用户批准后执行）

- [ ] 用户明确批准发布（建仓/推送）
- [ ] `python3 -m unittest discover -s tests -v` 全部通过（当前 21/21）
- [ ] 用真实 issue 实测：单个、批量、`--json`、`--zh` 各一次
- [ ] README 示例命令可直接复制运行；版本号与 User-Agent 一致（0.2）
- [ ] LICENSE 版权行确认（年份/署名是否要改）
- [ ] 仓库无敏感信息：无 token、无个人路径、无 `__pycache__`（加 `.gitignore`）
- [ ] 填 Description 与 Topics（见上）
- [ ] 打 tag `v0.2.0` 并贴上方发布说明
- [ ] 发布后回链检查：README 渲染、topics 生效、clone 后测试可跑
