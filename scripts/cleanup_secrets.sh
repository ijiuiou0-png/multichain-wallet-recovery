#!/usr/bin/env bash
# Safely clean up local wallet photos, mnemonics, and OCR review drafts after consolidation.
# Usage:
#   bash scripts/cleanup_secrets.sh --target <YOUR_WALLET_SCANNER_DIR>
#   bash scripts/cleanup_secrets.sh --target <YOUR_WALLET_SCANNER_DIR> --yes

set -euo pipefail

TARGET=""
AUTO_YES=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      TARGET="${2:-}"
      shift 2
      ;;
    --yes)
      AUTO_YES=1
      shift
      ;;
    -h|--help)
      echo "Usage: bash scripts/cleanup_secrets.sh --target <DIR> [--yes]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 2
      ;;
  esac
done

if [[ -z "$TARGET" ]]; then
  echo "ERROR: Please specify --target <YOUR_WALLET_SCANNER_DIR>" >&2
  exit 2
fi

if [[ ! -d "$TARGET/secrets" ]]; then
  echo "INFO: No secrets/ directory found under $TARGET. Nothing to clean."
  exit 0
fi

echo "即将清理以下目录中的敏感原始文件（不会删除 output/ 报告或本 Skill 脚本）："
echo "  - $TARGET/secrets/photos/*"
echo "  - $TARGET/secrets/photos_batch*/*"
echo "  - $TARGET/secrets/mnemonics*.txt"
echo "  - $TARGET/secrets/ocr_review*.txt"
echo "  - $TARGET/.env (如确认不再运行脚本)"
echo

if [[ "$AUTO_YES" -ne 1 ]]; then
  read -r -p "确认已经完成全部核验并已备份公开报告？输入 DELETE 继续: " confirm
  if [[ "$confirm" != "DELETE" ]]; then
    echo "已取消，未删除任何文件。"
    exit 0
  fi
fi

rm -rf "$TARGET"/secrets/photos/* "$TARGET"/secrets/photos_batch*/* 2>/dev/null || true
rm -f "$TARGET"/secrets/mnemonics*.txt "$TARGET"/secrets/ocr_review*.txt 2>/dev/null || true

echo "已清理 secrets/ 下的照片、助记词与复核草稿。"
echo
echo "=== 结项安全收尾提醒 ==="
echo "1. 如不再重跑脚本，请手动删除或妥善保管: $TARGET/.env"
echo "2. 立即前往各平台控制台作废并轮换曾使用过的全部 API Key / Token:"
echo "   - RPC / 索引节点（如 Alchemy / Helius / Infura）"
echo "   - 资产组合平台（如 Zerion / DeBank）"
echo "   - NFT 市场（如 OpenSea Developer REST API Key 与 MCP/OIDC Token）"
echo "3. 检查手机「最近删除」相册及 iCloud/网盘同步目录，确认无残留照片。"
