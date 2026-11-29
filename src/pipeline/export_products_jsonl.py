#!/usr/bin/env python3
"""Generate or check the derived data/products.jsonl convenience copy.

The authoritative input is always data/products.json. The JSONL file is a
generated, gitignored convenience copy for line-oriented tools; never edit it
by hand.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "products.json"
TARGET = ROOT / "data" / "products.jsonl"
EXPECTED_COUNT = 476


def load_authoritative():
    try:
        rows = json.loads(SOURCE.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SystemExit(f"FAIL products_jsonl action=load_source error={exc}")
    if not isinstance(rows, list):
        raise SystemExit("FAIL products_jsonl action=load_source error=top_level_not_array")
    if len(rows) != EXPECTED_COUNT:
        raise SystemExit(
            f"FAIL products_jsonl action=validate_source count={len(rows)} expected={EXPECTED_COUNT}"
        )
    ids = [row.get("id") if isinstance(row, dict) else None for row in rows]
    missing = sum(1 for row_id in ids if not isinstance(row_id, str) or not row_id)
    duplicates = len(ids) - len(set(ids))
    if missing or duplicates:
        raise SystemExit(
            f"FAIL products_jsonl action=validate_source missing_ids={missing} duplicate_ids={duplicates}"
        )
    return rows


def read_jsonl(path):
    rows = []
    parse_errors = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        return None, [f"read: {exc}"]
    for line_number, line in enumerate(lines, 1):
        if not line:
            parse_errors.append(f"line {line_number}: empty")
            rows.append(None)
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            parse_errors.append(f"line {line_number}: {exc}")
            rows.append(None)
    return rows, parse_errors


def check_copy(rows):
    if not TARGET.is_file():
        print(f"FAIL products_jsonl action=check missing={TARGET}")
        return 1

    actual, parse_errors = read_jsonl(TARGET)
    if actual is None:
        print(f"FAIL products_jsonl action=check read_errors={len(parse_errors)}")
        return 1

    mismatch_rows = []
    if len(actual) == len(rows):
        mismatch_rows = [
            index + 1
            for index, (expected, current) in enumerate(zip(rows, actual))
            if current != expected
        ]

    ids = [row.get("id") for row in actual if isinstance(row, dict)]
    missing_ids = len(actual) - len(ids)
    duplicate_ids = len(ids) - len(set(ids))
    errors = []
    if parse_errors:
        errors.append(f"parse_errors={len(parse_errors)}")
    if len(actual) != len(rows):
        errors.append(f"rows={len(actual)} expected={len(rows)}")
    if mismatch_rows:
        errors.append(f"mismatch_rows={len(mismatch_rows)} first={mismatch_rows[0]}")
    if missing_ids:
        errors.append(f"missing_ids={missing_ids}")
    if duplicate_ids:
        errors.append(f"duplicate_ids={duplicate_ids}")

    if errors:
        print("FAIL products_jsonl action=check " + " ".join(errors))
        return 1

    print(f"PASS products_jsonl action=check rows={len(actual)} source={SOURCE} target={TARGET}")
    return 0


def write_copy(rows):
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    tmp = TARGET.with_suffix(TARGET.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    tmp.replace(TARGET)
    print(f"PASS products_jsonl action=generate rows={len(rows)} target={TARGET}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate the existing JSONL copy without rewriting it")
    args = parser.parse_args()

    rows = load_authoritative()
    if args.check:
        return check_copy(rows)
    return write_copy(rows)


if __name__ == "__main__":
    sys.exit(main())
