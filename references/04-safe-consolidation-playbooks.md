# 04. 分链安全归集与 NFT 接单变现执行剧本

所有归集脚本必须内置：**默认 `--dry-run`（绝不广播）**、**派生公钥 100% 断言匹配**、**交易前本地模拟**、**逐笔 CSV 交易日志**、**零明文打印**。

---

## 1. Gas 经济学总策略：少补、少浪费、全额回退

1. **优先内部自供 Gas 串联**：在同一批已扫出的有余额地址里，挑出一个余额适中的地址作为本地启动种子（Fee Payer / Sponsor），先给其他缺 Gas 的地址小额补种，清空所有大头与退租账户后再把种子地址本身清空归集。
2. **必须外部补 Gas 时，只补单一协调地址**：绝不让用户往 10 个分散地址分别打 Gas（既易出错又浪费跨地址手续费）。向用户清晰列出：**链名 + 唯一协调地址 + 精确金额 + 完成后预计总回款（含剩余种子）**。
3. **收益门槛守卫（Profitability Guard）**：单笔归集/吃单前实时计算 `expected_net_value > est_gas_cost`；若主网 Gas 飙升导致倒贴，自动跳过并记录。

---

## 2. 分链专属执行剧本

### 2.1 EVM（原生币 / ERC-20 / `veToken`）
- **EIP-1559 动态费用**：读取最新区块 `baseFeePerGas` 与 `eth_maxPriorityFeePerGas`，设合理倍增系数（通常 `maxFee = 1.2~1.4 × baseFee + maxPrio`）。
- **最后清空交易（Tight Drain）**：`send_value = balance - 21000 * maxFeePerGas`（紧缓冲 `1.15 × baseFee + min_prio`），尽可能少留粉尘。
- **OP-Stack L2 数据费预留**：对 Base / Optimism / Shape / Morph 等 L2，预留小额 L1 Data Fee 缓冲，防止 `insufficient funds for gas * price + value`。
- **长尾链 `gp_floor`**：部分低活跃链节点拒绝过低 `gasPrice`（如 `OKTC` 最低 `1 gwei`），支持按链配置最低地板值。
- **`veToken` 锁仓解押**：查 `locked(addr)` 确认 `end <= now` 后，按顺序执行 `withdraw()` → `transfer(dest, balance)`。

### 2.2 Bitcoin（含 Ordinals / Runes 邮资保护）
- **严格区分「纯资金 UTXO」与「邮资/铭文 UTXO」（`<= 546 sat` 或 `330 sat`）**。
- **FIFO 1:1 邮资保护策略**：构建交易时将每个小额邮资 UTXO 放在输入最前，并在输出最前按 **1:1 完全相等的面额**独立输出到接收 Taproot 地址；仅将纯资金 UTXO 扣除矿工费（按 mempool 实时费率）后的余量放到最后一个找零输出。
- 同时兼容 `P2PKH`（Legacy）、`P2SH-P2WPKH`、`P2WPKH`、`P2TR` 签名。
- 尘限低于 `330 sat`（Taproot）的 UTXO 强行合并反而亏手续费，直接跳过并记录在 `btc_skipped.csv`。

### 2.3 Solana（SPL / Token-2022 退租、原生 Stake 与 DeFi PDA）
1. **共享 `fee_payer` 批量销毁关户退租**：
   - 仅关闭零余额账户或经用户显式授权的垃圾代币账户（严禁未经授权烧毁未知价值 NFT/代币）。
   - 指令组装：
     - **Token-2022 带扣留手续费（`transferFeeAmount.withheldAmount > 0`）**：必须先前置 `HarvestWithheldTokensToMint`（program=`TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`, opcode=`bytes([26, 4])`, accounts=`[mint (writable), ta (writable)]`，免权限可调用），否则 `CloseAccount` 会报 `0x23`。
     - 非零余额账户：`BurnChecked`（opcode=`15` + `<Q amount` + `u8 decimals`, accounts=`[ta (w), mint (w), owner (signer)]`）。
     - 关户退租：`CloseAccount`（opcode=`9`, accounts=`[ta (w), dest (w), owner (signer)]`）。
   - 每批最多 4–5 个账户；广播前**必须跑 `simulateTransaction` (`sigVerify: false`)**，若批模拟失败，自动降级为**逐个单账户交易**，隔离坏账（如 `frozen` 冻结账户）而不拖垮整批。
   - 收尾将 `fee_payer` 余额 `bal - 5000 lamports` 全额退回用户接收地址。
2. **原生 Stake 解押提取**：
   - 识别状态为 `DEACTIVATED_WITHDRAWABLE` 的质押账户（退激活 epoch 已过），直接调用原生 `StakeProgram::Withdraw` 提至接收地址，无需等待冷却期。
3. **DeFi PDA 关户退租（以 Marginfi v2 为例）**：
   - 确认负债为 `0` 且无大额剩余抵押后，调用关闭账户指令；若报错 `AccountNotEnoughKeys (3005)`，检查新版本是否需要追加衍生 PDA（如 `[b"rebalance_fee_pool", marginfi_account]`）。
4. **遇被盗冻结协议**：先直查合约金库余额与模拟指令响应；若金库为 `0` 且全指令返回 `InstructionFallbackNotFound (0x65)`，立即放弃链上交互，严禁再转入 SOL/USDC。

