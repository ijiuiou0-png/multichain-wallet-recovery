---
name: multichain-wallet-recovery
description: >-
  End-to-end, security-first workflow for batch handwritten mnemonic/private-key
  recovery, BIP-39 validation and repair, multi-chain & DeFi/NFT/airdrop auditing
  across EVM/Bitcoin/Solana/Sui/Aptos/Cosmos/TON/Cardano/Tron/Sei/Starknet with
  parallel read-only agents, gas-efficient self-funded consolidation, OpenSea
  Seaport instant-offer liquidation, and post-sweep sanitization/cleanup. Use when
  the user wants to organize, scan, audit, recover, or safely consolidate assets
  from their own batch-backed-up wallets or handwritten seed phrases.
---

# 多链助记词盘点、深度审计与安全归集工作流（Multi-Chain Wallet Recovery）

一套经过多轮实战验证、**三段隔离、零明文泄露、可并发扩展**的多链钱包盘点与资产归集标准作业程序（SOP）。适用于整理**用户本人合法持有**的大批量手写助记词、硬件钱包备份卡片与历史多链地址。

> **免责与适用边界**：本 Skill 仅用于整理、审计与归集用户本人合法拥有的钱包资产。任何环节禁止绕过访问控制、禁止在未经用户显式授权下销毁资产或向外部第三方地址转账。

---

## 核心架构：三段隔离模型

```text
Phase 0–1 (纯离线，零联网)       Phase 2–3 (只读公钥，可并发)         Phase 4–6 (预演门禁，受控签名)
┌────────────────────────┐      ┌──────────────────────────┐      ┌──────────────────────────┐
│ 本地直拍 / 离线 OCR     │      │ 派生路径全矩阵 + 动态扩扫  │      │ 自供 Gas 串联 + 分链归集  │
│ BIP-39 校验纠偏与去重   │ ───▶ │ 多 Agent 并发深度审计     │ ───▶ │ 模拟通过 -> 执行 -> 核验  │
│ 仅导出公开地址 CSV      │      │ 报错清零 + 阳性对照核验    │      │ 密钥轮换 + 敏感文件销毁   │
└────────────────────────┘      └──────────────────────────┘      └──────────────────────────┘
```

---

## 六条不可逾越的安全红线

1. **零明文泄露**：严禁在终端输出、日志文件、CSV/Markdown 报告、代码硬编码或对话消息中打印任何助记词、BIP-39 Passphrase、私钥（hex/WIF）、Seed 或 API Key（含带 Key 的 RPC URL）。
2. **严禁编造或推断收款地址**：每条链的归集目标地址必须由用户逐一明确提供并在执行前二次核对格式（EVM 校验和、Bech32 前缀、Taproot `bc1p` 等）。未提供目标地址的链只记录报告，绝不转账。
3. **强制预演与链上模拟门禁**：所有归集、解锁、跨链、卖单与销毁脚本**默认 `--dry-run`**；广播前必须逐笔执行本地模拟（EVM `eth_call` + `eth_estimateGas`、Solana `simulateTransaction`、TON `/v2/traces/emulate`）并断言派生公钥与目标地址 100% 一致。
4. **不可逆操作必须显式授权**：销毁代币/NFT 关户退租（Burn + CloseAccount）、放弃/出售藏品、低价吃单等不可逆操作，必须先向用户列出清单与估值，获得明确确认后再执行。
5. **钓鱼空投严格隔离**：名称含网址、诱导 Claim/授权或无真实流动性的空投币一律跳过，严禁交互、授权（`approve`/`setApprovalForAll`）或盲签。
6. **最小必要清理与不擅自破坏**：严禁自动删除未确认归档的本地 `secrets/` 或 `output/`；任务结项时提供清理脚本与 API Key 轮换清单，由用户亲自确认触发。

---

## 七阶段端到端标准工作流（Phase 0 → Phase 6）

