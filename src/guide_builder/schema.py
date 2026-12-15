"""Authoritative data loading and structural validation (zero-mutation)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

REQUIRED_CONFIG_KEYS = (
    "siteName",
    "repoName",
    "basePath",
    "siteTagline",
    "footerNote",
    "purchaseLabel",
)

REQUIRED_PRODUCT_KEYS = (
    "id",
    "product",
    "cat",
    "cat_label",
    "board",
    "board_label",
    "band",
    "band_label",
)

VALID_BOARDS = {"daily", "rx"}

# Independent v32 listing namespace (AD-63 section 1 / plan 3.1).  The value is
# shared verbatim with the offline policy layer verification/v32_policy.py so
# the schema and the admission harness cannot drift on the tier contract.
LISTING_TIER_PURCHASE_VERIFIED = "purchase_verified_pending_results"


class SchemaError(ValueError):
    """Raised when authoritative data or site config fails validation."""


def load_config(config_path: Path) -> dict[str, Any]:
    """Load and validate site configuration from src/config.json."""
    if not config_path.is_file():
        raise SchemaError(f"缺少站点配置文件：{config_path}")
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SchemaError(f"配置文件解析失败：{exc}") from exc

    if not isinstance(config, dict):
        raise SchemaError("配置文件顶层必须为 JSON 对象")

    for key in REQUIRED_CONFIG_KEYS:
        val = config.get(key)
        if not isinstance(val, str) or not val.strip():
            raise SchemaError(f"配置文件缺少有效字段：{key}")

    return config


def load_products(data_path: Path) -> tuple[list[dict[str, Any]], bytes, str]:
    """Read and validate authoritative products.json without modifying it.

    Returns (products, raw_bytes, sha256_hex). Product counts are always derived
    dynamically from len(products).
    """
    if not data_path.is_file():
        raise SchemaError(f"缺少权威产品数据：{data_path}")

    try:
        raw_bytes = data_path.read_bytes()
        products = json.loads(raw_bytes.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SchemaError(f"权威数据读取或解析失败：{exc}") from exc

    if not isinstance(products, list):
        raise SchemaError("数据顶层结构异常：应为数组")
    if not products:
        raise SchemaError("数据为空：至少应包含 1 条产品")

    seen_ids: set[str] = set()
    for index, row in enumerate(products):
        if not isinstance(row, dict):
            raise SchemaError(f"第 {index + 1} 条产品记录不是对象")

        for key in REQUIRED_PRODUCT_KEYS:
            val = row.get(key)
            if not isinstance(val, str) or not val.strip():
                raise SchemaError(f"第 {index + 1} 条产品缺少有效字段：{key}")

        pid = row["id"]
        if "/" in pid or "\\" in pid or ".." in pid:
            raise SchemaError(f"产品 id 含非法路径字符：{pid}")
        if pid in seen_ids:
            raise SchemaError(f"数据存在重复 id：{pid}")
        seen_ids.add(pid)

        if row["board"] not in VALID_BOARDS:
            raise SchemaError(f"产品 {pid} 含未知 board：{row['board']}")

        for subkey in ("legacy", "v5", "buy", "listing"):
            if subkey in row and row[subkey] is not None and not isinstance(row[subkey], dict):
                raise SchemaError(f"产品 {pid} 字段 {subkey} 必须为对象")

        # The independent v32 listing namespace is a sibling of legacy/v5
        # (AD-63 section 1).  When present it must stay structurally consistent
        # with the offline policy layer; the four purchase gates are required
        # and every gate must be closed for an admitted record.
        listing = row.get("listing")
        if listing is not None:
            tier = listing.get("tier")
            if tier != LISTING_TIER_PURCHASE_VERIFIED:
                raise SchemaError(
                    f"产品 {pid} listing.tier 不被支持：{tier!r}"
                )
            anchor = listing.get("result_anchor")
            if not isinstance(anchor, dict) or anchor.get("status") not in (
                "pending",
                "not_retrievable",
            ):
                raise SchemaError(
                    f"产品 {pid} listing.result_anchor.status 仅允许 pending/not_retrievable"
                )
            gates = listing.get("purchase_gates")
            if not isinstance(gates, dict):
                raise SchemaError(f"产品 {pid} 缺少 listing.purchase_gates 四门结构")
            for gate_name in ("g1", "g2", "g3", "g4"):
                gate = gates.get(gate_name)
                if not isinstance(gate, dict) or gate.get("closed") is not True:
                    raise SchemaError(
                        f"产品 {pid} 购买链门 {gate_name} 未闭合，L1 记录不得收录"
                    )
            if listing.get("auto_promoted_to_qualified") is not False:
                raise SchemaError(
                    f"产品 {pid} listing.auto_promoted_to_qualified 必须为 false"
                )
            if row.get("board") != "daily":
                raise SchemaError(
                    f"产品 {pid} L1 listing 记录只允许日常个护板块（board=daily）"
                )

    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
    return products, raw_bytes, sha256_hex
