# 多链助记词盘点、深度审计与安全归集 Skill (`multichain-wallet-recovery`)

> Multi-chain handwritten seed phrase inventory, parallel read-only auditing, and safe self-funded asset consolidation workflow for AI Coding Agents.

面向 **Antigravity / Claude Code / Codex** 等支持 `SKILL.md` 规范的 AI Agent 开源工作流（**全脱敏版**）。将大批量手写助记词、硬件钱包备份卡片与历史多链地址的整理过程，固化为**三段隔离、零明文泄露、默认预演、可并发扩展**的工程化 SOP。

---

## 核心特性

- **三段安全隔离**：纯离线采集校验 → 只读公钥多轮并发审计 → 模拟门禁受控归集，绝不向终端、日志、子 Agent 或报告回显助记词、私钥或 API Key。
- **两级 OCR 与残缺修复**：优先纯离线识别（自动切分、镜像恢复、序号重排），仅在用户授权后对难辨认页兜底；内置 BIP-39 词表纠偏、一卡双钱包拆分、行列转置与残缺词候选池推算。
- **动态无上限扩扫（Dynamic Gap-Limit）**：打破固定 50/100 子地址上限，只要尾部有余额或历史交易就按步长持续扩展。
- **11 路并发只读审计矩阵**：严格 JSON-RPC 错误校验 + 阳性对照原则，彻底消除「API 限流或前缀错误静默返回 0」导致的漏资产。
- **实战级分链归集剧本**：涵盖自供 Gas 串联、BTC 铭文 FIFO 邮资保护、Solana Token-2022 退租与质押解押、Sui Sponsored PTB、Cosmos/IBC 跨链（CCTP）、TON Emulate、Cardano CBOR 原生签名，以及 OpenSea Seaport 1.6 实时接 Offer 变现与双锁排查。
- **内置脱敏自检与清理脚本**：自带 `scripts/sanitize_check.py`（发布前自动扫描真实地址、密钥、JWT 与本地路径）和 `scripts/cleanup_secrets.sh`。

---

## 整体流程

```mermaid
flowchart LR
    A["Phase 0\n安全隔离与环境"] --> B["Phase 1\n零云端直拍与离线 OCR\nBIP-39 校验修复"]
    B --> C["Phase 2\n全生态派生路径\n动态无上限扩扫"]
    C --> D["Phase 3\n并发只读审计\n阳性对照与报错清零"]
    D --> E["Phase 4\n自供 Gas 串联\n模拟门禁与分链归集"]
    E --> F["Phase 5\n实时链上核验\n零泄露总账报告"]
    F --> G["Phase 6\n脱敏检查 / Key 轮换\n本地敏感文件销毁"]
```

---

## 支持生态覆盖矩阵

| 生态 | 覆盖要点 |
| --- | --- |
| **EVM（50+ 链分层）** | BIP-44、Ledger Live、Ledger Legacy、MEW 四套路径；Tier 1 主流 L1/L2、Tier 2 长尾链（含 `gp_floor`、L1 data fee 与闲置租金链二分探测）、隐藏 ERC-20、`veToken` 锁仓、借贷/再质押金库 |
| **Bitcoin & UTXO** | `P2PKH` / `P2SH-P2WPKH` / `P2WPKH` / `P2TR` 四种脚本 × 外部链 (`0/i`) 与内部找零链 (`1/i`)；FIFO 1:1 邮资保护（Ordinals / Runes / BRC-20）；Fractal Bitcoin；LTC / DOGE / BCH / DASH / ZEC（附阳性对照） |
| **Solana** | 3 级 / 4 级 / 硬件钱包 **5 级路径 (`m/44'/501'/i'/0'/0'`)**；共享 `fee_payer` 批量退租；Token-2022 `HarvestWithheldTokensToMint` (`[26, 4]`)；原生 Stake 解押；DeFi PDA 关户与被盗冻结协议识别 |
| **Sui & Aptos** | Sui Sponsored PTB（原子解押对象级仓位 + 现货归集 + 退回 Gas）；Aptos 顺序归集与 `CoinStore` / Fungible Asset 查询 |
| **Cosmos / IBC** | Cosmos Hub、Noble、Osmosis、Sei、Celestia、Injective 等 10+ 链银行/质押/奖励；Noble → Base CCTP 跨链与 Sei Cosmos → EVM |
| **其他非 EVM L1** | Tron（激活费预留）、TON（`v3r2/v4r2/v5r1` + `/v2/traces/emulate` + DNS NFT 退 Gas）、Cardano（BIP32-Ed25519 Kholaw + CBOR + `min-UTxO`）、Starknet、Substrate、Perps（Hyperliquid / dYdX / Polymarket） |
| **NFT 实时接 Offer 变现** | 源码核查双状态软质押锁、核验买方 WETH 与授权、OpenSea Seaport 1.6 `fulfillAdvancedOrder` / `matchAdvancedOrders` 编码与自动解包归集 |