### Phase 0：安全隔离与环境准备
- 确认工作目录位于本地 `.gitignore` 保护下（`secrets/`、`.env`、`output/` 均不入库）。
- 复制 [`.env.example`](./.env.example) 为 `.env` 并安装依赖（见 [`requirements.txt`](./requirements.txt)）。
- 只要求用户填写所需只读 RPC / 组合分析 Key；如涉及在对话中临时提供 Key，提醒用户结项后立即在控制台作废轮换。
- 详见：[06-security-and-cleanup.md](./references/06-security-and-cleanup.md)

### Phase 1：无云端采集、两级 OCR 与 BIP-39 校验修复
1. **零云端拍照**：优先使用 Mac + iPhone 互通相机（或本地摄像头）直传 `<WORKSPACE_DIR>/secrets/photos/`，避免进入手机相册与云同步；若只能用手机，先开飞行模式并关闭云相册，数据线导入后立即彻底删除。
2. **两级识别**：
   - **第一级（纯离线）**：本地 OCR（如 Apple Vision / 本地引擎）自动做多组切分、镜像翻转、方向矫正、按序号（纵列 / Z 字型 / 行列）重排，并用 BIP-39 词表与校验和自动纠偏。
   - **第二级（可选，需用户知情同意）**：仅对字迹潦草、离线无法唯一解出的局部卡片调用多模态识别复核。
3. **残缺与特殊布局处理**：
   - 识别「1 张 24 词卡片实为两组独立 12 词钱包」、行列转置、手写序号改写、OCR 易混字符（`l/I/1`、`o/0`、`rn/m`）。
   - 对 1–2 个存疑词生成校验和合法的候选池，后续交给只读多链探针批量核验。
   - 分离非 BIP-39 原生钱包（如原生 TON 24 词）与独立裸私钥/WIF 笔记。
4. **规范化去重**：按标准空格归一化后用 SHA-256 哈希做跨批次去重，仅导出公开地址到 `output/addresses.csv`。
- 详见：[01-capture-ocr-bip39.md](./references/01-capture-ocr-bip39.md)

### Phase 2：全生态派生路径矩阵与动态无上限扩扫
- 对每组唯一助记词，按目标生态派生多套标准与历史路径，并**绝不将子地址扫描限制在固定上限（如 50 或 100）**：只要尾部仍有余额或历史交易记录，就按步长 `+20` 持续往后扩展，直到连续出现 `>= 20` 个既无余额又无交易的空地址才停止。
- 重点容易漏掉的高价值盲区路径：
  - **EVM**：标准 BIP-44 (`m/44'/60'/0'/0/i`) + Ledger Live (`m/44'/60'/i'/0/0`) + Ledger Legacy + MEW。
  - **BTC**：`P2PKH` / `P2SH-P2WPKH` / `P2WPKH` / `P2TR` 四种脚本 × **外部接收链 (`0/i`) 与内部找零链 (`1/i`)**。
  - **Solana**：3 级、4 级及**硬件钱包常见 5 级路径 (`m/44'/501'/i'/0'/0'`)**。
  - **Cosmos / IBC**：不仅扫 Cosmos Hub (`ATOM`)，还必须扫 `Noble`、`Osmosis`、`Sei`、`Celestia`、`Injective` 等扩展链。
  - **Move / 其他 L1**：Sui (`784`)、Aptos (`637`)、Tron (`195`)、TON（v3r2/v4r2/v5r1）、Cardano (`1852'/1815'`)、Starknet、Substrate、Fractal Bitcoin、Perps（Hyperliquid / dYdX / Polymarket）。
- 详见：[02-derivation-paths-and-gap.md](./references/02-derivation-paths-and-gap.md)

