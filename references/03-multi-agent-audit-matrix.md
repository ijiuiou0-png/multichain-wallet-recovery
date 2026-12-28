# 03. 多轮并发只读审计矩阵（Parallel Sub-Agent Matrix）

当钱包数量达到几十到数百组、覆盖数十条链时，单线程脚本往往耗时极长且容易被单点故障/接口限流吞掉资产。推荐采用 **「初扫 → 严格报错清零重扫 → 深度 DeFi/备用路径闪电战 → 终局零报错清零」** 的多轮并发只读架构。

---

## 1. 10–12 路并发只读子 Agent 标准分工模板

> **硬约束**：所有审计子 Agent 均为 **严格只读（Read-Only）**——禁止签名、禁止广播交易、禁止修改 `secrets/`、禁止在报告中打印助记词/私钥/API Key。每个 Agent 独立写入自己的 `.json` 与 `.md` 报告，零文件写冲突。

| Agent 编号 | 专属审计域 | 覆盖输入 | 必查盲区与输出 |
| --- | --- | --- | --- |
| **A1** | **照片对齐与特殊私钥/原生钱包** | 原始批次目录清单 | 核对 100% 照片无漏扫；识别非 BIP-39 钱包（如原生 TON）、独立 hex/WIF 私钥笔记 |
| **A2** | **存疑/残缺助记词推算（BTC + 全链）** | `ocr_review.txt` 与存疑卡片 | 展开校验和合法候选池；扫 BTC 4 脚本 + EVM 10 链 + SOL 3/4/5 级 + Sui + Aptos + Tron + Cosmos |
| **A3** | **EVM 严格零报错重扫与长尾/新链** | 全量活跃/派生 EVM 地址 | 逐链清零 HTTP 429/超时报错；覆盖 20–40+ 条长尾与当年新建 EVM L2；标记停服链 |
| **A4** | **EVM 隐藏 ERC-20 与 DeFi 金库/锁仓** | 全量有历史交易的 EVM 地址 | Alchemy `getTokenBalances` / Multicall3 + `veToken.locked()` + 借贷/再质押金库（Morpho/Lido/Ether.fi/Venus/Pendle/Curve/Uni V3 LP） |
| **A5** | **BTC 历史找零与 UTXO 扩展生态** | 全量钱包 × 4 脚本 × `0/i, 1/i` | 清零 BTC 报错；查 Ordinals/Runes/BRC-20/Fractal Bitcoin；查 LTC/DOGE/BCH/DASH/ZEC（**附阳性对照**） |
| **A6** | **Solana 备用路径、退租与深度 DeFi** | 全量钱包（含 5 级路径） | 交易报错补扫；空/垃圾 TA 退租清单（含 Token-2022 扣留费）；**原生 Stake 账户**；Marginfi / Kamino / Drift / Jito / Orca / Raydium / Parcl |
| **A7** | **Sui & Aptos 深度对象级 DeFi** | 全量 Sui/Aptos 活跃地址 | 不仅查 Coin，必须查 **NFT/对象包装的借贷/质押仓位**（如 Sui `SpoolAccount`）与 Fungible Asset |
| **A8** | **Cosmos / IBC 扩展生态** | 全量钱包 × 10+ Cosmos 链 | 逐链查银行余额 + 质押 + 解绑中 + 待领奖励（**特别重视 Noble USDC、Osmosis、Sei 等**） |
| **A9** | **其他独立 L1 与 Perps/应用层** | 全量钱包 | Tron / TON / Cardano / Starknet / MultiversX / Substrate；Hyperliquid / Polymarket / dYdX v4 |
| **A10** | **NFT 实盘买单与域名权益审计** | 有历史 NFT 交互的活跃地址 | 校验真实持仓归属（注意可能分散在 `ext:0` 与 `ext:2` 等不同子索引！）、域名到期时间、区分 Ask Floor vs **真实可执行 Offer 深度** |
| **A11** | **近期主流空投/认领合约排查** | 全量活跃 EVM & SOL 地址 | 核查当期仍开放的 Claim 合约余额与窗口截止日（关闭窗口明确标记 `CLOSED`） |

---

## 2. 两大质量铁律（防「假零余额」）

### 铁律一：阳性对照原则（Positive Control）
当某个外部 API 或公共节点对整批几十上百个钱包**全部返回 `0`** 时，绝不能直接相信「真的全空」！
- **必须**找一个区块链浏览器上已知**当前确实有余额的公开地址**，用完全相同的代码路径、前缀格式和解析逻辑查询一次。
- 若连已知非零地址也返回 `0`（例如某些 BCH API 遇到 `bitcoincash:` 前缀会静默返回 `0` 而不报错），立刻修复格式并全量重扫。

### 铁律二：严格 JSON-RPC 与分页响应校验
```python
def parse_hex_balance(resp: dict) -> int:
    # 严禁写 int(resp.get("result") or "0x0", 16) —— 会把限流/错误吞成 0!
    if "error" in resp or not isinstance(resp.get("result"), str):
        raise RuntimeError(f"Invalid RPC response: {resp}")
    res = resp["result"]
    if not res.startswith("0x"):
        raise RuntimeError(f"Non-hex RPC result: {res}")
    return int(res, 16)
```
同时注意：
- Alchemy ERC-20 / NFT 接口及部分索引 API **存在分页（`pageKey` / `next`）**，必须循环翻页直到游标为空。
- 每份子 Agent 报告末尾必须显式统计：`total_checked`、`errors`（目标为 `0`）、`actionable_hits (>= $0.05)`、`dust_hits (< $0.05)`。

---

## 3. NFT 与域名资产实盘估值的正确姿势

很多新手会被资产看板显示的「地板价总额」误导，实际上小众 NFT 极容易「有价无市」：

1. **先校验真实归属子索引**：同一助记词的 NFT 常常分布在不同子地址（例如 `m/44'/60'/0'/0/2` 而非 `0`），必须用 `getNFTsForOwner` + 合约 `balanceOf` 双重验证。
2. **先校验域名是否已过期**：对 `.eth` / `.box` 等域名逐一查询链上 `ownerOf` / `nameExpires`；已过期域名即使平台仍挂着高地板价也无法出售。
3. **只以真实可执行买单（Bid / Offer）核算可变现净值**：
   - 记录 **Collection Offer 与 Item Offer** 的每一档单价、剩余数量（depth）与过期时间。
   - **区分挂单价（Ask Floor）与卖单成交价（Top Offer）**：例如 20 张挂单地板 `$4/张`（账面 `$80`），但全网最高买单可能只有 `$0.30/张 × 15 份`（真实毛收入仅 `$4.50`）。
   - **检查买单方 WETH 余额与授权**：买方如果 WETH 不足或已撤销授权，该买单不可成交。
   - **扣除平台费 + 版税 + 实时主网 Gas**（含解锁/授权/解包/归集），只有净收益为正才值得执行。

---

## 4. 统一报告契约（Zero-Leak Schema）

每个子 Agent 产出两份文件：
- `output/audit_vN/<agent_id>.json`：机器可读的命中清单（仅含 `batch/label/path/public_addr/chain/symbol/amount/usd/status/error_count`）。
- `output/audit_vN/<agent_id>.md`：人类可读摘要（扫描规模、错误数、可行动命中、跳过/停服/冻结原因、阳性对照结果）。
- 主汇总脚本合并所有 JSON 后，输出唯一总表 `AUDIT_VN_SUMMARY.md`，并跑一次脱敏扫描确保零私钥/API Key 混入。
