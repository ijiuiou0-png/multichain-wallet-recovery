# 多链助记词盘点、深度审计与安全归集 Skill (`multichain-wallet-recovery`)

> **Multi-chain handwritten seed phrase inventory, parallel read-only auditing, and safe self-funded asset consolidation workflow for AI Coding Agents.**
>
> 面向 **Antigravity / Claude Code / Codex** 等支持 `SKILL.md` 规范的 AI Agent 开源工作流（**全脱敏开源版**）。本页已将**全部 6 张核心流程图、完整方法论、支持生态矩阵、18 个实战避坑表、仓库全文件清单、Prompt 模板与安全清理指南**直接展开，打开首页即可完整阅读。

---

## 首页目录

- [一、为什么需要这套 Skill？（8 大真实痛点）](#一为什么需要这套-skill8-大真实痛点)
- [二、全局架构与 6 张核心流程图](#二全局架构与-6-张核心流程图)
  - [图 1：三段安全隔离架构与七阶段端到端总流程图](#图-1三段安全隔离架构与七阶段端到端总流程图)
  - [图 2：零云端拍照 → 两级 OCR → BIP-39 校验纠偏与残缺推算](#图-2零云端拍照--两级-ocr--bip-39-校验纠偏与残缺推算)
  - [图 3：多链派生路径与「动态无上限 Gap-Limit 扩扫」](#图-3多链派生路径与动态无上限-gap-limit-扩扫)
  - [图 4：11 路并发只读子 Agent 深度审计与阳性对照清零](#图-411-路并发只读子-agent-深度审计与阳性对照清零)
  - [图 5：Gas 经济学与分链安全归集决策流程图](#图-5gas-经济学与分链安全归集决策流程图)
  - [图 6：NFT 实时接 Offer 自动变现流程图（Seaport 1.6）](#图-6nft-实时接-offer-自动变现流程图seaport-16)
- [三、六条安全红线与五道人工确认门禁（G1–G5）](#三六条安全红线与五道人工确认门禁g1g5)
- [四、18 个实战踩坑与根因修复完整速查表](#四18-个实战踩坑与根因修复完整速查表)
- [五、仓库内全部 14 个文件逐一详解](#五仓库内全部-14-个文件逐一详解)
- [六、快速上手：安装、配置、Prompt 模板与辅助脚本](#六快速上手安装配置prompt-模板与辅助脚本)
- [七、常见问题（FAQ）与合规脱敏声明](#七常见问题faq与合规脱敏声明)

---

## 一、为什么需要这套 Skill？（8 大真实痛点）

普通「批量查余额脚本」在真实整理大量手写助记词时，几乎一定会**漏钱或泄密**。本 Skill 专门解决以下 8 类高频问题：

| 痛点 | 传统做法的风险 | 本 Skill 的工程解法 |
| --- | --- | --- |
| **1. 拍照上云泄露** | 手机直拍助记词自动同步到 iCloud/相册，风险极高 | 本地直拍/互通相机落盘 → 离线 OCR → 结项交互销毁，全程与云端隔离 |
| **2. 手写错字与布局陷阱** | 1 张纸写了 2 组 12 词、行列转置、Z 字改写序号、潦草错词直接被丢弃 | 自动方向/镜像恢复 + 一卡双钱包拆分 + 转置重排 + BIP-39 候选池探针核验 |
| **3. 固定子地址上限漏扫** | 写死扫前 20/50/100 个子地址，尾部空投/交互子号全丢 | **动态无上限 Gap-Limit 扩扫**：尾部有余额或交易就持续 `+20` 延伸 |
| **4. 漏掉高价值冷门路径** | 只扫默认 `idx=0`，漏掉 BTC 找零链 `1/i`、Ledger 账户层、Solana 5 级路径 | 全生态多路径矩阵一次覆盖，重点补齐 BTC 找零与 Solana 硬件 5 级路径 |
| **5. API 限流/前缀静默归零** | HTTP `429` 或错误前缀（如 `bitcoincash:`）返回 `0` 不报错，误判全空 | 严格 JSON-RPC 类型校验 + **阳性对照铁律**，收敛目标 `errors == 0` |
| **6. 隐藏 DeFi 与对象级质押** | 普通余额接口看不到 Sui 对象级借贷、`veToken` 锁仓、Solana Stake/PDA | 11 路并发专项审计直查协议合约与对象状态 |
| **7. NFT 假地板价与双状态锁** | 被「挂单地板价」误导去垫高 Gas；解锁后仍无法卖单 | 只按真实可执行 Offer 深度算净值；查合约源码处理双状态软质押锁 |
| **8. Gas 浪费与冻结协议陷阱** | 往几十个子地址分别打 Gas；往被盗冻结协议盲目转入 Gas 还款 | 先内部自供 Gas 串联、后单户补种并全额退回；先查金库响应再决定是否交互 |

---

## 二、全局架构与 6 张核心流程图

### 图 1：三段安全隔离架构与七阶段端到端总流程图

核心原则是**「数据面与密钥面隔离」**：只有离线阶段与受控签名阶段能接触助记词，并发审计阶段全程只读公开地址。

```mermaid
flowchart TD
    subgraph S1["第一段: 纯离线环境 (零联网)"]
        P0["Phase 0: 安全隔离与环境准备 (.gitignore / .env)"] --> P1["Phase 1: 本地直拍 + 离线 OCR + BIP-39 校验纠偏与去重"]
        P1 --> ADDR["产出: 仅含公开地址的 output/addresses.csv"]
    end

    subgraph S2["第二段: 只读公钥并发审计 (无私钥)"]
        ADDR --> P2["Phase 2: 全生态派生路径矩阵 + 动态无上限扩扫"]
        P2 --> P3["Phase 3: 11 路并发只读子 Agent 审计 (阳性对照 + 报错清零)"]
        P3 --> VERIFY{"所有活跃链 errors == 0?"}
        VERIFY -- "否" --> P3
        VERIFY -- "是" --> PLAN["汇总命中清单: 现货 / DeFi / 质押 / NFT / 停服冻结"]
    end

    subgraph S3["第三段: 预演门禁与受控签名"]
        PLAN --> P4["Phase 4: Gas 经济学规划 -> 模拟预演 -> 分链安全归集"]
        P4 --> P5["Phase 5: 逐链实时余额复核 + 输出零泄露总账报告"]
        P5 --> P6["Phase 6: 脱敏扫描 + API Key 轮换 + 本地敏感文件销毁"]
    end
```

| 阶段 | 输入 | 核心动作 | 关键产出 | 验收标准 |
| --- | --- | --- | --- | --- |
| **Phase 0** | 工作目录 | 检查 `.gitignore`、准备 `.venv` 与只读 API Key | 隔离工作区 | `secrets/`、`.env`、`output/` 不入 Git |
| **Phase 1** | 手写卡片/照片 | 零云端采集、两级 OCR、BIP-39 修复与 SHA-256 去重 | `output/addresses.csv` | 100% 照片对齐，零明文回显 |
| **Phase 2** | 公开地址/派生模板 | 多路径派生 + 动态无上限 Gap-Limit 扩扫 | 活跃地址池 | 尾部连续 20 个空地址无交易 |
| **Phase 3** | 活跃与历史交互地址 | 11 路并发只读审计 + 阳性对照核验 | `audit_vN/*.json, *.md` | 活跃链 `errors == 0` |
| **Phase 4** | 审计命中清单 + 用户收款地址 | 先自供 Gas 串联、默认 `--dry-run`、逐笔模拟后执行 | 链上交易与 CSV 日志 | 源/中转地址清空或仅留冻结/粉尘 |
| **Phase 5** | 归集后链上实时状态 | 直查主网最新余额（不靠 stdout）、计算净 delta | `CONSOLIDATION_FINAL_REPORT.md` | 实到差额核对无误 |
| **Phase 6** | 报告/代码/本地原始文件 | 跑 `sanitize_check.py`、轮换 Key、跑 `cleanup_secrets.sh` | 发布包 / 干净本机 | `SANITIZE_CHECK: PASS` |

---

### 图 2：零云端拍照 → 两级 OCR → BIP-39 校验纠偏与残缺推算

```mermaid
flowchart TD
    A["Mac + 互通相机直拍 (或飞行模式导图)"] --> B["落盘 secrets/photos/ (严禁进 iCloud)"]
    B --> C["L1 纯离线本地 OCR (Apple Vision 等)"]
    C --> D["预处理: 90/180/270度旋转 + 镜像恢复 + 多组切分 + 序号重排"]
    D --> E{"BIP-39 词表与校验和"}
    E -- "全部合法且通过" --> F["SHA-256 哈希去重 -> 写入 secrets/mnemonics_batchN.txt"]
    E -- "有错字/形近字" --> G["OCR 易混替换 + 编辑距离 + 前4字母唯一匹配"]
    G --> H{"是否唯一解通过校验和?"}
    H -- "是" --> F
    H -- "否" --> I["排查特殊布局: 1卡拆2组12词 / 行列转置 / Passphrase / 原生TON"]
    I --> J{"人工确认是否允许 L2 AI 识别? (门禁 G1)"}
    J -- "同意" --> K["仅提交单张难辨认局部图复核"]
    K --> L["生成 1-2 存疑词校验和合法候选池"]
    J -- "仅离线" --> L
    L --> M["并发只读多链探针 (BTC4/EVM/SOL/Move/Cosmos)"]
    M --> N{"命中历史交易或余额?"}
    N -- "是" --> F
    N -- "否" --> O["归入未命中草稿 secrets/ocr_review.txt 留待复查"]
    F --> P["01_derive.py 纯离线导出公开地址 CSV (绝不回显助记词)"]
```

#### 五大高频手写布局与特殊钱包陷阱

| 陷阱类型 | 常见现场情况 | 处理方案 |
| --- | --- | --- |
| **一卡双钱包** | 看似 1 组 24 词，实为两套独立 12 词钱包抄在同一页 | 24 词校验失败时自动拆成 `[0:12]` 与 `[12:24]` 分别校验 |
| **行列转置 / Z 字改写** | 12 词全在词表内但 checksum 不过 | 自动尝试「纵列 ↔ 横排」转置与手写改标序号重排 |
| **OCR 易混字符** | `l/I/1`、`o/0`、`rn/m`、`vv/w`、`cl/d`、词尾潦草 | 先做字符替换表展开，再利用 **BIP-39 前 4 字母全局唯一** 锁定词条 |
| **BIP-39 Passphrase** | 角落备注的第 25 词/PIN/标签词 | 离线组合空口令 + 备注候选矩阵派生探测 |
| **非 BIP-39 与裸私钥** | 原生 TON 24 词（独立词表）、手写 hex 私钥或 BTC WIF | 按生态标签切到原生校验器；裸私钥严格离线转公钥再只读扫链 |

---

### 图 3：多链派生路径与「动态无上限 Gap-Limit 扩扫」

核心原则：**绝不把扫描上限写死在 50 或 100**，只要尾部仍有余额或历史交易（`tx_count > 0`），就按步长 `+20` 持续往后扩展，直到连续 `20` 个既无余额又无交易的空地址。

```mermaid
flowchart LR
    START["起点: idx = 0, cap = 20, gap = 20, step = 20"] --> BATCH["批量派生地址 (Multicall3 / 批量 RPC)"]
    BATCH --> CHECK{"严格校验响应: 无 429 / 无 error / 合法 hex?"}
    CHECK -- "否 (异常)" --> RETRY["退避重试队列 (严禁静默记为 0)"]
    RETRY --> BATCH
    CHECK -- "是" --> ACT{"balance > 0 或 tx_count > 0?"}
    ACT -- "是" --> SAVE["记入活跃地址池; last_active = idx"]
    SAVE --> EXT{"last_active + gap >= cap?"}
    EXT -- "是" --> GROW["cap = last_active + gap + step (无上限续扩)"]
    EXT -- "否" --> NEXT["idx += 1"]
    GROW --> NEXT
    ACT -- "否" --> NEXT
    NEXT --> DONE{"idx < cap?"}
    DONE -- "是" --> BATCH
    DONE -- "否" --> STOP["尾部确认连续 20 个全空 -> 停止扩扫"]
```

#### 全生态派生路径与分层覆盖总表

| 生态 | 派生路径模板 | 扫描重点与盲区提醒 |
| --- | --- | --- |
| **EVM（Tier 1 主链/大 L2）** | `m/44'/60'/0'/0/{i}`（BIP-44）、`m/44'/60'/{a}'/0/0`（Ledger Live）、Ledger Legacy、MEW | Ethereum / Arbitrum / Optimism / Base / BSC / Polygon / Avalanche / Linea / Scroll / zkSync Era（原生币 + 隐藏 ERC-20 + DeFi + NFT + 域名） |
| **EVM（Tier 2 长尾与新 L2）** | 同上 | opBNB / Gnosis / Merlin / B² / X Layer / OKTC / Morph / Berachain / Sonic / Story / Ronin / Moonriver / Gravity / MegaETH / Shape / BEVM·GEB 等（标记已停服/冻结链） |
| **Bitcoin（4 种脚本）** | `P2TR (86')` / `P2WPKH (84')` / `P2SH-P2WPKH (49')` / `P2PKH (44')` × **`change={0,1}/{i}`** | **必须同时扫内部找零链 `change=1`**（大量历史余额藏在 Legacy `1/i`）；同步扫 Ordinals / Runes / BRC-20 |
| **Fractal & UTXO 生态** | Fractal 复用 BTC 路径；LTC (`2'`) / DOGE (`3'`) / BCH (`145'`) / DASH (`5'`) / ZEC (`133'`) | 独立查询 Fractal 节点；**BCH 注意剥离 `bitcoincash:` 前缀并做阳性对照** |
| **Solana** | 4 级 `m/44'/501'/{i}'/0'`、3 级 `m/44'/501'/{i}'`、**硬件 5 级 `m/44'/501'/{a}'/0'/{i}'`** | 硬件钱包 5 级路径是高频遗漏大户；同时查 SPL / Token-2022 / 原生 Stake / DeFi PDA |
| **Sui & Aptos** | Sui `m/44'/784'/{a}'/0'/{i}'`；Aptos `m/44'/637'/{a}'/0'/{i}'` | Sui 必查自定义 Coin 与借贷对象（如 `SpoolAccount`）；Aptos 查 `CoinStore` 与 `FA` |
| **Cosmos / IBC 扩展生态** | `m/44'/118'/0'/0/{i}`（及 EVM-Cosmos `60'`） | 覆盖 Hub、`Noble`、Osmosis、Sei、Celestia、Injective、Dymension 等（银行 + 质押 + 解绑 + 奖励） |
| **Tron / TON / Cardano / 其他** | Tron `195'`；TON 原生 24 词（`v3r2/v4r2/v5r1`）；Cardano `1852'/1815'`（Kholaw） | 另覆盖 Starknet（ArgentX/Braavos）、Substrate、Hyperliquid、Polymarket v2、dYdX v4 |

---

### 图 4：11 路并发只读子 Agent 深度审计与阳性对照清零

所有子 Agent **严格只读**（绝不接触助记词明文或签名私钥），各自独立产出 `output/audit_vN/<agent_id>.json` 与 `.md`，零文件写冲突。

```mermaid
flowchart TD
    POOL["输入: 全量公开地址池 (仅读 CSV/JSON, 零私钥)"] --> SHARD["按领域无重叠拆分为 11 路并发只读 Agent"]

    SHARD --> A1["A1: 照片对齐 / 裸私钥 / 原生钱包"]
    SHARD --> A2["A2: 存疑残缺词候选池全链探针"]
    SHARD --> A3["A3: EVM 报错清零与 30+ 长尾/新链"]
    SHARD --> A4["A4: 隐藏 ERC-20 / veToken / DeFi 金库"]
    SHARD --> A5["A5: BTC 找零链 / 铭文 / Fractal / BCH 等"]
    SHARD --> A6["A6: Solana 5级路径 / 退租 / Stake / PDA"]
    SHARD --> A7["A7: Sui & Aptos 对象级 DeFi"]
    SHARD --> A8["A8: Cosmos 10+ 扩展链"]
    SHARD --> A9["A9: Tron / TON / ADA / Starknet / Perps"]
    SHARD --> A10["A10: NFT 实盘买单深度与域名到期"]
    SHARD --> A11["A11: 当期仍开放空投 Claim 排查"]

    A1 & A2 & A3 & A4 & A5 & A6 & A7 & A8 & A9 & A10 & A11 --> PC["阳性对照核验 + 分页完整性校验 + 误差归零"]
    PC --> REPORT["汇总生成 AUDIT_VN_SUMMARY.md (零泄露总表)"]
```

#### 两大防「假零余额」铁律
1. **阳性对照原则（Positive Control）**：只要某个 API 或节点对整批钱包全部返回 `0`，必须找一个链上已知非零的**公开地址**用完全相同的代码路径与前缀跑一次对照；连对照地址也返回 `0` 说明接口/前缀有静默 Bug，必须修复重扫。
2. **严格 JSON-RPC 与分页校验**：严禁写 `int(resp.get("result") or "0x0", 16)`；必须显式校验无 `error` 且 `result` 为合法 `0x` 十六进制字符串，并持续循环翻页直到 `pageKey` / `next` 为空。

---

### 图 5：Gas 经济学与分链安全归集决策流程图

```mermaid
flowchart TD
    HIT["发现有效资产 (已排除钓鱼空投)"] --> HCHECK{"协议是否正常? (非被盗冻结/非停服)"}
    HCHECK -- "已冻结/金库归零" --> STOP["立即停止! 严禁打入 Gas; 仅记录官方赔付门户与截止期"]
    HCHECK -- "正常" --> DCHK{"用户已提供该链收款地址? (门禁 G2)"}
    DCHK -- "否" --> WAIT["仅写入清单, 等待用户提供地址 (严禁编造地址)"]
    DCHK -- "是" --> PROF{"预期净到手 > 预计总 Gas 与费用?"}
    PROF -- "否 (粉尘倒贴)" --> SKIP["记录为粉尘跳过, 不浪费 Gas"]
    PROF -- "是" --> GSRC{"同批地址有可自供 Gas 的内部余额?"}
    GSRC -- "有" --> CHAIN["内部划拨极小额种子串联清空所有目标账户"]
    GSRC -- "无" --> TOPUP["门禁 G3: 仅让用户向【单一协调地址】补 1 笔最小 Gas"]
    CHAIN --> DRY["强制 --dry-run + 公钥断言 + 本地链上模拟"]
    TOPUP --> DRY
    DRY --> SIMOK{"模拟通过且 (如涉销毁) 用户已确认 G4?"}
    SIMOK -- "否" --> ISO["单笔隔离报错项并记录原因 (不拖垮整批)"]
    SIMOK -- "是" --> EXEC["广播确认 -> 解包/退租/归集 -> 剩余种子全额退回主钱包"]
    EXEC --> FINAL["逐链直查最新余额核验净 delta -> 写入 CSV 日志"]
```

#### 八大生态归集剧本精华对照表

| 生态 / 场景 | 核心归集技巧与保护机制 |
| --- | --- |
| **EVM（主链 & 长尾）** | EIP-1559 动态费用、紧余量清空（`bal - 21000 * maxFee`）、OP-Stack L1 Data Fee 缓冲、低活跃链 `gp_floor`、闲置租金链 `eth_call` 二分探测、`veToken` 到期 `withdraw()` + `transfer()` |
| **Bitcoin（BTC）** | **FIFO 1:1 邮资保护**：`330`/`546` sat 铭文/符文 UTXO 置前按原额独立输出，仅合并纯资金 UTXO 并扣实时 mempool 费率；兼容 4 种脚本签名 |
| **Solana（退租/质押/PDA）** | 共享 `fee_payer` 批量 `BurnChecked` (`15`) + `CloseAccount` (`9`)；Token-2022 扣留费前置 `HarvestWithheldTokensToMint` (`[26,4]`)；自动跳过 `frozen` 账户、批模拟失败降级单笔；`DEACTIVATED_WITHDRAWABLE` Stake 直接 `Withdraw`；Marginfi 等关户补齐衍生 PDA（如 `rebalance_fee_pool`） |
| **Sui & Aptos** | Sui 使用 **Sponsored PTB**（单一本地赞助地址原子完成对象级解押赎回 + 现货转账 + 剩余 Gas 退回，并提醒历史跨链桥币的 DEX 兑换路径）；Aptos 顺序归集并留单笔 Gas |
| **Cosmos / IBC 跨链** | 多子账户 `MsgSend` 汇总至单户，再经 **CCTP / Skip Go Smart-Relay** 直达主流 EVM L2（如 Base 原生 USDC），避开旧版迁移窗口；Sei 可走 `seichain.evm.MsgSend` 直达 `0x...` |
| **Tron (`TRX`)** | 新未激活 `T...` 目标地址首次转入预留激活费（约 `1.1–1.2 TRX`） |
| **TON (`TON` + DNS NFT)** | 必跑 `tonapi.io/v2/traces/emulate` 验证 `exit_code == 0`；NFT 附 `0.12 TON` 转发 Gas + `response_destination` 自动退还多余 Gas；末尾 `send_mode=128` 清空 |
| **Cardano (`ADA` + 代币)** | 纯 Python `cbor2` + BIP32-Ed25519 Kholaw 签名 + 满足 `min-UTxO` 多资产要求 + Koios `/submittx` 提交 |

---

### 图 6：NFT 实时接 Offer 自动变现流程图（Seaport 1.6）

```mermaid
flowchart TD
    S0["核验真实持有子索引 (balanceOf / getNFTsForOwner)"] --> S1["拉取代理与实现合约 ABI/源码 (Sourcify v2)"]
    S1 --> S2{"存在软质押/任务锁? (双状态同查: isUnlocked + tokensLastStakedAt)"}
    S2 -- "是" --> S3["一笔 unlockIds 批量解锁/解押 + 触发 OpenSea 元数据刷新"]
    S2 -- "否" --> S4["检查 OpenSea Conduit 授权 + 核验买方 WETH 余额与 allowance"]
    S3 --> S4
    S4 --> S5["核查真实可执行 Offer 深度 (区分挂单地板 vs 买单成交价) 与 Gas 盈利性"]
    S5 --> S6["用户确认 (门禁 G4) -> 配置 32位 REST API Key (.env)"]
    S6 --> S7["优先卖已就绪 NFT, 新解锁放队尾自然等索引同步"]
    S7 --> S8["逐张实时拉取 fulfillment_data (不预拉, 防 SignedZone 签名过期)"]
    S8 --> S9["eth_abi 编码 fulfillAdvancedOrder / matchAdvancedOrders + eth_call 模拟"]
    S9 --> S10{"模拟与单件成交通过?"}
    S10 -- "Trading disabled/被抢" --> S11["记录跳过/继续下一张 (绝不中断整批, 支持重跑断点续传)"]
    S10 -- "是" --> S12["广播上链 -> 若原生 ETH 偏低自动 WETH.withdraw 续命 Gas"]
    S11 --> S13{"队列还有剩余?"}
    S12 --> S13
    S13 -- "是" --> S7
    S13 -- "否" --> S14["全额解包 WETH -> 内部供气顺手清空同助记词其他子户 -> 紧余量归集 ETH"]
```

---

## 三、六条安全红线与五道人工确认门禁（G1–G5）

### 六条不可逾越的安全红线
1. **零明文泄露**：绝不在终端、日志、CSV/MD 报告、源码或对话中打印助记词、Passphrase、私钥（hex/WIF）、Seed、JWT 或 API Key（含带 Key 的 RPC URL）。
2. **严禁编造收款地址**：目标地址必须由用户逐链明确提供并校验格式；未提供则只记账不转账。
3. **强制预演与模拟门禁**：所有动账脚本默认 `--dry-run`，广播前必断言派生公钥匹配且本地链上模拟通过。
4. **不可逆操作显式授权**：销毁关户、低价接 Offer 出售前必须先列清单与净值并获用户确认。
5. **钓鱼空投严格隔离**：名称含网址、诱导 claim/授权的空投币严禁交互或 `approve`。
6. **不擅自删除/破坏**：结项时提供清理脚本与 Key 轮换清单，由用户亲自确认触发。

### 五道人工确认门禁（Human-in-the-Loop）

| 门禁 | 触发时机 | 必须确认的内容 |
| --- | --- | --- |
| **G1** | 离线 OCR 无法唯一解出卡片 | 是否同意仅将难辨认的局部卡片提交多模态 AI 识别 |
| **G2** | 某条链首次准备归集 | 精确链名 + 用户提供的收款地址与格式校验 |
| **G3** | 内部无可用自供 Gas 源 | 精确网络、单一协调地址、所需金额与预计回款总额 |
| **G4** | 不可逆销毁或 NFT 接 Offer | 精确资产清单、预期净收益、Gas 估算与不可逆提示 |
| **G5** | 全部盘点与链上核验完成 | 是否已备份公开报告、确认执行本地 `secrets/` 销毁 |

---

## 四、18 个实战踩坑与根因修复完整速查表

| # | 现象 / 报错 | 根因 | 精确修复方案 |
| ---: | --- | --- | --- |
| 1 | 批量扫描后多条链出现莫名全 `0` | 节点返回 HTTP `429` 或 `error`，`resp.get("result") or "0x0"` 将异常静默吞成 `0` | 强制校验无 `error` 且 `result` 为 `0x` 字符串，异常入队重试至 `errors == 0` |
| 2 | BCH 全量返回 `0` 且 `errors == 0` | 部分浏览器 API 遇 `bitcoincash:` 前缀静默返回 `0` | 执行**阳性对照**；剥离前缀并验证已知非零地址后再全量重扫 |
| 3 | 子地址扫到 `50`/`100` 漏掉尾部资金 | 把 gap-limit 当固定硬上限 | 改为**动态无上限扩扫**，尾部活跃就按 `+20` 持续扩展至连续 20 个全空 |
| 4 | 看似 24 词卡片怎么也校验不过 | 实际是**2 组 12 词**写在一张纸上或行列转置 | 自动尝试 `[0:12]`/`[12:24]` 拆分 + 行列转置 + 改标序号重排 |
| 5 | Solana 硬件钱包旧词扫出来全空 | 只扫了常见 4 级路径 `m/44'/501'/i'/0'` | 补扫 3 级及**硬件钱包 5 级路径 `m/44'/501'/i'/0'/0'`** |
| 6 | BTC 接收地址全空但当年确实存过钱 | 漏扫内部**找零链 `change=1`**（尤其 Legacy `P2PKH`） | 四种脚本全部同时扫 `change=0` 与 `change=1` |
| 7 | Solana Token-2022 关户报 `0x23` | 存在未归集的 `transferFeeAmount.withheldAmount > 0` | 先前置免权限 `HarvestWithheldTokensToMint` (`[26,4]`) 再 `CloseAccount` (`9`) |
| 8 | Solana 批量销毁 NFT 整批失败 | 混入 `frozen` 永久冻结账户或异常 Mint | 预检跳过 `state == "frozen"`；批模拟失败自动降级单笔隔离坏账 |
| 9 | Solana 借贷协议关户报 `3005 AccountNotEnoughKeys` | 协议升级新增必填账户（如 `rebalance_fee_pool` PDA） | 推导对应 PDA 追加进账户列表并通过 `simulateTransaction` 校验 |
| 10 | Solana 某协议所有指令报 `0x65` | 协议被盗后金库归零、主合约冻结（`InstructionFallbackNotFound`） | 直查金库归零即停止打入 Gas，改为记录官方赔付门户与截止期 |
| 11 | 长尾 EVM 链广播报 `insufficient fee` | 估算 `gasPrice` 低于链节点硬门槛（如 `1 gwei`） | 为每条长尾链配置 `gp_floor` 最低地板值 |
| 12 | 新 L2 账面有余额却报 `insufficient balance for rent + gas` | 链上线 **EVM 闲置租金燃烧协议（Rent Burn）** | 只读 `eth_call` **二分查找**精确最大可转金额，抢救扣租后净余额 |
| 13 | TON NFT 转移模拟失败（默认 `0.05 TON`） | 内部消息转发 Gas 预留不足 | 提至 `0.12 TON`，`response_destination` 设为接收地址自动退还余量 |
| 14 | ERC-721 `unlockIds` 后 OpenSea 仍禁售 | 合约采用**双状态软质押锁**（`isUnlocked` 与 `tokensLastStakedAt`） | 两项同时清零检测：`not isUnlocked(tid) or tokensLastStakedAt(tid) > 0` |
| 15 | 匿名 OpenSea `/auth/keys` 频繁报 `429` | 同 IP 短时重复申请触发约 10 小时限频 | 只申一次并缓存；多笔场景改用 Developer 控制台 32 位 REST API Key |
| 16 | 把 `eyJ...` 填进 `X-API-KEY` 报 `401` | 混淆了 **MCP/OIDC JWT Token** 与 **REST API Key** | 在 `Settings -> Developer` 先验证邮箱，再创建标准 32 位 REST API Key |
| 17 | 单张 NFT 报错导致整批卡死 | 缺少单件隔离与卖单优先级排序 | 先卖已就绪 NFT、新解锁放队尾自然等同步；单件失败记日志 `continue` |
| 18 | 买单被抢回滚中断后难续跑 | 提前预拉过期 SignedZone 签名 / 脚本非幂等 | 逐笔实时拉 `fulfillment_data`；启动时重查链上真实归属支持断点续传 |

---

## 五、仓库内全部 14 个文件逐一详解

| 文件 | 对应阶段 | 详细说明 |
| --- | --- | --- |
| [SKILL.md](./SKILL.md) | 全局 | AI Agent 主指令文件（YAML frontmatter + 三段隔离 + 6 红线 + Phase 0→6 SOP + 门禁表），供支持 Skill 规范的工具渐进式加载 |
| [README.md](./README.md) | 全局 | 本首页完整文档（含 6 张 Mermaid 流程图、全部速查表、Prompt 模板与 FAQ） |
| [LICENSE](./LICENSE) | 发布 | MIT 开源协议（Copyright `2026 ijiuiou0-png`） |
| [.gitignore](./.gitignore) | Phase 0 | 默认屏蔽 `.env`、`secrets/`、`output/`、`*.key`、`*.pem`、`*.wif`、`*.seed`、`*.zip`、`*.xlsx` |
| [.env.example](./.env.example) | Phase 0 | 纯占位符 API Key 模板（含 Alchemy / Zerion / DeBank / Helius / OpenSea / Blockfrost） |
| [requirements.txt](./requirements.txt) | Phase 0 | Python 依赖清单（`bip-utils` / `eth-account` / `eth-abi` / `solders` / `httpx` / `cbor2` / `PyNaCl` / `mnemonic` 等） |
| [references/01-capture-ocr-bip39.md](./references/01-capture-ocr-bip39.md) | Phase 1 | 零云端直拍、两级 OCR、BIP-39 纠偏/残缺候选推算与 5 大手写布局陷阱详解 |
| [references/02-derivation-paths-and-gap.md](./references/02-derivation-paths-and-gap.md) | Phase 2 | 全生态派生路径矩阵、动态无上限扩扫伪代码与 50+ EVM 链分层登记表 |
| [references/03-multi-agent-audit-matrix.md](./references/03-multi-agent-audit-matrix.md) | Phase 3 | 11 路并发只读子 Agent 标准分工、阳性对照铁律、NFT 实盘估值与统一 JSON/MD 报告契约 |
| [references/04-safe-consolidation-playbooks.md](./references/04-safe-consolidation-playbooks.md) | Phase 4–5 | Gas 经济学策略及 EVM / BTC / Solana / Sui / Aptos / Cosmos / Tron / TON / Cardano / Seaport 1.6 归集剧本 |
| [references/05-pitfalls-and-postmortems.md](./references/05-pitfalls-and-postmortems.md) | 全程 | 18 个实战踩坑与根因修复速查表 + HTTPS 连接与退避重试最佳实践 |
| [references/06-security-and-cleanup.md](./references/06-security-and-cleanup.md) | Phase 0/6 | 零泄露安全宪法、执行前核对清单、发布前脱敏流程与结项轮换销毁步骤 |
| [scripts/sanitize_check.py](./scripts/sanitize_check.py) | Phase 6 | 纯 Python 标准库脱敏扫描器：检测 API Key、JWT、带 Key URL、私钥/WIF、真实多链地址、个人路径与 `--extra-blocklist`（`0=PASS`, `1=FAIL`） |
| [scripts/cleanup_secrets.sh](./scripts/cleanup_secrets.sh) | Phase 6 | 交互式本地清理脚本：输入 `DELETE` 确认后删除 `secrets/photos*`、`mnemonics*.txt`、`ocr_review*.txt`，并打印 Key 轮换清单 |

---

## 六、快速上手：安装、配置、Prompt 模板与辅助脚本

### 1. 安装 Skill

```bash
# 全局安装（Antigravity / 通用 .agents 规范）
mkdir -p ~/.agents/skills
git clone https://github.com/ijiuiou0-png/multichain-wallet-recovery.git ~/.agents/skills/multichain-wallet-recovery

# 或仅安装到某个项目工作区
mkdir -p <YOUR_PROJECT>/.agents/skills
git clone https://github.com/ijiuiou0-png/multichain-wallet-recovery.git <YOUR_PROJECT>/.agents/skills/multichain-wallet-recovery
```

### 2. 配置独立工作环境（可选按需填 Key）

```bash
python3 -m venv .venv
.venv/bin/pip install -r ~/.agents/skills/multichain-wallet-recovery/requirements.txt
cp ~/.agents/skills/multichain-wallet-recovery/.env.example .env
```

| 环境变量 | 用途 | 是否必需 |
| --- | --- | --- |
| `ALCHEMY_API_KEY` | EVM 多链 RPC、ERC-20/NFT 索引、Solana RPC | 可选（强烈推荐，大幅减少限流） |
| `ZERION_API_KEY` / `DEBANK_ACCESS_KEY` | 跨链 DeFi 协议仓位解析 | 可选（无 Key 可退回公共 RPC） |
| `HELIUS_API_KEY` | Solana 增强索引备用 | 可选 |
| `OPENSEA_API_KEY` | OpenSea v2 REST 查 Offer 与拉取 `fulfillment_data` | 仅自动卖 NFT 时必需 |
| `BLOCKFROST_API_KEY` | Cardano 查询/提交备用（默认可用公共 Koios） | 可选 |

### 3. 六组可直接复制的对话 Prompt 模板

1. **离线采集与 BIP-39 校验**：
   > 「按 `multichain-wallet-recovery` 流程帮我处理 `secrets/photos/` 的手写助记词，先做纯离线 OCR、一卡双钱包与转置检查、SHA-256 去重，只导出公开地址到 `output/addresses.csv`，严禁打印任何助记词。」
2. **动态无上限扩扫**：
   > 「对这些助记词按全生态路径矩阵做动态无上限 Gap-Limit 扩扫（包含 BTC 4 种脚本 × 外部和找零链 `1/i`、Solana 3/4/5 级路径），尾部有交易或余额就继续 `+20` 扩扫。」
3. **11 路并发只读深度审计**：
   > 「启动并发只读子 Agent 按 `references/03-multi-agent-audit-matrix.md` 分工把隐藏 ERC-20、`veToken`、DeFi 金库、Solana Stake/PDA、Sui/Aptos 对象、Cosmos 扩展链和长尾 EVM 全扫一遍，遇到全 `0` 接口先做阳性对照，目标活跃链 `errors == 0`。」
4. **Gas 规划与归集预演**：
   > 「先规划内部自供 Gas 串联方案，确实没 Gas 的链合并成单一协调地址给我清单。所有脚本默认 `--dry-run` 做本地链上模拟，确认无误后再执行。」
5. **NFT 实盘 Offer 核算与变现**：
   > 「帮我查这些 NFT 在 OpenSea 上真实可执行的 Collection/Item Offer 深度（别看挂单地板价），核查合约是否带软质押双锁并扣除手续费与实时 Gas 后算净到手。」
6. **发布前脱敏与结项清理**：
   > 「帮我运行 `scripts/sanitize_check.py` 做全量脱敏检查，然后列出需要轮换的 API Key 清单和本地清理命令。」

### 4. 内置脚本命令行用法

```bash
# 发布前自动化脱敏检查（退出码 0 = PASS，1 = FAIL）
python3 scripts/sanitize_check.py .
python3 scripts/sanitize_check.py . --extra-blocklist "你的昵称,你的域名,钱包自定义标签"

# 盘点彻底结束后清理本地敏感文件（需手动输入 DELETE 确认，不会删除报告或代码）
bash scripts/cleanup_secrets.sh --target <YOUR_WALLET_SCANNER_DIR>
```

---

## 七、常见问题（FAQ）与合规脱敏声明

**Q1：没有付费 API Key 能不能跑？**
可以。基础多链现货查询可用公共 RPC，但大规模并发审计时公共节点极易触发 HTTP `429`，建议至少申请一个免费档 `ALCHEMY_API_KEY` 或 `ZERION_API_KEY`。

**Q2：整个过程会把我的助记词发给云端或 AI 吗？**
不会默认发送。标准流程下 L1 本地 OCR、BIP-39 校验纠偏、派生公开地址与并发只读审计均不接触云端助记词；只有离线实在认不出的极少数潦草页，才会在通过门禁 **G1** 取得你明确同意后才兜底识别。

**Q3：BTC 归集时怎么保证不烧掉 Ordinals / Runes 铭文？**
采用 **FIFO 1:1 邮资保护**：把所有 `330`/`546` sat 小额邮资 UTXO 排在交易输入最前，并在输出最前按等值独立输出到你的 Taproot 接收地址，仅合并纯资金 UTXO 并扣除实时手续费。

**Q4：遇到曾经被盗、现在合约冻结的 DeFi 协议怎么办？**
先直查金库余额与模拟指令响应（如返回 `InstructionFallbackNotFound 0x65` 且金库为 `0`），一旦确认冻结，**立即停止打入任何 Gas 尝试提款或关户**，转为记录官方赔付门户与截止日期。

**Q5：为什么本仓库没有包含任何真实交易示例或具体收益数字？**
为了彻底防止通过「小众 NFT 系列名、精确金额、时间点或钱包备注标签」进行链上聚类反向关联。所有实战经验均已抽象至**协议级通用规范**，并通过 `sanitize_check.py` 与 BIP-39 连续词序列核验。

---

### 合规与免责声明

- 本仓库仅收录通用方法论、脱敏工程规范与辅助检查脚本，**不包含任何真实助记词、私钥、WIF、Seed、API Key、JWT、真实钱包地址、交易哈希或个人数据**（仅保留 Seaport 1.6、OpenSea Conduit、WETH9、SPL Token、Token-2022 等全网公认的公共协议常量地址）。
- 本 Skill 仅限用于整理、审计与归集**您本人合法持有**的加密资产。任何链上操作前请务必完成 `--dry-run` 预演、核对收款地址，并在结束后立即轮换曾使用过的 API Key。
- 开源协议：[MIT License](./LICENSE)。
