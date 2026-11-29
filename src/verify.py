#!/usr/bin/env python3
import hashlib
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "products.json"
JSONL_PATH = ROOT / "data" / "products.jsonl"
DIST = ROOT / "dist"
EXPECTED_COUNT = 476


def strip_tags(value):
    value = re.sub(r"<script.*?</script>", "", value, flags=re.S)
    value = re.sub(r"<[^>]+>", " ", value)
    return html.unescape(re.sub(r"\s+", " ", value)).strip()


def expected_buy_links(rec):
    links = []
    seen = set()
    buy = rec.get("buy") or {}
    for channel in buy.get("channels") or []:
        href = channel.get("href")
        if isinstance(href, str) and href.startswith(("https://", "http://")) and href not in seen:
            seen.add(href)
            links.append(href)
    href = buy.get("buyHref")
    if isinstance(href, str) and href.startswith(("https://", "http://")) and href not in seen:
        seen.add(href)
        links.append(href)
    return links


def validate_jsonl(products, problems):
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
        problems.append(("data", "jsonl_ids", {"rows": len(rows), "ids": len(jsonl_ids), "duplicates": duplicate_count}))

    ok = not any(problem[1].startswith("jsonl") for problem in problems)
    print(f"jsonl consistent: {'yes' if ok else 'no'} rows={len(rows)} parse_errors={len(parse_errors)}")
    return ok


try:
    products = json.load(open(DATA_PATH, encoding="utf-8"))
except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
    print(f"verify result: FAIL data_load={exc}")
    sys.exit(1)

problems = []
if not isinstance(products, list):
    problems.append(("data", "type", type(products).__name__))
    products = []

ids = []
by_id = {}
for row in products:
    row_id = row.get("id") if isinstance(row, dict) else None
    if isinstance(row_id, str) and row_id:
        ids.append(row_id)
        by_id[row_id] = row
    else:
        problems.append(("data", "missing_id", row_id if isinstance(row, dict) else "non-dict"))
id_counts = Counter(ids)
duplicate_ids = sorted(pid for pid, count in id_counts.items() if count > 1)
for pid in duplicate_ids:
    problems.append(("data", "duplicate_id", pid))

sample = ["sr-revox-line", "ba-laneige-wbcl", "ss-simpcare-lbd", "br-eucerin-urea", "tp-colgate-proargin"]
for pid in sample:
    if pid not in by_id:
        problems.append((pid, "missing_product", pid))
        print(pid, "missing product")
        continue
    rec = by_id[pid]
    page_path = DIST / "p" / pid / "index.html"
    if not page_path.exists():
        problems.append((pid, "missing_page", str(page_path)))
        print(pid, "missing page")
        continue
    raw = html.unescape(page_path.read_text(encoding="utf-8"))
    text = strip_tags(raw)
    legacy = rec.get("legacy") or {}
    v5 = rec.get("v5") or {}
    checks = {
        "product": rec.get("product") or "",
        "E": f"E{legacy.get('E')}",
        "S": f"S{legacy.get('score')}",
        "p_status": v5.get("p_status") or "未完成实用评估",
        "d_tier": v5.get("d_tier") or "尚无差异证据或待评",
    }
    for key, expected in checks.items():
        if expected and expected not in text:
            problems.append((pid, key, expected))
    for href in expected_buy_links(rec):
        if href not in raw:
            problems.append((pid, "buyhref", href))
    pid_problems = [p for p in problems if p[0] == pid]
    print(pid, "ok" if not pid_problems else pid_problems)

index_exists = (DIST / "index.html").is_file()
if not index_exists:
    problems.append(("index", "missing", "dist/index.html"))

detail_root = DIST / "p"
detail_paths = sorted(detail_root.glob("*/index.html")) if detail_root.is_dir() else []
detail_ids = {path.parent.name for path in detail_paths}
expected_ids = set(ids)
missing = sorted(expected_ids - detail_ids)
extra = sorted(detail_ids - expected_ids)
print("pages missing:", len(missing))
print("pages extra:", len(extra))
print("total products:", len(products))

source_bytes = b""
try:
    source_bytes = DATA_PATH.read_bytes()
except OSError as exc:
    problems.append(("data", "read_bytes", str(exc)))

dist_data_path = DIST / "data" / "products.json"
dist_data_matches = dist_data_path.is_file() and source_bytes and dist_data_path.read_bytes() == source_bytes
print("dist data identical to authoritative:", bool(dist_data_matches))
if not dist_data_matches:
    problems.append(("dist", "data_products_mismatch", str(dist_data_path)))

meta_path = DIST / "data" / "meta.json"
meta_ok = False
if meta_path.is_file():
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        expected_sha = hashlib.sha256(source_bytes).hexdigest() if source_bytes else None
        meta_ok = (
            meta.get("count") == len(products)
            and meta.get("productsSha256") == expected_sha
            and meta.get("generatedBy") == "src/build.py"
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        meta_ok = False
print("dist meta consistent:", meta_ok)
if not meta_ok:
    problems.append(("dist", "meta_mismatch", str(meta_path)))

validate_jsonl(products, problems)

if problems or missing or extra or len(products) != EXPECTED_COUNT or duplicate_ids:
    print(
        "verify result: FAIL "
        f"problems={len(problems)} missing={len(missing)} extra={len(extra)} "
        f"products={len(products)} duplicate_ids={len(duplicate_ids)} index={1 if index_exists else 0}"
    )
    sys.exit(1)

print(f"verify result: PASS products={len(products)} detail_pages={len(detail_paths)} index=1")
