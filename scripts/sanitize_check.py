#!/usr/bin/env python3
"""Pre-publish sanitization scanner for multichain-wallet-recovery (stdlib only).

Scans a directory recursively for accidental leaks before publishing a skill,
docs, or code repository:
- API keys, JWTs, keyed RPC URLs
- Raw private keys (64-hex) and Bitcoin WIFs
- Real wallet addresses (excluding a small allowlist of public protocol constants)
- Personal OS home paths (/Users/<name>/, /home/<name>/, C:\\Users\\<name>\\)
- Optional custom blocklist words (--extra-blocklist "nick,domain.eth,label")

Exit code: 0 = PASS, 1 = FAIL (leaks found).
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

# Public, well-known protocol constants allowed in technical documentation.
PUBLIC_EVM_ALLOWLIST = {
    "0x0000000000000068f116a894984e2db1123eb395",  # Seaport 1.6
    "0x1e0049783f008a0085193e00003d00cd54003c71",  # OpenSea Conduit
    "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2",  # WETH9
    "0x0000000000000000000000000000000000000000",  # Zero address
}

PUBLIC_SOL_ALLOWLIST = {
    "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",  # SPL Token Program
    "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb",  # Token-2022 Program
    "11111111111111111111111111111111",              # System Program
}

SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules"}
SKIP_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".heic", ".gif", ".pdf", ".xlsx", ".pyc", ".bin"}
SAFE_PATH_USERS = {"<user>", "<name>", "<real-user>", "username", "yourname", "user", "example"}

RULES: list[tuple[str, re.Pattern[str]]] = [
    ("api_key_zerion", re.compile(r"\bzk_[A-Za-z0-9]{16,}\b")),
    ("api_key_openai_like", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("jwt_token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("keyed_alchemy_url", re.compile(r"g\.alchemy\.com/v2/(?!YOUR_|<)[A-Za-z0-9_-]{12,}")),
    ("hex_api_key_assignment", re.compile(r"""(?:API_KEY|ACCESS_KEY|TOKEN|SECRET)\s*[:=]\s*["']?(?!YOUR_|<)[0-9a-fA-F]{28,64}["']?""")),
    ("btc_wif", re.compile(r"\b[5KL][1-9A-HJ-NP-Za-km-z]{50,51}\b")),
    ("btc_bech32_addr", re.compile(r"\bbc1[qp][a-z0-9]{25,}\b", re.IGNORECASE)),
    ("cosmos_bech32_addr", re.compile(r"\b(?:cosmos|noble|osmo|sei|celestia|inj|dym|juno|akash|neutron)1[a-z0-9]{38,}\b")),
    ("cardano_addr", re.compile(r"\baddr1[a-z0-9]{40,}\b")),
    ("tron_addr", re.compile(r"\bT[1-9A-HJ-NP-Za-km-z]{33}\b")),
    ("ton_addr", re.compile(r"\b[EU]Q[A-Za-z0-9_-]{46}\b")),
    ("raw_64_hex_secret", re.compile(r"\b0x[0-9a-fA-F]{64}\b")),
]

EVM_ADDR_RE = re.compile(r"\b0x[0-9a-fA-F]{40}\b")
SOL_ADDR_RE = re.compile(r"\b[1-9A-HJ-NP-Za-km-z]{43,44}\b")
HOME_PATH_RE = re.compile(r"(?:/Users/([A-Za-z0-9._-]+)|/home/([A-Za-z0-9._-]+)|C:\\Users\\([A-Za-z0-9._-]+))")


def scan_file(path: Path, extra_terms: list[str], self_path: Path) -> list[tuple[int, str, str]]:
    if path.resolve() == self_path.resolve():
        return []
    hits: list[tuple[int, str, str]] = []
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return []

    lower_terms = [t.strip().lower() for t in extra_terms if t.strip()]

    for lineno, line in enumerate(text.splitlines(), 1):
        for rule_name, pat in RULES:
            for m in pat.finditer(line):
                val = m.group(0)
                if rule_name == "raw_64_hex_secret" and set(val[2:].lower()) == {"0"}:
                    continue
                hits.append((lineno, rule_name, val[:24] + ("..." if len(val) > 24 else "")))

        for m in EVM_ADDR_RE.finditer(line):
            addr = m.group(0)
            if addr.lower() not in PUBLIC_EVM_ALLOWLIST:
                hits.append((lineno, "evm_address", addr[:14] + "..." + addr[-4:]))

        for m in SOL_ADDR_RE.finditer(line):
            cand = m.group(0)
            if cand in PUBLIC_SOL_ALLOWLIST:
                continue
            # Require mixed character classes typical of Base58 pubkeys to avoid plain identifiers
            if any(c.isdigit() for c in cand) and any(c.isupper() for c in cand) and any(c.islower() for c in cand):
                hits.append((lineno, "solana_base58_addr", cand[:10] + "..." + cand[-4:]))

        for m in HOME_PATH_RE.finditer(line):
            user = (m.group(1) or m.group(2) or m.group(3) or "").lower()
            if user and user not in SAFE_PATH_USERS and not user.startswith("your"):
                hits.append((lineno, "personal_home_path", m.group(0)))

        if lower_terms:
            low = line.lower()
            for term in lower_terms:
                if term in low:
                    hits.append((lineno, "custom_blocklist", f"<matched:{len(term)}chars>"))

    return hits


def main() -> int:
    ap = argparse.ArgumentParser(description="Scan directory for secrets, addresses, and personal fingerprints.")
    ap.add_argument("target", nargs="?", default=str(Path(__file__).resolve().parent.parent), help="Directory to scan")
    ap.add_argument("--extra-blocklist", default="", help="Comma-separated personal strings/labels/domains to forbid")
    args = ap.parse_args()

    target = Path(args.target).resolve()
    if not target.exists():
        print(f"ERROR: target does not exist: {target}", file=sys.stderr)
        return 2

    extra_terms = [x for x in args.extra_blocklist.split(",") if x.strip()]
    self_path = Path(__file__).resolve()
    all_hits: list[tuple[str, int, str, str]] = []
    file_count = 0

    for root, dirs, files in os.walk(target):
        dirs[:] = [d for d in sorted(dirs) if d not in SKIP_DIRS]
        for fname in sorted(files):
            fpath = Path(root) / fname
            if fpath.suffix.lower() in SKIP_EXTS:
                continue
            if fpath.name == ".env":
                all_hits.append((str(fpath.relative_to(target)), 0, "real_env_file_present", ".env must not be published"))
                continue
            file_count += 1
            for lineno, rule, snippet in scan_file(fpath, extra_terms, self_path):
                all_hits.append((str(fpath.relative_to(target)), lineno, rule, snippet))

    print(f"Scanned {file_count} text files under {target}")
    if all_hits:
        print(f"SANITIZE_CHECK: FAIL ({len(all_hits)} finding(s))")
        for rel, ln, rule, snip in all_hits:
            print(f"  {rel}:{ln}: [{rule}] {snip}")
        return 1

    print("SANITIZE_CHECK: PASS (0 findings)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