### Phase 3：多轮并发只读深度审计（Parallel Sub-Agent Matrix）
- 单轮扫描极易受 429 限流、节点静默返回 `0`、遗漏新链或隐藏 DeFi 对象影响，推荐按领域拆分为 **10–12 个完全互不重叠的只读子 Agent 并发跑**：
  - 存疑/残缺候选词池全链核验（BTC 四格式 + EVM + SOL + Move + Cosmos）
  - 严格 JSON-RPC 报错清零重扫（严禁把 HTTP 429 / `null` / 非十六进制当成 `0` 余额）
  - 长尾 EVM 链 + 最新上线 L2 链扫描（同步标记停服/冻结/收租金链）
  - 隐藏 ERC-20（Multicall3 / 索引 API）、`veToken` 锁仓、借贷与再质押金库
  - BTC 历史找零与 UTXO 生态（LTC/DOGE/BCH/DASH/ZEC + Ordinals/Runes/BRC-20/Fractal）
  - Solana 交易失败补扫 + 原生质押（Stake）+ 主流 DeFi PDA（Marginfi / Kamino / Drift / Jito 等）
  - Sui / Aptos 对象级 DeFi 持仓（如借贷 Spool 对象）
  - Cosmos 扩展生态银行 + 质押 + 解绑 + 奖励
  - NFT 实盘评估：区分 **Ask 挂单地板价** 与 **真实可执行 Offer 深度**、域名有效期校验
- **阳性对照铁律**：任何 API 或节点对整批地址返回全 `0` 时，必须先用一个链上已知非零公开地址验证接口解析与地址格式（如 BCH 前缀陷阱）。
- **收敛标准**：所有活跃链 `errors == 0`，每轮输出结构化 JSON + Markdown 摘要。
- 详见：[03-multi-agent-audit-matrix.md](./references/03-multi-agent-audit-matrix.md)

### Phase 4：Gas 经济学规划与安全归集执行
1. **先内部自供 Gas，后外部单笔补 Gas**：
   - 优先从同批已发现有余额的子地址内部划拨极小额 Gas 作为启动种子，串联清空其余子地址与退租账户，最后把剩余种子与资产一并归集回用户主钱包。
   - 若某条链确实零 Gas，只让用户向**单一协调地址**转入一笔最小额种子；脚本结束后自动回退剩余 Gas。
2. **分链专属执行剧本**：
   - **EVM**：EIP-1559 动态定价 + 按链设置 `gp_floor` + OP-Stack L1 数据费预留 + `veToken` 先 `withdraw()` 再 `transfer()` + 紧余量清空（`bal - 21000 * maxFee`）。
   - **BTC**：**FIFO 1:1 邮资保护**（将 `330`/`546` sat 铭文/符文 UTXO 原额独立输出至接收端，仅合并纯资金 UTXO）。
   - **Solana**：共享 `fee_payer` 批量 `BurnChecked` (15) + `CloseAccount` (9)（含 Token-2022 `HarvestWithheldTokensToMint` `[26, 4]`）；遇到批模拟失败自动降级单笔隔离；跳过 `frozen` 账户；检查原生 Stake `DEACTIVATED_WITHDRAWABLE` 直接 `Withdraw`；DeFi 关户补齐缺失 PDA。
   - **Sui / Aptos**：Sui 使用 **Sponsored PTB**（单一赞助地址代付 Gas，原子完成解押赎回 + 现货归集 + 退回剩余 Gas）；Aptos 顺序归集并保留单笔 Gas。
   - **Cosmos / IBC & 跨链**：多子地址 `MsgSend` 汇总至单户，再经 CCTP / 智能中继跨链至主流 EVM L2（如 Base 原生 USDC），避开协议停用窗口。
   - **非 EVM L1**：Tron 预留新户激活费；TON 必跑 `/v2/traces/emulate`（NFT 附 `0.12 TON` 转发 Gas + `response_destination` 自动退还，末尾 `send_mode=128` 清空）；Cardano 纯 CBOR + BIP32-Ed25519 构造多资产 `min-UTxO` 交易。
   - **NFT 实时接 Offer 变现（Seaport 1.6）**：查代理合约源码排查隐藏软质押锁（如 `isUnlocked` 与 `tokensLastStakedAt` 双状态检查），核验买方 WETH 余额与 Conduit 授权，实时拉取 `fulfillment_data`（注意 SignedZone 时效与 API 限频），编码 `fulfillAdvancedOrder` / `matchAdvancedOrders`，循环中 WETH 不足自动解包补 Gas，末尾全部解包并紧余量转出 ETH。
3. **遇黑客冻结或停服协议的止损规范**：链上直查金库余额与合约响应，确认已冻结/归零后**立即停止打入任何 Gas 尝试交互**，改为记录官方赔付门户与截止日期。
- 详见：[04-safe-consolidation-playbooks.md](./references/04-safe-consolidation-playbooks.md) 及实战避坑手册 [05-pitfalls-and-postmortems.md](./references/05-pitfalls-and-postmortems.md)