### 2.4 Sui 与 Aptos（Move 生态）
- **Sui Sponsored PTB（强烈推荐）**：由单一拥有极小额 SUI 的本地地址作为 `gas_owner`（Sponsor），构建可编程交易块（PTB）原子完成：
  1. DeFi 对象解押/赎回（如借贷协议 `SpoolAccount` 取回全部本息）
  2. 现货 Coin（`USDT` / `wUSDT` / `xSUI` / 生态代币）一次性转至接收地址
  3. 仅消耗极低净 Gas，结束后将剩余 SUI 退回接收地址。
- **提醒用户桥接资产兑换路径**：Sui 上某些历史跨链 `wUSDT` 不能直接充入交易所，应明确告知在原生 DEX（如 Aftermath 等）兑换成 `SUI` 或原生 `USDC` 后再提现。
- **Aptos**：按顺序逐户转出原生 `APT` 并保留精确单笔 Gas；注意 429 退避重试。

### 2.5 Cosmos / IBC 与跨链归集（以 Noble USDC → Base 为例）
- 遇到某条 IBC 链多子地址持有稳定币且临近协议停用/迁移（如 Circle 旧版 Noble USDC 停用窗口）：
  1. 先用 `MsgSend` 将所有子地址汇总至单个协调地址（预留单笔手续费）。
  2. 再通过 **CCTP / Skip Go Smart-Relay** 一键跨链直达主流 EVM L2（如 Base 原生 USDC），既省去用户提供多条冷门链地址，又极低中继费。
- **Sei**：如用户仅提供 Sei EVM (`0x...`) 地址，可直接调用 `/seiprotocol.seichain.evm.MsgSend` 或官方关联转换路径从 `sei1...` 直达 `0x...`。

### 2.6 其他非 EVM L1（Tron / TON / Cardano）
- **Tron (`TRX`)**：若目标 `T...` 为新未激活地址，首次转账必须预留额外激活费（约 `1.1–1.2 TRX`）。
- **TON (`TON` + DNS NFT)**：
  - 广播前**必须调用 `tonapi.io/v2/traces/emulate`** 验证 `exit_code == 0`。
  - 转移域名/NFT 时，将转发 Gas 留足（如 `0.12 TON`），并正确设置 `response_destination` 为用户接收地址，多余 Gas 会自动退回用户！
  - 最后一笔原生 TON 转出使用 `send_mode = 128`（携带全部剩余余额并扣自身手续费）。
- **Cardano (`ADA` + Native Tokens)**：
  - 可纯 Python 实现（`cbor2` + BIP32-Ed25519 Kholaw 签名 + Koios `/submittx` 提交）。
  - 携带原生代币（Multi-Asset）的输出必须满足链上 **min-UTxO** 最低 ADA 要求，否则节点拒收。

---

## 3. NFT 实时接 Offer 自动变现剧本（OpenSea Seaport 1.6）

适合处理多张低流动性 ERC-721 / ERC-1155 且存在真实买单（Collection Offer）的清仓场景：

1. **合约源码与锁状态双查**（通过 Sourcify v2 API 获取代理与实现合约 ABI/源码）：
   - 警惕合约内建**软质押/任务锁**（部分 ERC-721 游戏/任务合约的转移检查会同时依赖 **`isUnlocked(tid)`** 和 **`tokensLastStakedAt(tid) == 0`** 两项状态！只查其中一项会漏解锁）。
   - 一笔 `unlockIds(locked_ids)` 批量解锁全部锁定 NFT，并调用 OpenSea 刷新接口触发索引同步。
2. **盘口与对手方预检**：
   - 检查 `isApprovedForAll(owner, OpenSeaConduit 0x1E0049783F008A0085193E00003D00cd54003c71)`（已授权则省掉一笔 Gas）。
   - 查买方地址 `WETH (0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2)` 实时余额与对 OpenSea Conduit 的 allowance。
3. **API 鉴权与时效控制**：
   - 使用 **OpenSea REST API Key**（32 位十六进制字符串，**不要**混用 OIDC/MCP JWT Token `eyJ...`）；从 `.env` 读取 `OPENSEA_API_KEY`，严禁高频重复请求匿名签发接口（容易触发 10 小时级 IP 限频）。
   - Seaport 1.6 的 **SignedZone (`0x000056f7...`)** 订单签名时效极短（约数十秒），**必须卖一张拉一张 `POST /api/v2/offers/fulfillment_data`**，切勿提前一次性预拉全部订单。
4. **Seaport 1.6 ABI 编码要点**（目标合约 `0x0000000000000068F116a894984e2DB1123eB395`）：
   - 直接用响应体 `transaction.function` 原文计算 4 字节 selector (`keccak(fn)[:4]`)。
   - 同时支持 `fulfillAdvancedOrder` 与 `matchAdvancedOrders`。
   - 对数值字段使用 `int(str(v), 0)` 同时兼容十进制字符串与 `0x` 十六进制（如 `salt`）。
   - 每次签名广播前**必跑 `eth_call` + `eth_estimateGas`**；对单张 `Trading is not enabled` 错误只记日志跳过，切勿中断整批。
5. **自动解包续 Gas 与终局归集**：
   - 循环卖单期间，一旦钱包原生 ETH 低于阈值且 `WETH.balanceOf > 0`，自动调用 `WETH.withdraw(bal)` 续命 Gas。
   - 全部卖完后：剩余 WETH 全额 `withdraw` → 若同助记词另有其他子地址有可卖 NFT，优先内部拨付小额 Gas → 全部完成后按紧余量（`bal - 21000 * maxFee`）分别清空至用户主 EVM 地址。
6. **幂等性设计**：每轮循环前重新查 `ownerOf(tid)` / `balanceOf(owner, tid)`，任何单笔因买方撤单/被抢而回滚时，直接重跑同一脚本即可无缝从断点续接。
