#!/usr/bin/env python3
"""静态站全链路一致性、轻量化索引、详情页分层与反黑话合规校验。"""

from __future__ import annotations

import ast
import hashlib
import html
import json
import re
import sys
from pathlib import Path

from guide_builder.formulation import (
    FormulationError,
    build_formulation_index,
    load_formulation_bundle,
)
from guide_builder.schema import SchemaError, load_config, load_products
from guide_builder.viewmodel import (
    FORBIDDEN_PUBLIC_TERMS,
    SCENES,
    build_catalog_item,
    extract_buy_channels,
    find_forbidden_terms,
)

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "products.json"
JSONL_PATH = ROOT / "data" / "products.jsonl"
CONFIG_PATH = ROOT / "src" / "config.json"
WEB_DIR = ROOT / "src" / "web"
FORMULATION_DIR = ROOT / "data" / "formulation"
DIST = ROOT / "dist"

REQUIRED_WEB_ASSETS = (
    "app.js",
    "compare.js",
    "components.css",
    "filters.js",
    "render.js",
    "state.js",
    "style.css",
    "tokens.css",
    "url_sync.js",
)

SAMPLE_IDS = (
    "sr-revox-line",
    "ba-laneige-wbcl",
    "ss-simpcare-lbd",
    "br-eucerin-urea",
    "tp-colgate-proargin",
    "cr-skii-skinpower",
    "cr-winona",
    "cr-loreal-revitalift",
    "br-kefumei-dev",
)


def strip_tags(value: str) -> str:
    value = re.sub(r"<script.*?</script>", "", value, flags=re.S)
    value = re.sub(r"<[^>]+>", " ", value)
    return html.unescape(re.sub(r"\s+", " ", value)).strip()


def validate_jsonl(products: list[dict], problems: list[tuple]) -> bool:
    if not JSONL_PATH.exists():
        print("jsonl present: no（可选生成副本不存在；需要时运行 python3 src/pipeline/export_products_jsonl.py）")
        return True

    rows = []
    parse_errors = []
    try:
        lines = JSONL_PATH.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        problems.append(("data", "jsonl_read", str(exc)))
        print("jsonl consistent: no（读取失败）")
        return False

    for line_number, line in enumerate(lines, 1):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            parse_errors.append((line_number, str(exc)))
            rows.append(None)

    if parse_errors:
        problems.append(("data", "jsonl_parse_errors", len(parse_errors)))
    if len(rows) != len(products):
        problems.append(("data", "jsonl_count", len(rows)))
    else:
        mismatches = [
            index + 1
            for index, (expected, actual) in enumerate(zip(products, rows))
            if actual != expected
        ]
        if mismatches:
            problems.append(("data", "jsonl_mismatch_rows", len(mismatches)))

    jsonl_ids = [row.get("id") for row in rows if isinstance(row, dict)]
    duplicate_count = len(jsonl_ids) - len(set(jsonl_ids))
    if len(jsonl_ids) != len(rows) or duplicate_count:
        problems.append(
            ("data", "jsonl_ids", {"rows": len(rows), "ids": len(jsonl_ids), "duplicates": duplicate_count})
        )

    ok = not any(problem[1].startswith("jsonl") for problem in problems)
    print(f"jsonl consistent: {'yes' if ok else 'no'} rows={len(rows)} parse_errors={len(parse_errors)}")
    return ok


def check_no_root_absolute_links(raw_html: str, label: str, problems: list[tuple]) -> None:
    if re.search(r'(?:href|src)\s*=\s*["\']/(?!/)', raw_html):
        problems.append((label, "root_absolute_path", "found leading / href or src"))


