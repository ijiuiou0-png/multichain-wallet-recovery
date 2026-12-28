# 02. 全生态派生路径矩阵、动态扩扫与链分层手册

## 1. 全生态派生路径矩阵（Derivation Paths）

不要只扫默认索引 `0`！实战中大量资产藏在**历史钱包路径、硬件钱包账户层、BTC 找零链及 Solana 5 级路径**上。

### 1.1 EVM（以太坊及全部兼容链）
| 钱包风格 | 派生路径模板 | 扫描策略 |
| --- | --- | --- |
| BIP-44 标准（MetaMask / OKX / Rabby / OneKey） | `m/44'/60'/0'/0/{i}` | **动态无上限扩扫 `i = 0, 1, 2...`** |
| Ledger Live | `m/44'/60'/{a}'/0/0` | 扩扫 `a = 0..19+`（有活跃继续扩） |
| Ledger Legacy / MEW | `m/44'/60'/0'/{i}` | 至少扫 `i = 0..9` |
| Coin-Type 特殊 / 备用账户 | `m/44'/60'/{a}'/0/{i}` | 对重点硬件备份钱包扩展 `a = 1..5, i = 0..5` |

### 1.2 Bitcoin（BTC）与 UTXO 生态
> **极其关键**：除了外部接收链 `change = 0`，**必须同时扫描内部找零链 `change = 1`**！大量历史大额余额藏在 Legacy `P2PKH` 的 `1/0`、`1/1` 找零地址上。

| 地址类型 | 派生路径（外部 / 找零） | 前缀 | 生态与备注 |
| --- | --- | --- | --- |
| Taproot（`P2TR`） | `m/86'/0'/0'/{0,1}/{i}` | `bc1p...` | Unisat / OKX / Ordinals / Runes / BRC-20 |
| Native SegWit（`P2WPKH`） | `m/84'/0'/0'/{0,1}/{i}` | `bc1q...` | 现代标准钱包首选 |
| Nested SegWit（`P2SH-P2WPKH`） | `m/49'/0'/0'/{0,1}/{i}` | `3...` | 旧版兼容钱包 |
| Legacy（`P2PKH`） | `m/44'/0'/0'/{0,1}/{i}` | `1...` | **重点检查 `change=1` 找零余额** |
| **Fractal Bitcoin (`FB`)** | 复用 BTC `P2TR` / `P2WPKH` 路径 | `bc1p...`/`bc1q...` | 独立节点/API 查余额（注意与 BTC 主网隔离） |
| **UTXO 分叉/山寨币** | LTC (`2'`) / DOGE (`3'`) / BCH (`145'`) / DASH (`5'`) / ZEC (`133'`) | 各自前缀 | 注意 **BCH 去掉 `bitcoincash:` 前缀**测试阳性对照 |

### 1.3 Solana（SOL）
| 钱包风格 | 派生路径模板 | 备注 |
| --- | --- | --- |
| Phantom / OKX / Solflare 标准 4 级 | `m/44'/501'/{i}'/0'` | **动态无上限扩扫 `i = 0, 1, 2...`** |
| 历史 Trust / 早期 CLI 3 级 | `m/44'/501'/{i}'` | 常见冷门遗漏路径 |
| **硬件钱包 5 级路径（Ledger / Nano）** | `m/44'/501'/{a}'/0'/{i}'` | **高频盲区！务必单独全量扫一遍** |

