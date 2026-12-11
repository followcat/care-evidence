#!/usr/bin/env python3
"""零依赖静态站构建入口：编排 schema -> viewmodel -> templates -> dist。

用法：
  python3 src/build.py    # 读取 data/products.json 生成根 dist/
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

from guide_builder.formulation import (
    FormulationError,
    build_formulation_index,
    load_formulation_bundle,
    render_formulation_html,
)
from guide_builder.schema import SchemaError, load_config, load_products
from guide_builder.templates import (
    render_about_html,
    render_detail_html,
    render_index_html,
)
from guide_builder.viewmodel import build_catalog_index, build_detail_viewmodel

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "products.json"
FORMULATION = ROOT / "data" / "formulation"
DIST = ROOT / "dist"
SRC = ROOT / "src"
WEB = SRC / "web"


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


def copy_web_assets(web_dir: Path, assets_dir: Path) -> list[str]:
    """Copy static JS/CSS frontend assets from src/web into dist/assets."""
    copied: list[str] = []
    if not web_dir.is_dir():
        raise SystemExit(f"缺少前端目录：{web_dir}")
    for path in sorted(web_dir.iterdir()):
        if path.is_file() and path.suffix in {".js", ".css"}:
            shutil.copyfile(path, assets_dir / path.name)
            copied.append(path.name)
    missing_assets = [name for name in REQUIRED_WEB_ASSETS if name not in copied]
    if missing_assets:
        raise SystemExit(f"src/web 缺少前端模块资源：{', '.join(missing_assets)}")
    return copied


def inject_formulation_link(html_text: str, needle: str, href: str) -> str:
    """Add the additive formulation nav link without touching the frozen template module."""
    if needle not in html_text:
        raise FormulationError(f"页面缺少配方页导航锚点：{needle}")
    link = f'<a class="nav-link" href="{href}">配方与多标准评价</a>'
    return html_text.replace(needle, needle + "\n      " + link, 1)


def main() -> int:
    try:
        config = load_config(SRC / "config.json")
        products, data_bytes, data_sha256 = load_products(DATA)
        formulation_bundle = load_formulation_bundle(FORMULATION)
        formulation_index = (
            build_formulation_index(products, formulation_bundle)
            if formulation_bundle is not None
            else None
        )
    except (SchemaError, FormulationError) as exc:
        print(f"构建失败：{exc}", file=sys.stderr)
        return 1

    catalog_index = build_catalog_index(products)
    catalog_bytes = json.dumps(
        catalog_index, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    catalog_sha256 = hashlib.sha256(catalog_bytes).hexdigest()

    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets").mkdir(parents=True)
    (DIST / "data").mkdir(parents=True)
    (DIST / "about").mkdir(parents=True)

    formulation_bytes = b""
    formulation_sha256 = ""
    if formulation_index is not None:
        (DIST / "formulation").mkdir(parents=True)
        formulation_bytes = json.dumps(
            formulation_index, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8")
        formulation_sha256 = hashlib.sha256(formulation_bytes).hexdigest()
        (DIST / "data" / "formulation-index.json").write_bytes(formulation_bytes)

    # Keep authoritative data copy for external consistency verification.
    shutil.copyfile(DATA, DIST / "data" / "products.json")
    (DIST / "data" / "catalog-index.json").write_bytes(catalog_bytes)

    compression_pct = round((1.0 - len(catalog_bytes) / len(data_bytes)) * 100, 2)
    meta = {
        "siteName": config["siteName"],
        "count": len(products),
        "dailyCount": catalog_index["counts"]["daily"],
        "rxCount": catalog_index["counts"]["rx"],
        "productsSha256": data_sha256,
        "productsBytes": len(data_bytes),
        "catalogIndexSha256": catalog_sha256,
        "catalogIndexBytes": len(catalog_bytes),
        "catalogCompressionPct": compression_pct,
        "generatedBy": "src/build.py",
    }
    if formulation_index is not None:
        meta["formulationSchemaVersion"] = formulation_index["schemaVersion"]
        meta["formulationRubricVersion"] = formulation_index["rubricVersion"]
        meta["formulationBatchId"] = formulation_index["batch"]["id"]
        meta["formulationMemberCount"] = formulation_index["counts"]["batchMembers"]
        meta["formulationIndexSha256"] = formulation_sha256
        meta["formulationIndexBytes"] = len(formulation_bytes)
    (DIST / "data" / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    copy_web_assets(WEB, DIST / "assets")

    (DIST / "index.html").write_text(
        render_index_html(catalog_index, config), encoding="utf-8"
    )
    (DIST / "about" / "index.html").write_text(
        render_about_html(catalog_index, config),
        encoding="utf-8",
    )
    if formulation_index is not None:
        index_html = (DIST / "index.html").read_text(encoding="utf-8")
        about_html = (DIST / "about" / "index.html").read_text(encoding="utf-8")
        try:
            index_html = inject_formulation_link(
                index_html,
                '<a class="nav-link" href="about/index.html">方法与核对说明</a>',
                "formulation/index.html",
            )
            about_html = inject_formulation_link(
                about_html,
                '<a class="nav-link" href="../index.html">返回日常选购</a>',
                "../formulation/index.html",
            )
        except FormulationError as exc:
            print(f"构建失败：{exc}", file=sys.stderr)
            return 1
        (DIST / "index.html").write_text(index_html, encoding="utf-8")
        (DIST / "about" / "index.html").write_text(about_html, encoding="utf-8")
        (DIST / "formulation" / "index.html").write_text(
            render_formulation_html(formulation_index, config),
            encoding="utf-8",
        )

    for rec in products:
        vm = build_detail_viewmodel(rec)
        out = DIST / "p" / str(rec["id"]) / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_detail_html(vm, config), encoding="utf-8")

    formulation_text = ""
    if formulation_index is not None:
        formulation_text = (
            f"；配方页 {formulation_index['counts']['batchMembers']} 个对象"
            f"（未知对象 {formulation_index['counts']['unknownObjects']}，"
            f"冲突对象 {formulation_index['counts']['conflictedObjects']}）"
        )
    print(
        f"已生成 {DIST}：{len(products)} 个条目页 + 首页 + 说明页{formulation_text}；"
        f"轻量索引 {len(catalog_bytes)} B（压缩 {compression_pct:.2f}%）"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