def load_deploy_forbidden_terms(script_path: Path) -> tuple[str, ...] | None:
    """Safely parse FORBIDDEN_PUBLIC_TERMS from deploy/validate-local-repo.py without executing it."""
    try:
        tree = ast.parse(script_path.read_text(encoding="utf-8"), filename=str(script_path))
    except (OSError, UnicodeDecodeError, SyntaxError):
        return None
    for node in tree.body:
        target_names: list[str] = []
        value_node = None
        if isinstance(node, ast.Assign):
            target_names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            value_node = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target_names = [node.target.id]
            value_node = node.value
        if "FORBIDDEN_PUBLIC_TERMS" in target_names and value_node is not None:
            try:
                val = ast.literal_eval(value_node)
            except (ValueError, SyntaxError):
                return None
            if isinstance(val, (tuple, list, set, frozenset)) and all(isinstance(x, str) for x in val):
                return tuple(val)
            return None
    return None


def main() -> int:
    problems: list[tuple] = []

    if (ROOT / "src" / "site").exists():
        problems.append(("layout", "forbidden_src_site", "src/site must not exist"))

    try:
        config = load_config(CONFIG_PATH)
    except SchemaError as exc:
        print(f"verify result: FAIL config_error={exc}")
        return 1

    if config.get("repoName") != "care-evidence" or config.get("basePath") != "/care-evidence/":
        problems.append(("config", "repo_or_base_path", (config.get("repoName"), config.get("basePath"))))

    try:
        products, source_bytes, source_sha = load_products(DATA_PATH)
    except SchemaError as exc:
        print(f"verify result: FAIL data_error={exc}")
        return 1

    by_id = {row["id"]: row for row in products}
    expected_ids = set(by_id)
    daily_count = sum(1 for r in products if r["board"] == "daily")
    rx_count = sum(1 for r in products if r["board"] == "rx")

    # v32 two-tier admission: every L1 listing record must carry the closed
    # four-gate listing namespace and the mandated non-recommendation copy.
    listing_records = [r for r in products if isinstance(r.get("listing"), dict)]
    for rec in listing_records:
        listing = rec["listing"]
        if listing.get("tier") != "purchase_verified_pending_results":
            problems.append(("v32_listing", "tier_mismatch", rec["id"]))
        gates = listing.get("purchase_gates") or {}
        for gate_name in ("g1", "g2", "g3", "g4"):
            gate = gates.get(gate_name) or {}
            if gate.get("closed") is not True:
                problems.append(("v32_listing", f"gate_not_closed:{gate_name}", rec["id"]))
        anchor = listing.get("result_anchor") or {}
        if anchor.get("status") not in ("pending", "not_retrievable"):
            problems.append(("v32_listing", "anchor_status_invalid", rec["id"]))
        if listing.get("auto_promoted_to_qualified") is not False:
            problems.append(("v32_listing", "auto_promote_flag", rec["id"]))
        if "不作为推荐" not in str(listing.get("public_notice") or ""):
            problems.append(("v32_listing", "missing_non_recommendation_notice", rec["id"]))
        if rec["board"] != "daily":
            problems.append(("v32_listing", "l1_not_on_daily_board", rec["id"]))
    print(f"v32 listing records: {len(listing_records)}")

    # 1. Verify dist/index.html & dist/about/index.html
    index_path = DIST / "index.html"
    about_path = DIST / "about" / "index.html"
    if not index_path.is_file() or index_path.stat().st_size == 0:
        problems.append(("index", "missing", str(index_path)))
    else:
        index_raw = index_path.read_text(encoding="utf-8")
        check_no_root_absolute_links(index_raw, "index", problems)
        for token in (
            'href="assets/style.css"',
            'type="module" src="assets/app.js"',
            'id="compare-root"',
            'href="about/index.html"',
            config["siteName"],
            config["siteTagline"],
            config["footerNote"],
            config["purchaseLabel"],
            "可靠度三档怎么看",
            "下单前核对三件事",
            "不做跨品类总分排行",
            "不替代医生诊断",
        ):
            if token not in index_raw:
                problems.append(("index", "missing_token", token))
        if FORMULATION_DIR.is_dir() and 'href="formulation/index.html"' not in index_raw:
            problems.append(("index", "missing_formulation_link", "formulation/index.html"))
        if "日常流" in index_raw:
            problems.append(("index", "stale_copy", "日常流"))

    if not about_path.is_file() or about_path.stat().st_size == 0:
        problems.append(("about", "missing", str(about_path)))
    else:
        about_raw = about_path.read_text(encoding="utf-8")
        check_no_root_absolute_links(about_raw, "about", problems)
        for token in (
            'href="../assets/style.css"',
            'href="../index.html"',
            "一、可靠度三档是怎么分的",
            "二、购买渠道与下单前核对三要素",
            "三、为什么把「治疗／创面」单独隔离",
            "四、内容与合规边界",
            "请遵医嘱或按说明书使用",
            config["purchaseLabel"],
        ):
            if token not in about_raw:
                problems.append(("about", "missing_token", token))
        if FORMULATION_DIR.is_dir() and 'href="../formulation/index.html"' not in about_raw:
            problems.append(("about", "missing_formulation_link", "../formulation/index.html"))

    # 2. Verify dist/assets match src/web and include all required ES/CSS modules
    expected_assets = sorted(p for p in WEB_DIR.iterdir() if p.is_file() and p.suffix in {".js", ".css"}) if WEB_DIR.is_dir() else []
    dist_assets_dir = DIST / "assets"
    if not expected_assets:
        problems.append(("assets", "empty_src_web", str(WEB_DIR)))
    else:
        present_names = {p.name for p in expected_assets}
        for req_name in REQUIRED_WEB_ASSETS:
            if req_name not in present_names:
                problems.append(("assets", "missing_required_module", req_name))
        for src_asset in expected_assets:
            dst_asset = dist_assets_dir / src_asset.name
            if not dst_asset.is_file() or dst_asset.read_bytes() != src_asset.read_bytes():
                problems.append(("assets", "asset_mismatch", src_asset.name))

        asset_copy_checks = {
            "filters.js": ("有参考渠道且证据扎实优先",),
            "render.js": ("常见日常场景", "治疗／创面专区", "请遵医嘱或按说明书使用"),
            "compare.js": ("只能对比同一品类的商品", "不做优劣排名"),
        }
        for fname, tokens in asset_copy_checks.items():
            fpath = dist_assets_dir / fname
            if fpath.is_file():
                ftext = fpath.read_text(encoding="utf-8")
                for token in tokens:
                    if token not in ftext:
                        problems.append(("assets_copy", fname, token))
                if fname == "filters.js" and "可买且证据扎实" in ftext:
                    problems.append(("assets_copy", fname, "stale_live_stock_claim"))

        # v32 hygiene: frontend identifiers must never contain forbidden
        # internal substrings (including negated forms and the dle- prefix).
        render_js = (dist_assets_dir / "render.js").read_text(encoding="utf-8") if (dist_assets_dir / "render.js").is_file() else ""
        for token in ("badge-listing-tier", "listing_pending", "listing-tier"):
            if token not in render_js + (
                (dist_assets_dir / "state.js").read_text(encoding="utf-8")
                if (dist_assets_dir / "state.js").is_file()
                else ""
            ):
                problems.append(("assets_copy", "v32_listing_tier_wiring_missing", token))
        for asset_path in sorted(dist_assets_dir.glob("*.js")) + sorted(dist_assets_dir.glob("*.css")):
            asset_text = asset_path.read_text(encoding="utf-8").lower()
            for banned in ("dle-", "compare_price", "haina", "dead-link"):
                if banned in asset_text:
                    problems.append(("assets_copy", f"forbidden_identifier:{asset_path.name}", banned))
        # L1 records must stay out of the comparison drawer (AD-63 9-7),
        # including via crafted ?compare= deep links: the URL-driven catalog
        # validator and every other compare entry path must filter listingTier.
        compare_js = (dist_assets_dir / "compare.js").read_text(encoding="utf-8") if (dist_assets_dir / "compare.js").is_file() else ""
        state_js = (dist_assets_dir / "state.js").read_text(encoding="utf-8") if (dist_assets_dir / "state.js").is_file() else ""
        if "listing-excluded" not in compare_js or "listingTier" not in state_js:
            problems.append(("assets_copy", "v32_l1_compare_guard_missing", "listing-excluded"))
        validate_fn = state_js.split("export function validateCompareAgainstCatalog", 1)
        if len(validate_fn) < 2 or "listingTier" not in validate_fn[1].split("export function", 1)[0]:
            problems.append(("assets_copy", "v32_l1_compare_url_guard_missing", "validateCompareAgainstCatalog:listingTier"))
        replace_fn = state_js.split("export function replaceCompareWithItem", 1)
        if len(replace_fn) < 2 or "listingTier" not in replace_fn[1].split("export function", 1)[0]:
            problems.append(("assets_copy", "v32_l1_compare_replace_guard_missing", "replaceCompareWithItem:listingTier"))

    # 3. Verify dist/data/products.json identical to authoritative source
    dist_data_path = DIST / "data" / "products.json"
    dist_data_matches = dist_data_path.is_file() and dist_data_path.read_bytes() == source_bytes
    print("dist data identical to authoritative:", bool(dist_data_matches))
    if not dist_data_matches:
        problems.append(("dist", "data_products_mismatch", str(dist_data_path)))

    # 4. Verify dist/data/catalog-index.json & compression >= 55%
    catalog_path = DIST / "data" / "catalog-index.json"
    catalog_bytes = b""
    catalog_sha = ""
    compression_pct = 0.0
    if not catalog_path.is_file():
        problems.append(("catalog", "missing", str(catalog_path)))
    else:
        catalog_bytes = catalog_path.read_bytes()
        catalog_sha = hashlib.sha256(catalog_bytes).hexdigest()
        compression_pct = round((1.0 - len(catalog_bytes) / len(source_bytes)) * 100, 2)
        print(
            f"catalog-index bytes={len(catalog_bytes)} source_bytes={len(source_bytes)} "
            f"compression={compression_pct:.2f}%"
        )
        if compression_pct < 55.0:
            problems.append(("catalog", "compression_below_55", compression_pct))

        try:
            catalog = json.loads(catalog_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            problems.append(("catalog", "invalid_json", str(exc)))
            catalog = None

        if isinstance(catalog, dict):
            counts = catalog.get("counts") or {}
            if counts.get("total") != len(products) or counts.get("daily") != daily_count or counts.get("rx") != rx_count:
                problems.append(("catalog", "counts_mismatch", counts))

            expected_luxury_count = sum(
                1 for r in products if r["board"] == "daily" and r["band"] == "b1000"
            )
            facets = catalog.get("facets") or {}
            scene_facets = facets.get("scenes")
            expected_scene_ids = [sc["id"] for sc in SCENES]
            if not isinstance(scene_facets, list):
                problems.append(("catalog", "scenes_not_list", type(scene_facets).__name__))
            else:
                actual_scene_ids = [sc.get("id") for sc in scene_facets if isinstance(sc, dict)]
                if actual_scene_ids != expected_scene_ids:
                    problems.append(("catalog", "scenes_order_mismatch", actual_scene_ids))
                if not actual_scene_ids or actual_scene_ids[-1] != "luxury-select":
                    problems.append(("catalog", "luxury_select_not_last_scene", actual_scene_ids))
                luxury_facet = next(
                    (sc for sc in scene_facets if isinstance(sc, dict) and sc.get("id") == "luxury-select"),
                    None,
                )
                if not luxury_facet or luxury_facet.get("label") != "高端／专柜精选":
                    problems.append(("catalog", "luxury_select_meta_mismatch", luxury_facet))
                elif luxury_facet.get("count") != expected_luxury_count:
                    problems.append(
                        (
                            "catalog",
                            "luxury_select_count_mismatch",
                            (luxury_facet.get("count"), expected_luxury_count),
                        )
                    )

            cat_items = catalog.get("items")
            if not isinstance(cat_items, list) or len(cat_items) != len(products):
                problems.append(("catalog", "items_length", len(cat_items) if isinstance(cat_items, list) else type(cat_items).__name__))
            else:
                seen_cat_ids = set()
                scene_actual_counts: dict[str, int] = {sid: 0 for sid in expected_scene_ids}
                for item in cat_items:
                    pid = item.get("id") if isinstance(item, dict) else None
                    if pid not in by_id or pid in seen_cat_ids:
                        problems.append(("catalog", "invalid_or_duplicate_item_id", pid))
                        continue
                    seen_cat_ids.add(pid)
                    expected_item = build_catalog_item(by_id[pid])
                    if item != expected_item:
                        problems.append(("catalog", "item_viewmodel_mismatch", pid))
                    item_scenes = item.get("scenes") or []
                    if item.get("board") == "rx" and item_scenes:
                        problems.append(("catalog", "rx_has_daily_scenes", pid))
                    is_luxury = item.get("board") == "daily" and item.get("band") == "b1000"
                    has_luxury_scene = "luxury-select" in item_scenes
                    if is_luxury != has_luxury_scene:
                        problems.append(
                            (
                                "catalog",
                                "luxury_select_membership_mismatch",
                                (pid, is_luxury, has_luxury_scene),
                            )
                        )
                    for sid in item_scenes:
                        scene_actual_counts[sid] = scene_actual_counts.get(sid, 0) + 1
                    if pid == "cr-skii-skinpower" and "美白" in json.dumps(item, ensure_ascii=False):
                        problems.append(("compliance", "skii_whitening_claim_in_index", pid))
                    if item.get("practicalBadge", "").startswith("对照·"):
                        problems.append(("catalog", "stale_practical_badge_prefix", pid))

                if isinstance(scene_facets, list):
                    for sc in scene_facets:
                        if isinstance(sc, dict) and sc.get("count") != scene_actual_counts.get(sc.get("id"), 0):
                            problems.append(
                                (
                                    "catalog",
                                    "scene_facet_count_mismatch",
                                    (sc.get("id"), sc.get("count"), scene_actual_counts.get(sc.get("id"), 0)),
                                )
                            )

                # v32 two-tier admission: catalog tier fields and dynamic
                # listing counts must match the authoritative records.
                expected_l1 = sum(1 for r in products if isinstance(r.get("listing"), dict))
                actual_l1 = sum(1 for item in cat_items if isinstance(item, dict) and item.get("listingTier") == "listing_pending")
                if actual_l1 != expected_l1:
                    problems.append(("v32_listing", "catalog_l1_count_mismatch", (actual_l1, expected_l1)))
                if counts.get("listingPending") != expected_l1:
                    problems.append(("v32_listing", "listing_pending_count_mismatch", counts.get("listingPending")))
                l1_tier_facets = (facets.get("listingTiers") or [])
                if not l1_tier_facets or l1_tier_facets[0].get("count") != expected_l1:
                    problems.append(("v32_listing", "listing_tier_facet_mismatch", l1_tier_facets))
                l1_items = [item for item in cat_items if isinstance(item, dict) and item.get("listingTier")]
                if any(item.get("tierRank") != 1 for item in l1_items):
                    problems.append(("v32_listing", "l1_tier_rank_mismatch", [item.get("id") for item in l1_items]))
                if any(
                    item.get("listingBadgeText") != "购买链已验·结果待补"
                    or item.get("listingBadgeSubtext") != "不作为功效推荐"
                    for item in l1_items
                ):
                    problems.append(("v32_listing", "l1_badge_copy_mismatch", [item.get("id") for item in l1_items]))
                # The regulator endpoint label must stay fail-closed to sunscreen.
                for item in cat_items:
                    if isinstance(item, dict) and item.get("regulatorAnchorLabel") and item.get("cat") != "sunscreen":
                        problems.append(("v32_listing", "regulator_label_outside_sunscreen", item.get("id")))

    # 4b. Verify the additive formulation page and derived index
    formulation_index = None
    formulation_bundle = None
    formulation_failed = False
    formulation_json_bytes = b""
    formulation_json_sha = ""
    try:
        formulation_bundle = load_formulation_bundle(FORMULATION_DIR)
        if formulation_bundle is not None:
            formulation_index = build_formulation_index(products, formulation_bundle)
    except FormulationError as exc:
        formulation_failed = True
        problems.append(("formulation", "derive_error", str(exc)))

    formulation_page = DIST / "formulation" / "index.html"
    formulation_json_path = DIST / "data" / "formulation-index.json"
    if not formulation_failed and formulation_index is None:
        if formulation_page.exists() or formulation_json_path.exists():
            problems.append(("formulation", "unexpected_outputs", "没有配方数据层但存在配方产物"))
        print("formulation page: skipped（没有 data/formulation）")
    elif formulation_index is not None:
        if not formulation_json_path.is_file():
            problems.append(("formulation", "index_missing", str(formulation_json_path)))
        else:
            try:
                formulation_json_bytes = formulation_json_path.read_bytes()
                formulation_json_sha = hashlib.sha256(formulation_json_bytes).hexdigest()
                written_index = json.loads(formulation_json_bytes.decode("utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                problems.append(("formulation", "index_unreadable", str(exc)))
            else:
                if written_index != formulation_index:
                    problems.append(("formulation", "index_mismatch", "派生索引与数据层不一致"))

        if not formulation_page.is_file() or formulation_page.stat().st_size == 0:
            problems.append(("formulation", "page_missing", str(formulation_page)))
        else:
            formulation_raw = formulation_page.read_text(encoding="utf-8")
            check_no_root_absolute_links(formulation_raw, "formulation", problems)
            for token in (
                'href="../assets/style.css"',
                'href="../index.html"',
                'href="../about/index.html"',
                "配方与多标准评价",
                "六个相互独立的标准",
                "不是单一总分",
                "未知",
                "冲突",
                formulation_index["schemaVersion"],
                formulation_index["rubricVersion"],
            ):
                if token not in formulation_raw:
                    problems.append(("formulation", "missing_token", token))
            for evidence_type in formulation_index["evidenceTypes"]:
                if evidence_type["label"] not in formulation_raw:
                    problems.append(("formulation", "missing_evidence_legend", evidence_type["id"]))
            if any(not dim["evidenceTypes"] for obj in formulation_index["objects"] for dim in obj["dimensions"]):
                if "无适用证据" not in formulation_raw:
                    problems.append(("formulation", "missing_empty_evidence_label", "无适用证据"))
            uncertainty_labels = {
                dim["uncertaintyLabel"]
                for obj in formulation_index["objects"]
                for dim in obj["dimensions"]
            }
            for label in uncertainty_labels:
                if f"不确定性：{label}" not in formulation_raw:
                    problems.append(("formulation", "missing_uncertainty_label", label))
            if "knowledge_status" in formulation_raw.lower():
                problems.append(("formulation", "record_status_present", "knowledge_status"))
            for obj in formulation_index["objects"]:
                expected_link = '<a href="../p/{}/index.html">'.format(obj["productId"])
                if expected_link not in formulation_raw:
                    problems.append(("formulation", "missing_object_link", obj["productId"]))
                formula = formulation_bundle["formula_by_product"].get(obj["productId"])
                evaluation = (
                    formulation_bundle["evaluation_by_formula"].get(formula["id"])
                    if formula is not None
                    else None
                )
                provenance_types = ((evaluation or {}).get("provenance") or {}).get("evidence_types") or []
                if "direct_product" not in provenance_types:
                    for dim in obj["dimensions"]:
                        if "direct_product" in dim["evidenceTypes"]:
                            problems.append(("formulation", "direct_product_overclaim", obj["productId"]))
                            break
        print(
            "formulation index consistent: "
            f"objects={len(formulation_index['objects'])} "
            f"sha256={formulation_json_sha[:12]} bytes={len(formulation_json_bytes)}"
        )

    # 5. Verify dist/data/meta.json
    meta_path = DIST / "data" / "meta.json"
    meta_ok = False
    if meta_path.is_file():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta_ok = (
                meta.get("siteName") == config["siteName"]
                and meta.get("count") == len(products)
                and meta.get("dailyCount") == daily_count
                and meta.get("rxCount") == rx_count
                and meta.get("productsSha256") == source_sha
                and meta.get("productsBytes") == len(source_bytes)
                and meta.get("catalogIndexSha256") == catalog_sha
                and meta.get("catalogIndexBytes") == len(catalog_bytes)
                and meta.get("generatedBy") == "src/build.py"
            )
            if formulation_index is not None:
                meta_ok = meta_ok and (
                    meta.get("formulationSchemaVersion") == formulation_index["schemaVersion"]
                    and meta.get("formulationRubricVersion") == formulation_index["rubricVersion"]
                    and meta.get("formulationBatchId") == formulation_index["batch"]["id"]
                    and meta.get("formulationMemberCount") == formulation_index["counts"]["batchMembers"]
                    and meta.get("formulationIndexSha256") == formulation_json_sha
                    and meta.get("formulationIndexBytes") == len(formulation_json_bytes)
                )
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            meta_ok = False
    print("dist meta consistent:", meta_ok)
    if not meta_ok:
        problems.append(("dist", "meta_mismatch", str(meta_path)))

    # 6. Verify all detail pages count, structure, links, and rx alerts
    detail_root = DIST / "p"
    detail_paths = sorted(detail_root.glob("*/index.html")) if detail_root.is_dir() else []
    detail_ids = {path.parent.name for path in detail_paths}
    missing = sorted(expected_ids - detail_ids)
    extra = sorted(detail_ids - expected_ids)
    print("pages missing:", len(missing))
    print("pages extra:", len(extra))
    print("total products:", len(products))

    for pid in expected_ids & detail_ids:
        rec = by_id[pid]
        raw = (detail_root / pid / "index.html").read_text(encoding="utf-8")
        check_no_root_absolute_links(raw, f"detail:{pid}", problems)
        if (
            'href="../../assets/style.css"' not in raw
            or 'href="../../about/index.html"' not in raw
            or '../../assets/url_sync.js' not in raw
        ):
            problems.append((pid, "detail_relative_paths", pid))

        decision_pos = raw.find('class="decision-zone"')
        evidence_pos = raw.find('<details class="evidence-details">')
        if decision_pos == -1 or evidence_pos == -1 or decision_pos >= evidence_pos:
            problems.append((pid, "detail_two_tier_order", (decision_pos, evidence_pos)))

        if rec["board"] == "rx":
            if 'class="rx-alert"' not in raw[:evidence_pos] or "请遵医嘱" not in raw[:evidence_pos]:
                problems.append((pid, "rx_missing_top_alert", pid))

        # v32: L1 detail pages must carry the independent badge/notice, and
        # qualified pages must never show one.
        if isinstance(rec.get("listing"), dict):
            for token in (
                "badge-listing-tier",
                "购买链已验·结果待补",
                "不作为功效推荐",
                "购买链已核验，功效证据待补，不作为推荐",
                "listing-notice",
            ):
                if token not in raw:
                    problems.append((pid, "v32_l1_detail_missing_token", token))
        else:
            if "badge-listing-tier" in raw or "listing-notice" in raw:
                problems.append((pid, "v32_l1_marker_on_qualified_page", pid))
        if rec.get("cat") != "sunscreen" and "regulator-note" in raw:
            problems.append((pid, "v32_regulator_label_outside_sunscreen", pid))

        unescaped_raw = html.unescape(raw)
        for ch in extract_buy_channels(rec):
            if ch["href"] not in unescaped_raw:
                problems.append((pid, "missing_buy_href", ch["href"]))

        if pid == "cr-skii-skinpower" and "美白" in raw:
            problems.append((pid, "compliance_whitening_claim", pid))
        if pid == "cr-loreal-revitalift" and "1号会员店（会员门槛）" not in raw:
            problems.append((pid, "compliance_member_gate_missing", pid))
        if pid == "cr-winona" and "非全国稳定现货" not in raw:
            problems.append((pid, "compliance_regional_caveat_missing", pid))
        if pid == "cr-curel" and "而非品牌自有旗舰" not in raw:
            problems.append((pid, "compliance_channel_class_missing", pid))

        for token in (
            "下单前核对三要素：",
            "主要评估指标与测法",
            "依据说明",
            f"去哪里买（{config['purchaseLabel']}）",
        ):
            if token not in raw:
                problems.append((pid, "detail_copy_missing", token))
        for stale in (
            "<dt>主终点与测法</dt>",
            "<dt>判定注释</dt>",
            f"参考购买渠道（{config['purchaseLabel']}）",
            "研究证据强度 E=",
        ):
            if stale in raw:
                problems.append((pid, "detail_stale_copy", stale))

    for pid in SAMPLE_IDS:
        if pid not in by_id:
            problems.append((pid, "missing_sample_product", pid))
            continue
        page_path = detail_root / pid / "index.html"
        if not page_path.is_file():
            problems.append((pid, "missing_sample_page", str(page_path)))
            continue
        text = strip_tags(page_path.read_text(encoding="utf-8"))
        if by_id[pid]["product"] not in text:
            problems.append((pid, "sample_product_title", pid))
        pid_problems = [p for p in problems if p[0] == pid]
        print(pid, "ok" if not pid_problems else pid_problems)

    # 7. Scan ALL user-visible dist/ files (excluding authoritative dist/data/products.json)
    if not FORBIDDEN_PUBLIC_TERMS:
        problems.append(("compliance", "empty_forbidden_terms", "FORBIDDEN_PUBLIC_TERMS must not be empty"))

    validate_repo_path = ROOT / "deploy" / "validate-local-repo.py"
    if validate_repo_path.is_file():
        deploy_terms = load_deploy_forbidden_terms(validate_repo_path)
        if deploy_terms is None:
            problems.append(("compliance", "deploy_forbidden_terms_unparseable", str(validate_repo_path)))
        else:
            expected_terms = set(FORBIDDEN_PUBLIC_TERMS)
            actual_terms = set(deploy_terms)
            if actual_terms != expected_terms:
                problems.append((
                    "compliance",
                    "forbidden_terms_drift",
                    {
                        "missing_in_deploy": sorted(expected_terms - actual_terms),
                        "extra_in_deploy": sorted(actual_terms - expected_terms),
                    },
                ))
            else:
                print(f"deploy forbidden terms synced: yes terms={len(expected_terms)}")

    forbidden_hits: list[tuple[str, list[str]]] = []
    for path in sorted(DIST.rglob("*")):
        if not path.is_file():
            continue
        rel_path = path.relative_to(DIST).as_posix()
        if rel_path == "data/products.json":
            continue
        content = path.read_text(encoding="utf-8", errors="replace")
        found = find_forbidden_terms(content)
        if found:
            forbidden_hits.append((rel_path, found))
            problems.append(("forbidden_public_term", rel_path, found))
    print("user-visible dist forbidden hits:", len(forbidden_hits))

    validate_jsonl(products, problems)

    if problems or missing or extra:
        print(
            "verify result: FAIL "
            f"problems={len(problems)} missing={len(missing)} extra={len(extra)} "
            f"products={len(products)} index={1 if index_path.is_file() else 0}"
        )
        for p in problems[:20]:
            print("  problem:", p)
        return 1

    print(
        f"verify result: PASS products={len(products)} detail_pages={len(detail_paths)} "
        f"index=1 about=1 compression={compression_pct:.2f}% forbidden_hits=0"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
