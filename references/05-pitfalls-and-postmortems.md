# 05. 18 个实战踩坑与根因修复速查表

按「症状 → 根因 → 精确修复方案」整理，全部已匿名化至协议级通用经验。

| # | 现象 / 报错 | 根因 | 精确修复方案 |
| ---: | --- | --- | --- |
| 1 | 批量扫描后多条链出现莫名全 `0` 或少几百美元 | 公共节点/索引 API 返回 HTTP `429` 或 `error` 字段时，代码 `resp.get("result") or "0x0"` 把异常静默吞成了 `0` | 强制校验 `"error" not in resp` 且 `isinstance(result, str) and result.startswith("0x")`，异常必须入队重试，目标 `errors == 0` |
| 2 | BCH 全量钱包返回全 `0` 且 `errors == 0` | 某些区块链浏览器 API 遇到 `bitcoincash:` 前缀不报错，直接静默返回 `0` | **严格执行阳性对照**；剥离 `bitcoincash:` 前缀后用已知非零地址验证通过再全量重扫 |
| 3 | 子地址扩扫停在 `50` 或 `100`，漏掉尾部大量资金 | 把 gap-limit 当成固定硬上限 | 改用**动态无上限扩扫**：只要尾部出现余额或交易，就持续按 `+20` 向后扩展，直到连续 20 个全空 |
| 4 | 某个看似 24 词的手写卡怎么也校验不过 | 实际是**两张独立的 12 词钱包**写在了一张纸上，或发生了行列转置 | 校验失败时自动尝试 `[0:12]` / `[12:24]` 拆分验证 + 行列转置 + 序号重排 |
| 5 | Solana 硬件钱包旧助记词扫出来全是空的 | 只扫了常见 4 级路径 `m/44'/501'/i'/0'` | 补扫 3 级 `m/44'/501'/i'` 及**硬件钱包 5 级路径 `m/44'/501'/i'/0'/0'`** |
| 6 | BTC 扫遍接收地址全空，却确认当年存过钱 | 漏扫了内部**找零链 `change = 1`**（尤其是 Legacy `P2PKH` `m/44'/0'/0'/1/i`） | 四种脚本类型全部同时扫 `change = 0` 和 `change = 1` |
| 7 | Solana Token-2022 空代币账户 `CloseAccount` 报错 `0x23` | 账户内存在 `transferFeeAmount.withheldAmount > 0`（未归集扣留费） | 先前置免权限指令 `HarvestWithheldTokensToMint`（opcode `[26, 4]`），再执行 `CloseAccount`（opcode `9`） |
| 8 | Solana 批量销毁 NFT 时整批失败 | 混入了状态为 `frozen` 的永久冻结账户，或个别异常 Mint | 先用 `getAccountInfo(jsonParsed)` 跳过 `state == "frozen"`；模拟失败时**自动降级为单账户交易**隔离失败项 |
| 9 | Solana 某借贷协议（如 Marginfi v2）关户报 `3005 AccountNotEnoughKeys` | 协议升级后 `close_account` 指令新增了必填账户（`rebalance_fee_pool` PDA） | 推导 `[b"rebalance_fee_pool", marginfi_account]` PDA 追加进账户列表并通过 `simulateTransaction` 校验 |
| 10 | Solana 某协议（如被攻击后冻结的 Drift v2）所有指令报 `0x65` | 协议遭受重大攻击后金库归零、主合约被冻结为存根（`InstructionFallbackNotFound`） | 先直查金库余额确认是否归零；一旦确认冻结，**严禁打入任何 SOL/USDC**，转为记录官方赔付门户与截止期 |
| 11 | 长尾 EVM 链（如 `OKTC`）广播报 `insufficient fee` | 默认估算 `gasPrice`（如 `0.11 gwei`）低于链节点硬门槛（`1 gwei`） | 为每条长尾链配置 `gp_floor`（最低地板 Gas Price） |
| 12 | 某些新 L2（如 `BEVM / GEB`）有账面余额却一直提示 `insufficient balance for rent + gas` | 链上线了 **EVM 闲置租金燃烧协议（Rent Burn）**，实际可提额远小于账面余额 | 使用只读 `eth_call` **二分查找**精确最大可转金额，抢救扣租后的真实净余额 |
| 13 | TON NFT 转移模拟失败（默认 `0.05 TON`） | Jetton / NFT 内部消息转发 Gas 预留不足 | 提升转发附带金额至 `0.12 TON`，并将 `response_destination` 设为接收地址（多余 Gas 自动退回） |
| 14 | ERC-721 执行 `unlockIds` 之后，OpenSea 仍报 `Trading is not enabled for this item` | 合约采用**双状态质押锁**（`isUnlocked == true` **且** `tokensLastStakedAt == 0`），初检只查了 `isUnlocked` | 两个状态同时检查：`not isUnlocked(tid) or tokensLastStakedAt(tid) > 0`；全部清零后再刷新 OpenSea 元数据 |
| 15 | 调用 OpenSea 匿名 `/api/v2/auth/keys` 连续测试后报 HTTP `429`（等待 10 小时） | 同 IP 短时间内多次请求匿名临时 Key 接口触发了长周期限频 | 只申请一次并缓存；生产/多笔场景直接使用 OpenSea Developer 控制台申请的 **32 位 REST API Key** |
| 16 | 把 OpenSea `eyJ...` 字符串填进 `X-API-KEY` 报 `401 Invalid API key` | 混淆了 **MCP / OIDC JWT Token**（`eyJ...`）与 **REST API Key**（32 位 hex） | 在 OpenSea `Settings -> Developer` 先验证邮箱，再创建标准 REST API Key |
| 17 | NFT 接单脚本中某 1 张因 `Trading is not enabled` 直接 `return` 导致其余就绪 NFT 与其他集合全卡死 | 缺少单件隔离与优先级排序 | 始终将已解锁就绪的 NFT 排在前面先卖，新解锁的放后面自然等待索引同步；单件超重试上限仅记 `SKIPPED_DISABLED` 并 `continue` |
| 18 | 跨链脚本/卖单运行到一半因单笔买单被抢回滚而中断 | 未把状态视为幂等或预拉过期 SignedZone 签名 | 实时拉取单笔 `fulfillment_data`（不预拉）；所有脚本启动时重新查链上真实归属/余额，支持原命令直接重跑断点续传 |

---

## 附：Python SSL / HTTPS 偶发 EOF 与 urllib 限制
- 在部分网络环境下，`urllib.request` 请求 RPC / REST API 易遇到 `[SSL: UNEXPECTED_EOF_WHILE_READING]` 或被部分公共节点拦截（`403`）。
- **最佳实践**：统一使用 `requests.Session()` 或 `httpx.Client()` 复用连接，配合指数退避重试（`429/502/503/504/SSLError`）与多节点 Fallback 列表。