### Phase 5：链上实盘复核与总账输出
- 归集结束后，**逐条链回查真实链上最新余额**（严禁仅依赖脚本 stdout 或广播成功就宣称到账）：
  - 源地址余额（预期归零或仅剩无法转出的粉尘/冻结项）
  - 接收地址前后差额（净到账 = 后余额 - 前余额）
  - 中转/赞助地址已归零、临时 WETH 等中间代币已归零
- 导出零泄露总报告（`output/CONSOLIDATION_FINAL_REPORT.md`）：汇总已归集金额、Gas 支出、待补 Gas 项、需人工处理的 App 托管/赔付门户/冻结项。

### Phase 6：脱敏审查、密钥轮换与本地销毁
- **若要对外发布文档/代码/Skill**：先运行 [`scripts/sanitize_check.py`](./scripts/sanitize_check.py)（可配合 `--extra-blocklist` 加入个人昵称、标签、域名等），确保 `SANITIZE_CHECK: PASS`（Exit 0）。
- **结项安全收尾**：
  1. 提醒用户立即到所有 RPC、资产索引、NFT 市场开发者后台**作废并重新生成**曾暴露过的 API Key / Token。
  2. 确认不再扫描新批次后，由用户运行 [`scripts/cleanup_secrets.sh`](./scripts/cleanup_secrets.sh) 彻底删除本地照片、助记词文本与 OCR 复核草稿。
- 详见：[06-security-and-cleanup.md](./references/06-security-and-cleanup.md)

---

## 人工确认门禁表（Human-in-the-Loop Gates）

| 门禁节点 | 触发条件 | 必须向用户确认的内容 |
| --- | --- | --- |
| **G1：AI 识别兜底** | 离线 OCR 无法唯一解出卡片 | 是否同意仅将难辨认卡片提交多模态 AI 识别 |
| **G2：目标收款地址** | 任何链准备首次归集 | 精确链名 + 收款地址格式 + 用户书面提供 |
| **G3：外部补 Gas** | 内部无可用自供 Gas 源 | 精确网络、单一接收地址、金额、预计完成后回款总额 |
| **G4：不可逆销毁/吃单** | Solana Burn+Close / NFT 接低价 Offer | 精确资产清单、预期净收益、Gas 预估、不可逆提示 |
| **G5：敏感数据销毁** | 全部盘点与复核结束 | 是否已备份报告、确认执行本地 `secrets/` 清理 |

---

## 参考手册与辅助脚本索引

| 文件 | 用途 |
| --- | --- |
| [references/01-capture-ocr-bip39.md](./references/01-capture-ocr-bip39.md) | 零云端直拍、两级 OCR、BIP-39 纠偏/推算与手写布局陷阱 |
| [references/02-derivation-paths-and-gap.md](./references/02-derivation-paths-and-gap.md) | 全生态派生路径矩阵、动态无上限扩扫算法与 50+ 链分层 |
| [references/03-multi-agent-audit-matrix.md](./references/03-multi-agent-audit-matrix.md) | 10–12 路并发只读审计分工、阳性对照与报错清零规范 |
| [references/04-safe-consolidation-playbooks.md](./references/04-safe-consolidation-playbooks.md) | EVM/BTC/Solana/Sui/Aptos/Cosmos/TON/Cardano/Seaport 归集剧本 |
| [references/05-pitfalls-and-postmortems.md](./references/05-pitfalls-and-postmortems.md) | 18 个实战踩坑与根因修复速查表 |
| [references/06-security-and-cleanup.md](./references/06-security-and-cleanup.md) | 零泄露安全宪法、执行门禁、发布前脱敏与结项销毁清单 |
| [scripts/sanitize_check.py](./scripts/sanitize_check.py) | 自动化敏感信息与地址指纹扫描器（发布前必跑） |
| [scripts/cleanup_secrets.sh](./scripts/cleanup_secrets.sh) | 盘点完毕后交互式彻底清理本地照片与助记词 |
