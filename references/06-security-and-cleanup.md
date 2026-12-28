# 06. 零泄露安全宪法、执行门禁与脱敏销毁清单

## 1. 零泄露安全宪法（全生命周期）

| 环节 | 强制要求 | 禁止行为 |
| --- | --- | --- |
| **目录与 Git** | 工作区根目录 `.gitignore` 必须包含 `.env`、`secrets/`、`output/`、`*.key`、`*.pem` | 将照片、助记词文本、真实交易日志提交进 Git |
| **代码与脚本** | 所有 Key 从 `.env` 或环境变量读取；日志打印前脱敏 URL 路径中的 Key | 在源码或 shell 命令历史中硬编码 API Key / 助记词 |
| **终端与报告** | 仅输出公开地址、掩码/哈希指纹、交易哈希（仅用户私有报告）、余额与错误类型 | 打印助记词、BIP-39 Passphrase、私钥、WIF、Seed、API Key |
| **多 Agent 协作** | 只读审计 Agent 仅读取公开地址文件 `output/addresses.csv` | 向只读子 Agent 的 Prompt 传入明文助记词或 API Key |
| **对外分享/发布** | 分享任何 Skill、脚本、复盘文章前必跑 `sanitize_check.py` | 保留真实地址、小众 NFT 系列名、个人域名、本地用户名路径、精确总金额指纹 |

---

## 2. 执行前门禁清单（Pre-Execution Gate Checklist）

在把任何脚本从 `--dry-run` 切换到 `--execute` 之前，逐项打勾：

- [ ] **地址核对**：所有链的接收地址均由用户本人提供，校验和/Bech32/前缀均正确。
- [ ] **公钥断言**：脚本派生每个私钥后，已显式断言派生地址与预期源地址 100% 相等（mismatch 直接抛出异常中断）。
- [ ] **模拟通过**：
  - EVM：`eth_call` + `eth_estimateGas` 均通过（含 `1.2x` Gas Limit 余量）
  - Solana：`simulateTransaction` 返回 `err=None`
  - TON：`/v2/traces/emulate` 返回 `exit_code == 0`
- [ ] **盈利性核验**：预期净到手明显大于链上 Gas + 平台手续费 + 跨链/激活费。
- [ ] **不可逆授权**：若涉及销毁代币/NFT 关户或低价接受 Offer，用户已看过清单并明确回复确认。
- [ ] **协议健康度**：目标合约未发生近期黑客攻击/暂停/冻结；交互合约地址已与官方文档/区块浏览器核对，非钓鱼合约。

---

## 3. 对外发布前脱敏核验流程

要将整理好的文档、工具或 Skill 发布到 GitHub / 博客 / 社区时，按下面 3 步彻底去标识化：

1. **检查并替换四大类指纹**：
   - **直接密钥类**：助记词、私钥、WIF、JWT、RPC/REST API Key。
   - **直接地址类**：收款地址、源钱包地址、中转地址、真实交易哈希（仅允许保留 Seaport、WETH、SPL Token 等全网公认的公共协议常量地址）。
   - **身份与路径类**：操作系统用户名路径（如 `/Users/<user>/`）、姓名、社媒 handle、ENS/域名、自定义钱包笔记标签（如某硬件编号/某页码备注）。
   - **链上关联指纹类**：精确总资产金额、精确小额单笔金额、非常小众的 NFT 系列名或照片/钱包精确总数（避免被链上数据分析反向关联到特定地址簇）。
2. **运行自动化扫描器**：
   ```bash
   python3 scripts/sanitize_check.py .
   python3 scripts/sanitize_check.py . --extra-blocklist "你的昵称,你的域名,你的钱包标签"
   ```
3. **确认结果**：必须输出 `SANITIZE_CHECK: PASS`（退出码 `0`）且人工抽查无残留后再对外发布。

---

## 4. 盘点结项后的清理与密钥轮换手册

### 4.1 立即轮换全部曾接触过对话/云端环境的 Key
- [ ] **Alchemy / Helius / Infura 等 RPC 控制台**：作废旧 Key，按需重建新 Key。
- [ ] **Zerion / DeBank 等组合分析平台**：作废旧 Key。
- [ ] **OpenSea Developer**：作废旧 REST API Key，并删除/撤销任何曾发出的 OIDC / MCP Token。
- [ ] 若曾在任何临时浏览器或设备上登录过钱包或开发者后台，确认退出登录并清理剪贴板。

### 4.2 彻底销毁本地敏感原始数据
确认最终报告已妥善保存、且不再需要补扫任何新批次后，由用户亲自执行：

```bash
bash scripts/cleanup_secrets.sh --target <YOUR_WALLET_SCANNER_DIR>
```

脚本会交互式列出即将删除的文件范围（`secrets/photos/*`、`secrets/mnemonics*.txt`、`secrets/ocr_review*.txt` 等），输入 `DELETE` 确认后彻底移除，**不会**误删纯公开报告或本 Skill 代码本身。

### 4.3 残余安全复查
- 确认云端同步目录（iCloud Drive、Dropbox、OneDrive、桌面自动同步）中没有误存 `secrets/`。
- 确认手机「最近删除」相册已被彻底清空。
- 确认 `.env` 已随工作区妥善处理或删除。
