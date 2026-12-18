# Crypto Bounty Dataset / 加密悬赏数据集

A structured snapshot of crypto-paying bounty programs, platforms, and security
bounties — verified one by one on **2026-12-18** across 27 scan rounds — with the
fields that actually decide whether a bounty is worth chasing: payout currency,
KYC, deposit/entry fee, registration, and whether anyone has verifiably been paid.

加密悬赏结构化数据集：2026-12-18 共 27 轮逐个核实的平台/项目/安全赏记录，
重点字段是决定「值不值得做」的几项——付款币种、KYC、押金/入场费、注册门槛、
以及有没有可核实的真实付款记录。

- `bounties.csv` — the dataset (196 rows) / 数据集（196 行）
- `query.py` — zero-dependency filter CLI (Python 3.8+ stdlib only) / 零依赖查询脚本
- `test_query.py` — tests / 测试

## Quick start / 快速使用

```bash
python3 query.py --currency USDC --kyc no --deposit no --registration no
python3 query.py --currency USDC --status watch --payment verified
python3 query.py --search slop
python3 query.py --min-max-usd 1000 --json
python3 query.py --list-currencies
python3 -m unittest test_query -v
```

## Data dictionary / 数据字典

| Column | Meaning / 含义 |
|---|---|
| `platform` | Platform or channel (`Self-hosted` = project's own program, email/form report) / 平台或渠道（`Self-hosted` = 项目自营赏，邮件/表单报告） |
| `project` | Project / program / specific issue / 项目、计划或具体 issue |
| `currency` | Payout currency token(s), `/`-separated; `unknown` = not stated in source; `none` = explicitly no cash / 付款币种，`/` 分隔；`unknown`=来源未明示；`none`=明示无现金 |
| `amount_text` | Amount as stated in the source (tiers, pools, caps) / 来源原文金额（分档/奖池/上限） |
| `amount_max_usd` | Highest stated USD(-equivalent) figure, blank if unknown or non-USD-only; a cap/pool is **not** an expected payout / 最高明示美元（等值）数，未知或纯非美元则留空；上限/奖池**不等于**预期收入 |
| `kyc_required` | `yes` / `no` / `unknown` — identity verification required to claim / 领赏是否须身份验证 |
| `deposit_required` | `yes` / `no` / `unknown` — deposit, entry/submission fee, stake, bond, or token-holding gate / 是否须押金、入场/提交费、质押、保证金或持仓门槛 |
| `registration_required` | `yes` / `no` / `unknown` — platform account needed before submitting/claiming (a plain email or GitHub report counts as `no`) / 提交/领赏前是否须平台账号（纯邮件/GitHub 报告记 `no`） |
| `payment_record` | `verified` = concrete past payments found; `none_found` = looked, none found; `unknown` = not established either way / `verified`=找到具体付款记录；`none_found`=查过未找到；`unknown`=未确立 |
| `status` | `watch` = closest to viable / worth re-checking; `excluded` = fails at least one screen (see notes); `closed` / `paused` = program ended or suspended / `watch`=最接近可用、值得复查；`excluded`=至少一项不达标（见 notes）；`closed`/`paused`=已结束/暂停 |
| `verified_date` | Date this row was checked (snapshot date) / 核实日期（快照日） |
| `notes` | Why excluded / caveats, in Chinese, from the scan log / 排除原因与 caveat，中文，来自扫描记录 |

**`unknown` means unknown.** It is never silently treated as `no` — `query.py`
filters match exactly, so `--kyc no` returns only rows where no-KYC was
actually established. Rows were transcribed from the scan log only; nothing was
invented to fill a cell.

**`unknown` 就是未知**，不会被当成 `no`：`query.py` 精确匹配，`--kyc no`
只返回确实核实为无 KYC 的行。所有行只来自扫描记录，不编造填空。

## Caveats / 局限

- This is a **2026-12-18 snapshot**. Programs close, pause, add KYC, or run out
  of pool funds without notice. Re-verify terms on the official page before
  doing any work or submitting anything.
- `status=excluded` reflects one specific screen (crypto payout, no
  deposit/fee, no registration/KYC, public source, small scope, AI assistance
  disclosable). A program excluded here may be perfectly fine for you.
- Amounts are headline caps/pools/tiers as published; most real payouts are far
  below the cap, discretionary, or winner-take-all contests.
- Nothing here is financial or legal advice. Never test live/production systems
  without explicit authorization; follow each program's rules and disclose AI
  assistance where required.

- 这是 **2026-12-18 快照**。计划会关停、暂停、新增 KYC 或奖池耗尽且不另行通知；
  动手或提交前务必去官方页复核条款。
- `status=excluded` 是按一套特定筛选（加密付款、无押金/费用、无注册/KYC、
  公开源码、范围小、AI 辅助可披露）判的；被排除的计划对你可能完全可用。
- 金额是公布的上限/奖池/分档；真实付款通常远低于上限，且多为自由裁量或赢家制。
- 本数据集不构成财务/法律建议。未经明确授权不要测试线上/生产系统；
  遵守各计划规则，按要求披露 AI 辅助。

## Updating / 更新方法

1. Re-check a program on its official page (terms, currency, KYC/deposit/
   registration, pool status) and look for concrete payment evidence
   (tx hashes, paid lists, hall-of-fame with amounts).
2. Edit the row in `bounties.csv`: update fields, set `verified_date` to the
   re-check date, and put the reason for any status change in `notes`.
   Keep `unknown` where the official page does not say — do not guess.
3. New program: append one row (one row per program/issue; no duplicates).
4. Run `python3 -m unittest test_query -v` — schema, enums, dates, and
   duplicates are enforced by tests.
5. Suggested cadence: re-verify `watch` rows weekly, the rest monthly;
   bounty terms rot fast.

1. 去官方页复核（条款、币种、KYC/押金/注册、奖池状态），并找具体付款证据
   （交易哈希、已付名单、带金额的名人堂）。
2. 改 `bounties.csv` 对应行：更新字段，`verified_date` 改为复核日，
   状态变化原因写进 `notes`。官方页没说的保持 `unknown`，不要猜。
3. 新计划追加一行（一计划/一题一行，不重复）。
4. 跑 `python3 -m unittest test_query -v`（结构/枚举/日期/重复由测试把关）。
5. 建议节奏：`watch` 行每周复核，其余每月；悬赏条款烂得很快。

## Monetization / 变现路径

This dataset is released as a free, open snapshot. The plan, in order:

1. **Open-source lead generation + crypto donations** — publish the snapshot and
   `query.py` openly; users who save hours of dead-end scanning can donate in
   crypto (addresses below). Donations fund re-verification rounds.
2. **Paid updates** — a fresher, continuously re-verified edition (weekly
   `watch`-row re-checks, new-program alerts, dead-program removals) sold for a
   small crypto payment per update/seat.
3. **Filtering API** — a hosted query API over the maintained dataset
   (`currency / kyc / deposit / registration / payment_record` filters, JSON),
   priced per call in USDC (e.g. x402-style micropayments), for agents and
   bounty hunters who need current data programmatically.

本数据集以免费开源快照发布，变现顺序：

1. **开源引流 + 加密捐赠**——公开快照与 `query.py`；省下大量扫赏时间的用户
   可用加密货币捐赠（地址见下），捐赠用于支持后续复核轮次。
2. **付费更新**——持续复核版（每周复查 `watch` 行、新计划提醒、死计划下线），
   按更新/席位小额加密收费。
3. **筛选 API**——托管查询 API（按币种/KYC/押金/注册/付款记录过滤，JSON 返回），
   按次以 USDC 微支付（如 x402 风格），面向需要程序化最新数据的 agent 与猎手。

## Support / 捐赠支持

If this saved you time, donations in crypto are welcome. **Send only on the
matching chain** — assets sent on the wrong chain may be unrecoverable.

如果帮你省了时间，欢迎加密捐赠。**务必走对应链**——错链转账可能无法找回。

- USDC / USDT on Base (EVM): `0xA1F1941506de0ba53f35EEF613EEB40AB5a38CAf`
- USDT on TRON (TRC-20): `TDu5so5PQ1myMa8BCm77onFMkUWFXh3ie2`

Never send a private key or seed phrase to anyone — no legitimate bounty or
donation flow will ever ask for one. / 永远不要把私钥/助记词给任何人——
正规悬赏与捐赠流程永远不会索要。

## License / 许可

MIT (see `LICENSE`). Data snapshot compiled 2026-12-18; program names belong
to their owners. / MIT 许可（见 `LICENSE`）。数据快照整理于 2026-12-18；
各计划名称归其所有者。