---

## 目录结构

```text
multichain-wallet-recovery/
├── SKILL.md                               # Skill 主入口（Agent 渐进式加载核心）
├── README.md                              # 仓库说明、安装指南与生态矩阵
├── LICENSE                                # MIT 开源协议
├── .gitignore                             # 默认屏蔽 .env / secrets / output 等敏感路径
├── .env.example                           # API Key 占位符模板（无真实密钥）
├── requirements.txt                       # Python 依赖列表
├── references/
│   ├── 01-capture-ocr-bip39.md            # 采集、两级 OCR、BIP-39 纠偏与布局陷阱
│   ├── 02-derivation-paths-and-gap.md     # 派生路径矩阵、动态扩扫与链分层清单
│   ├── 03-multi-agent-audit-matrix.md     # 多 Agent 并发审计分工、阳性对照与清零
│   ├── 04-safe-consolidation-playbooks.md # 各链安全归集与 NFT 接单变现剧本
│   ├── 05-pitfalls-and-postmortems.md     # 18 个实战踩坑与根因修复速查表
│   └── 06-security-and-cleanup.md         # 安全宪法、门禁清单、脱敏与销毁指引
└── scripts/
    ├── sanitize_check.py                  # 发布前敏感信息与地址指纹扫描器
    └── cleanup_secrets.sh                 # 盘点完毕后清理本地照片与助记词
```

---

## 安装与使用

### 1. 安装 Skill 到 AI Agent

```bash
# 全局安装（Antigravity / 通用 .agents 规范）
mkdir -p ~/.agents/skills
git clone https://github.com/ijiuiou0-png/multichain-wallet-recovery.git ~/.agents/skills/multichain-wallet-recovery

# 或安装到单个项目工作区
mkdir -p <YOUR_PROJECT>/.agents/skills
git clone https://github.com/ijiuiou0-png/multichain-wallet-recovery.git <YOUR_PROJECT>/.agents/skills/multichain-wallet-recovery
```

### 2. 配置运行环境（在独立工作目录中）

```bash
python3 -m venv .venv
.venv/bin/pip install -r ~/.agents/skills/multichain-wallet-recovery/requirements.txt
cp ~/.agents/skills/multichain-wallet-recovery/.env.example .env
# 按需填入你自己申请的只读 API Key，切勿提交 .env 到 Git
```

### 3. 对话触发示例

- 「帮我按 `multichain-wallet-recovery` 流程盘点一批手写助记词，先做离线识别和 BIP-39 校验。」
- 「用并发只读 Agent 对这些公开地址做多链 + DeFi + 找零链 + 5 级 Solana 路径审计，确保活跃链 `errors == 0`。」
- 「规划一个内部自供 Gas 的分链归集方案，先 `--dry-run` 预演并列出需要我确认的收款地址和不可逆操作。」
- 「盘点结束，帮我跑一遍脱敏检查并给出 API Key 轮换与本地清理指令。」

---

## 隐私脱敏与安全声明

1. **零隐私与零助记词保证**：本仓库仅收录通用方法论、脱敏工程规范与辅助检查脚本，**不包含任何真实助记词、私钥、WIF、Seed、API Key、JWT、真实钱包地址、交易哈希、个人路径或可反向关联链上地址簇的数据**（文档中仅保留 Seaport 1.6、OpenSea Conduit、WETH9、SPL Token、Token-2022 等全网公认的公共协议常量地址）。
2. **发布前自检**：修改或二次发布前，请务必运行内置脱敏扫描器：
   ```bash
   python3 scripts/sanitize_check.py .
   python3 scripts/sanitize_check.py . --extra-blocklist "你的昵称,你的域名,自定义钱包标签"
   ```
   确认输出 `SANITIZE_CHECK: PASS (0 findings)` 且退出码为 `0`。
3. **结项清理与轮换**：资产核验完成后，请立即前往各平台后台作废并轮换曾使用过的 API Key，并执行 `bash scripts/cleanup_secrets.sh --target <YOUR_WALLET_SCANNER_DIR>` 销毁本地原始照片与助记词文件。
4. **合规声明**：本工具与文档仅限用于整理、审计与归集**您本人合法持有**的加密资产。任何链上转账、解押、跨链、卖单与销毁前请先完成 `--dry-run` 与本地模拟验证。