### 1.4 Move / Cosmos / 其他独立 L1 生态
| 生态 | 派生路径 / 算法 | 关键细节 |
| --- | --- | --- |
| **Sui (`SUI`)** | `m/44'/784'/{a}'/0'/{i}'` (Ed25519) | 除 `SUI` 外必须查所有自定义 Coin 对象与 DeFi `SpoolAccount` |
| **Aptos (`APT`)** | `m/44'/637'/{a}'/0'/{i}'` (Ed25519) | 需查 `0x1::coin::CoinStore` 与 Fungible Asset (`FA`) |
| **Cosmos / IBC 扩展生态** | `m/44'/118'/0'/0/{i}` (secp256k1) | 同步派生 Cosmos Hub (`cosmos1`), **Noble (`noble1`)**, Osmosis (`osmo1`), Sei (`sei1`), Celestia, Injective (`60'`), Dymension (`60'`), Juno, Akash, Neutron 等 |
| **Tron (`TRX`)** | `m/44'/195'/0'/0/{i}` | Base58Check (`T...`)；新收款地址首次转入需预留激活费 |
| **TON (`TON`)** | 原生 TON 24 词（HMAC-SHA512 / Ed25519） | 必须同时扫 `v3r2`、`v4r2`、`v5r1` 合约地址 + Jetton + DNS NFT |
| **Cardano (`ADA`)** | `m/1852'/1815'/0'/0/{i}` + Stake `2/0`（BIP32-Ed25519 Kholaw） | 需使用支持 Kholaw 的派生实现，同时查询 Native Tokens |
| **Starknet (`STRK`)** | ArgentX / Braavos 专用派生 | 区分未部署预计算地址 vs 已部署合约账户 |
| **Substrate / 波卡系** | `sr25519` / `ed25519` (如 Analog / DOT / KSM) | 不同链 SS58 Prefix 不同，先核对链官方前缀 |
| **Perps / 应用层** | Hyperliquid / Polymarket v2 / dYdX v4 | HL/Polymarket 复用 EVM 地址但需查独立 API；dYdX v4 用 `dydx1` |

---

## 2. 动态无上限扩扫算法（Dynamic Unbounded Gap-Limit）

实战中最常见的重大漏扫就是把子地址扫描上限写死在 `50` 或 `100`——如果用户用同一个硬件钱包生成了上百个空投/交互子号，写死上限就会直接丢掉后面的资产。

### 标准扩扫伪代码
```python
def discover_active_indices(derive_addr_fn, is_active_fn, initial_cap=20, step=20, gap_limit=20):
    """
    is_active_fn(addr) 必须同时检查: 实时余额 > 0 OR 历史交易数 (tx_count) > 0
    只要在尾部遇到任意活跃地址，就持续往后扩扫，绝不设硬上限。
    """
    idx = 0
    last_active = -1
    active_list = []
    cap = initial_cap

    while idx < cap:
        addr = derive_addr_fn(idx)
        if is_active_fn(addr):
            active_list.append((idx, addr))
            last_active = idx
            # 只要离当前上限不足 gap_limit，自动再往后扩 step 个
            if last_active + gap_limit >= cap:
                cap = last_active + gap_limit + step
        idx += 1

    # 额外复核: 对曾发现多子地址的重点钱包，收尾后再往后多探 2 步确认确实彻底归零
    return active_list
```

### 实操优化
- 使用**批量 RPC / Multicall3 / `getMultipleAccounts`** 一次拉 50–100 个地址，大幅降低网络往返。
- 区分「**零余额且零历史交易**」与「**零余额但有历史交易**」：后者必须加入活跃池，留给 Phase 3 扫 DeFi 质押/锁仓/空投/NFT/退租！
- 严格校验批量返回值：若某批次返回 `429`、超时或非十六进制字符串，**绝不能记为 `0`**，必须加入重试队列。

---

## 3. EVM 多链分层扫描清单（50+ 链参考）

| 分层 | 代表链 | 扫描优先级与要点 |
| --- | --- | --- |
| **Tier 1：核心主链与大 L2** | Ethereum, Arbitrum, Optimism, Base, BSC, Polygon, Avalanche, Linea, Scroll, zkSync Era | 必扫：原生币 + 稳定币 + 隐藏 ERC-20 + DeFi + NFT + 域名 |
| **Tier 2：高频长尾 EVM 链** | opBNB, Gnosis, Merlin, B² Network, X Layer, OKTC, Morph, Berachain, Sonic, Story, Ronin, Moonriver, Gravity, MegaETH, Shape, BEVM/GEB | 必扫原生币；部分链有独特 Fee/Rent 规则（如 L1 data fee、最低 `gp_floor`、闲置租金燃烧） |
| **Tier 3：新兴与冷门 L2（按年度更新）** | Arc Mainnet, Robinhood Chain 及当年新上线 EVM Rollup | 定期用 Chainlist / 官方文档补充 RPC 并排查 |
| **已停服/冻结链登记** | 如历史上停服或停止出块的 Blast / Botanix / Lisk / Mint / Polygon zkEVM 等 | 单独标记状态为 `SUNSET/FROZEN`，避免反复浪费时间重试 |
