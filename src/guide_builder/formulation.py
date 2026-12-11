"""Derive the public formulation/evaluation view from the v29 data layer.

The formulation layer is additive: ``data/products.json`` stays the only
product master data, and this module never writes back to it.  It reads the
versioned datasets under ``data/formulation`` and produces a compact,
deterministic index that the static page can render and ``src/verify.py`` can
re-check.  It deliberately keeps machine-only material (source refs, prose
rationales, internal paths) out of the public build output.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

FORMULATION_INDEX_VERSION = 1

INGREDIENT_LIST_STATUS_LABELS = {
    "complete": "完整公开",
    "partial": "部分公开",
    "absent": "未公开",
    "unknown": "未知",
}

FORMULA_STRUCTURE_STATUS_LABELS = {
    "described": "已描述",
    "partial": "部分描述",
    "unknown": "未知",
    "not_applicable": "不适用",
}

SYNTHESIS_STANCE_LABELS = {
    "favorable": "整体支持",
    "mixed": "喜忧参半",
    "caution": "需谨慎",
    "unknown": "未知",
}

UNCERTAINTY_LEVEL_LABELS = {
    "low": "低",
    "medium": "中",
    "high": "高",
    "unknown": "未知",
}

MARKET_LABELS = {
    "CN": "中国大陆",
    "HK": "中国香港",
    "TW": "中国台湾",
    "JP": "日本",
    "KR": "韩国",
    "US": "美国",
    "EU": "欧洲",
    "GLOBAL": "全球",
    "unknown": "未记录",
}

EXPECTED_DIMENSIONS = (
    "claim_evidence_strength",
    "irritation_allergy_barrier_risk",
    "skin_type_scenario_fit",
    "layering_conflict_use_constraints",
    "label_filing_version_formula_trust",
    "practicality_cost_burden",
)


class FormulationError(Exception):
    """Raised when the formulation layer exists but cannot be used safely."""


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise FormulationError(f"缺少配方数据文件：{path.name}") from exc
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FormulationError(f"无法解析配方数据文件 {path.name}：{exc}") from exc
    if not isinstance(value, dict):
        raise FormulationError(f"配方数据文件 {path.name} 顶层必须是对象")
    return value


def _read_jsonl(path: Path, expected_dataset: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    try:
        lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    except FileNotFoundError as exc:
        raise FormulationError(f"缺少配方数据文件：{path.name}") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise FormulationError(f"无法读取配方数据文件 {path.name}：{exc}") from exc
    if not lines:
        raise FormulationError(f"配方数据文件 {path.name} 为空")

    records: list[dict[str, Any]] = []
    meta: dict[str, Any] | None = None
    for line_number, line in enumerate(lines, 1):
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise FormulationError(f"{path.name} 第 {line_number} 行无法解析：{exc}") from exc
        if not isinstance(row, dict):
            raise FormulationError(f"{path.name} 第 {line_number} 行必须是对象")
        if "knowledge_status" in row:
            raise FormulationError(
                f"{path.name} 第 {line_number} 行含作者记录级 knowledge_status，v1 契约不允许"
            )
        record_type = row.get("record_type")
        if record_type == "dataset_meta":
            if meta is not None:
                raise FormulationError(f"{path.name} 出现多个 dataset_meta 行")
            meta = row
        else:
            records.append(row)

    if meta is None:
        raise FormulationError(f"{path.name} 缺少 dataset_meta 行")
    if meta.get("dataset") != expected_dataset:
        raise FormulationError(
            f"{path.name} dataset_meta.dataset={meta.get('dataset')!r}，期望 {expected_dataset!r}"
        )
    population_status = meta.get("population_status")
    if population_status == "empty" and records:
        raise FormulationError(f"{path.name} 标记为 empty 但存在数据记录")
    if population_status in {"partial", "complete"} and not records:
        raise FormulationError(f"{path.name} 标记为 {population_status} 但没有任何数据记录")
    return meta, records


def _require_string(mapping: dict[str, Any], key: str, context: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value:
        raise FormulationError(f"{context}.{key} 必须是非空字符串")
    return value


def load_formulation_bundle(formulation_dir: Path) -> dict[str, Any] | None:
    """Load and lightly sanity-check the formulation datasets.

    Returns ``None`` when the directory is absent, so an older checkout without
    the additive layer still builds the original site.
    """
    if not formulation_dir.is_dir():
        return None

    schema = _read_json(formulation_dir / "schema-v1.json")
    rubric = _read_json(formulation_dir / "rubric-v1.json")
    batch = _read_json(formulation_dir / "batch-v1.json")

    schema_version = _require_string(schema, "x-schema-version", "schema-v1.json")
    if schema_version != "formulation.schema.v1":
        raise FormulationError(f"不支持的配方 schema 版本：{schema_version}")
    rubric_version = _require_string(rubric, "rubric_version", "rubric-v1.json")
    if rubric_version != "formulation.rubric.v1":
        raise FormulationError(f"不支持的配方 rubric 版本：{rubric_version}")
    if rubric.get("schema_version") != schema_version:
        raise FormulationError("rubric-v1.json 与 schema-v1.json 的 schema version 不一致")
    if batch.get("schema_version") != schema_version:
        raise FormulationError("batch-v1.json 与 schema-v1.json 的 schema version 不一致")

    dimensions = rubric.get("dimensions")
    if not isinstance(dimensions, dict):
        raise FormulationError("rubric-v1.json 缺少 dimensions 对象")
    dimension_ids = list(dimensions)
    if tuple(dimension_ids) != EXPECTED_DIMENSIONS:
        raise FormulationError(
            "rubric 维度与站点集成契约不一致："
            f"{dimension_ids!r} != {list(EXPECTED_DIMENSIONS)!r}"
        )

    members = batch.get("members")
    if not isinstance(members, list) or not members:
        raise FormulationError("batch-v1.json 缺少非空 members 数组")
    if batch.get("status") != "complete":
        raise FormulationError(f"batch-v1.json status={batch.get('status')!r}，仅支持 complete 批次")
    if batch.get("size_target") != len(members):
        raise FormulationError(
            f"batch-v1.json size_target={batch.get('size_target')!r} 与 members={len(members)} 不一致"
        )
    excluded = batch.get("excluded")
    if not isinstance(excluded, list):
        raise FormulationError("batch-v1.json 缺少 excluded 数组")

    meta_by_dataset: dict[str, dict[str, Any]] = {}
    records_by_dataset: dict[str, list[dict[str, Any]]] = {}
    for dataset, filename in (
        ("ingredients", "ingredients-v1.jsonl"),
        ("product_formulas", "product-formulas-v1.jsonl"),
        ("evaluations", "evaluations-v1.jsonl"),
        ("sources", "sources-v1.jsonl"),
    ):
        meta, records = _read_jsonl(formulation_dir / filename, dataset)
        if meta.get("schema_version") != schema_version:
            raise FormulationError(f"{filename} 与 schema-v1.json 的 schema version 不一致")
        meta_by_dataset[dataset] = meta
        records_by_dataset[dataset] = records

    member_product_ids = [
        _require_string(member, "product_id", f"batch-v1.json members[{index}]")
        for index, member in enumerate(members)
        if isinstance(member, dict)
    ]
    if len(member_product_ids) != len(members):
        raise FormulationError("batch-v1.json members 中存在非对象条目")
    if len(set(member_product_ids)) != len(member_product_ids):
        raise FormulationError("batch-v1.json members 含重复 product_id")

    formulas = records_by_dataset["product_formulas"]
    evaluations = records_by_dataset["evaluations"]
    formula_ids = {row.get("id") for row in formulas}
    formula_by_product: dict[str, dict[str, Any]] = {}
    for row in formulas:
        if row.get("record_type") != "product_formula":
            raise FormulationError(f"product-formulas 记录 {row.get('id')!r} 类型不是 product_formula")
        product_id = _require_string(row, "product_id", f"product_formula {row.get('id')!r}")
        if product_id in formula_by_product:
            raise FormulationError(f"product-formulas 含重复 product_id：{product_id}")
        formula_by_product[product_id] = row

    evaluation_by_formula: dict[str, dict[str, Any]] = {}
    for row in evaluations:
        if row.get("record_type") != "evaluation":
            raise FormulationError(f"evaluations 记录 {row.get('id')!r} 类型不是 evaluation")
        if row.get("rubric_version") != rubric_version:
            raise FormulationError(f"评价记录 {row.get('id')!r} 的 rubric_version 不一致")
        if "score" in row:
            raise FormulationError(f"评价记录 {row.get('id')!r} 含顶层 score，单标量分被禁止")
        synthesis_raw = row.get("synthesis")
        if synthesis_raw is not None and not isinstance(synthesis_raw, dict):
            raise FormulationError(f"评价记录 {row.get('id')!r} 的 synthesis 必须是对象或 null")
        if isinstance(synthesis_raw, dict) and "score" in synthesis_raw:
            raise FormulationError(f"评价记录 {row.get('id')!r} 的 synthesis 含 score，单标量分被禁止")
        formula_id = _require_string(row, "product_formula_id", f"evaluation {row.get('id')!r}")
        if formula_id in evaluation_by_formula:
            raise FormulationError(f"evaluations 含重复 product_formula_id：{formula_id}")
        evaluation_by_formula[formula_id] = row
        row_dimensions = row.get("dimensions")
        if not isinstance(row_dimensions, dict) or set(row_dimensions) != set(EXPECTED_DIMENSIONS):
            raise FormulationError(f"评价记录 {row.get('id')!r} 未完整覆盖六个维度")

    missing_formulas = sorted(pid for pid in member_product_ids if pid not in formula_by_product)
    if missing_formulas:
        raise FormulationError(f"批次成员缺少产品配方记录：{missing_formulas}")
    missing_evaluations = sorted(
        formula_by_product[pid]["id"]
        for pid in member_product_ids
        if formula_by_product[pid]["id"] not in evaluation_by_formula
    )
    if missing_evaluations:
        raise FormulationError(f"批次成员缺少六维评价记录：{missing_evaluations}")

    source_title_by_id: dict[str, str] = {}
    for row in records_by_dataset["sources"]:
        if row.get("record_type") != "source":
            raise FormulationError(f"sources 记录 {row.get('id')!r} 类型不是 source")
        source_id = _require_string(row, "id", "source")
        if source_id in source_title_by_id:
            raise FormulationError(f"sources 含重复 id：{source_id}")
        source_title_by_id[source_id] = _require_string(row, "title", f"source {source_id}")

    return {
        "schema_version": schema_version,
        "rubric_version": rubric_version,
        "batch": batch,
        "rubric": rubric,
        "meta_by_dataset": meta_by_dataset,
        "records_by_dataset": records_by_dataset,
        "member_product_ids": member_product_ids,
        "formula_by_product": formula_by_product,
        "evaluation_by_formula": evaluation_by_formula,
        "formula_ids": formula_ids,
        "source_title_by_id": source_title_by_id,
    }


def build_formulation_index(products: list[dict[str, Any]], bundle: dict[str, Any]) -> dict[str, Any]:
    """Build the deterministic public formulation index for the active batch."""
    by_id = {row["id"]: row for row in products}
    batch = bundle["batch"]
    rubric = bundle["rubric"]
    dimensions = rubric["dimensions"]
    records = bundle["records_by_dataset"]

    member_product_ids = bundle["member_product_ids"]
    by_product = bundle["formula_by_product"]
    eval_by_formula = bundle["evaluation_by_formula"]
    source_title_by_id = bundle["source_title_by_id"]
    evidence_type_meta = rubric.get("evidence_types")
    if not isinstance(evidence_type_meta, dict) or not evidence_type_meta:
        raise FormulationError("rubric-v1.json 缺少非空 evidence_types 对象")
    for evidence_type, evidence_meta in evidence_type_meta.items():
        if not isinstance(evidence_meta, dict):
            raise FormulationError(f"rubric.evidence_types.{evidence_type} 必须是对象")
        _require_string(evidence_meta, "label_zh", f"rubric.evidence_types.{evidence_type}")

    missing_products = sorted(pid for pid in member_product_ids if pid not in by_id)
    if missing_products:
        raise FormulationError(f"批次成员未出现在权威商品数据中：{missing_products}")

    dimension_values = {"known": 0, "unknown": 0, "conflicted": 0, "total": 0}
    objects: list[dict[str, Any]] = []
    enriched = 0
    unknown_objects = 0
    conflicted_objects = 0

    for product_id in sorted(member_product_ids):
        product = by_id[product_id]
        formula = by_product[product_id]
        evaluation = eval_by_formula[formula["id"]]

        ingredient_list = formula.get("ingredient_list")
        if not isinstance(ingredient_list, dict):
            raise FormulationError(f"{formula['id']} 缺少 ingredient_list 对象")
        ingredient_status = ingredient_list.get("status")
        if ingredient_status not in INGREDIENT_LIST_STATUS_LABELS:
            raise FormulationError(f"{formula['id']} ingredient_list.status={ingredient_status!r} 不受支持")
        items = ingredient_list.get("items")
        if not isinstance(items, list):
            raise FormulationError(f"{formula['id']} ingredient_list.items 必须是数组")
        if items:
            enriched += 1

        formula_structure = formula.get("formula_structure")
        if not isinstance(formula_structure, dict):
            raise FormulationError(f"{formula['id']} 缺少 formula_structure 对象")
        structure_status = formula_structure.get("status")
        if structure_status not in FORMULA_STRUCTURE_STATUS_LABELS:
            raise FormulationError(f"{formula['id']} formula_structure.status={structure_status!r} 不受支持")

        core_actives = formula.get("core_actives")
        if not isinstance(core_actives, list):
            raise FormulationError(f"{formula['id']} core_actives 必须是数组")
        active_names = []
        for active in core_actives:
            if isinstance(active, dict) and isinstance(active.get("name"), str) and active["name"]:
                active_names.append(active["name"])

        rendered_dimensions = []
        unknown_count = 0
        conflicted_count = 0
        for dimension_id in EXPECTED_DIMENSIONS:
            dimension_meta = dimensions[dimension_id]
            dimension_value = evaluation["dimensions"][dimension_id]
            if not isinstance(dimension_value, dict):
                raise FormulationError(
                    f"{evaluation['id']} 维度 {dimension_id} 的评价值必须是对象"
                )
            value = dimension_value.get("value")
            value_meta = (dimension_meta.get("values") or {}).get(value)
            if not isinstance(value_meta, dict):
                raise FormulationError(
                    f"{evaluation['id']} 维度 {dimension_id} 的值 {value!r} 不在 rubric 枚举中"
                )
            label = _require_string(value_meta, "label_zh", f"rubric.{dimension_id}.values.{value}")
            raw_evidence_types = dimension_value.get("evidence_types")
            if not isinstance(raw_evidence_types, list):
                raise FormulationError(
                    f"{evaluation['id']} 维度 {dimension_id} 的 evidence_types 必须是数组"
                )
            evidence_type_labels = []
            for evidence_type in raw_evidence_types:
                if not isinstance(evidence_type, str):
                    raise FormulationError(
                        f"{evaluation['id']} 维度 {dimension_id} 的 evidence_types 含非字符串元素"
                    )
                evidence_meta = evidence_type_meta.get(evidence_type)
                if not isinstance(evidence_meta, dict):
                    raise FormulationError(
                        f"{evaluation['id']} 维度 {dimension_id} 的证据类型 {evidence_type!r} 不在 rubric 中"
                    )
                evidence_type_labels.append(
                    _require_string(
                        evidence_meta,
                        "label_zh",
                        f"rubric.evidence_types.{evidence_type}",
                    )
                )
            uncertainty = dimension_value.get("uncertainty")
            uncertainty_level = uncertainty.get("level") if isinstance(uncertainty, dict) else None
            if uncertainty_level not in UNCERTAINTY_LEVEL_LABELS:
                raise FormulationError(
                    f"{evaluation['id']} 维度 {dimension_id} 的 uncertainty.level 不受支持：{uncertainty_level!r}"
                )
            conflict_source_labels: list[str] = []
            if value == "conflicted":
                raw_conflict_refs = dimension_value.get("conflict_refs") or []
                if not isinstance(raw_conflict_refs, list) or len(set(raw_conflict_refs)) < 2:
                    raise FormulationError(
                        f"{evaluation['id']} 维度 {dimension_id} 标记 conflicted 但缺少两个不同来源"
                    )
                for ref in raw_conflict_refs:
                    if ref not in source_title_by_id:
                        raise FormulationError(
                            f"{evaluation['id']} 维度 {dimension_id} 的冲突来源 {ref!r} 在 sources 中不存在"
                        )
                    conflict_source_labels.append(source_title_by_id[ref])
            if value == "unknown":
                unknown_count += 1
            elif value == "conflicted":
                conflicted_count += 1
            rendered_dimensions.append(
                {
                    "id": dimension_id,
                    "label": _require_string(dimension_meta, "label_zh", f"rubric.{dimension_id}"),
                    "value": value,
                    "valueLabel": label,
                    "evidenceTypes": list(raw_evidence_types),
                    "evidenceTypeLabels": evidence_type_labels,
                    "uncertaintyLevel": uncertainty_level,
                    "uncertaintyLabel": UNCERTAINTY_LEVEL_LABELS[uncertainty_level],
                    "conflictSourceLabels": conflict_source_labels,
                }
            )
            if value == "unknown":
                dimension_values["unknown"] += 1
            elif value == "conflicted":
                dimension_values["conflicted"] += 1
            else:
                dimension_values["known"] += 1
            dimension_values["total"] += 1

        if unknown_count:
            unknown_objects += 1
        if conflicted_count:
            conflicted_objects += 1

        synthesis_raw = evaluation.get("synthesis")
        if synthesis_raw is not None and not isinstance(synthesis_raw, dict):
            raise FormulationError(f"{evaluation['id']} 的 synthesis 必须是对象或 null")
        if isinstance(synthesis_raw, dict) and "score" in synthesis_raw:
            raise FormulationError(f"{evaluation['id']} 的 synthesis 含 score，单标量分被禁止")
        synthesis = synthesis_raw or {}
        stance = synthesis.get("stance")
        weights = synthesis.get("dimension_weights")
        weight_pcts: dict[str, int] = {}
        weight_total_pct = 0
        if isinstance(weights, dict):
            missing_weight_keys = [
                dimension_id for dimension_id in EXPECTED_DIMENSIONS if dimension_id not in weights
            ]
            if missing_weight_keys:
                raise FormulationError(
                    f"{evaluation['id']} 综合权重缺少维度：{missing_weight_keys}"
                )
            raw_total = 0.0
            for dimension_id in EXPECTED_DIMENSIONS:
                weight = weights.get(dimension_id)
                if not isinstance(weight, (int, float)):
                    raise FormulationError(
                        f"{evaluation['id']} 综合权重 {dimension_id} 不是数值"
                    )
                raw_total += float(weight)
                weight_pcts[dimension_id] = round(float(weight) * 100)
            if abs(raw_total - 1.0) > 1e-9:
                raise FormulationError(
                    f"{evaluation['id']} 综合权重总和不是 1.0：{raw_total}"
                )
            weight_total_pct = sum(weight_pcts.values())

        objects.append(
            {
                "productId": product_id,
                "productName": product["product"],
                "category": product["cat"],
                "categoryLabel": product["cat_label"],
                "formulaId": formula["id"],
                "evaluationId": evaluation["id"],
                "market": formula.get("market") or "unknown",
                "marketLabel": MARKET_LABELS.get(formula.get("market") or "unknown", str(formula.get("market"))),
                "versionLabel": formula.get("version_label") or "未记录",
                "ingredientListStatus": ingredient_status,
                "ingredientListStatusLabel": INGREDIENT_LIST_STATUS_LABELS[ingredient_status],
                "ingredientItemCount": len(items),
                "coreActives": active_names,
                "formulaStructureStatus": structure_status,
                "formulaStructureStatusLabel": FORMULA_STRUCTURE_STATUS_LABELS[structure_status],
                "dimensions": rendered_dimensions,
                "knownDimensionCount": len(EXPECTED_DIMENSIONS) - unknown_count - conflicted_count,
                "unknownDimensionCount": unknown_count,
                "conflictedDimensionCount": conflicted_count,
                "synthesisStance": stance,
                "synthesisStanceLabel": SYNTHESIS_STANCE_LABELS.get(stance, "未给出"),
                "synthesisWeights": weight_pcts,
                "synthesisWeightsTotalPct": weight_total_pct,
            }
        )

    counts = {
        "productFormulas": len(records["product_formulas"]),
        "evaluations": len(records["evaluations"]),
        "ingredients": len(records["ingredients"]),
        "sources": len(records["sources"]),
        "batchMembers": len(member_product_ids),
        "batchExcluded": len(batch["excluded"]),
        "enrichedObjects": enriched,
        "unknownObjects": unknown_objects,
        "conflictedObjects": conflicted_objects,
    }
    return {
        "version": FORMULATION_INDEX_VERSION,
        "generatedBy": "src/build.py",
        "schemaVersion": bundle["schema_version"],
        "rubricVersion": bundle["rubric_version"],
        "batch": {
            "id": batch.get("id") or "unknown",
            "status": batch.get("status"),
            "size": len(member_product_ids),
            "excluded": len(batch["excluded"]),
        },
        "counts": counts,
        "dimensionValues": dimension_values,
        "evidenceTypes": [
            {
                "id": evidence_type,
                "label": _require_string(
                    evidence_meta,
                    "label_zh",
                    f"rubric.evidence_types.{evidence_type}",
                ),
            }
            for evidence_type, evidence_meta in evidence_type_meta.items()
        ],
        "dimensions": [
            {
                "id": dimension_id,
                "label": _require_string(dimensions[dimension_id], "label_zh", f"rubric.{dimension_id}"),
            }
            for dimension_id in EXPECTED_DIMENSIONS
        ],
        "objects": objects,
    }


def _h(value: Any) -> str:
    import html

    return html.escape("" if value is None else str(value), quote=True)


def _dimension_detail_html(dim: dict[str, Any]) -> str:
    evidence = "、".join(dim["evidenceTypeLabels"]) if dim["evidenceTypeLabels"] else "无适用证据"
    text = f'<strong>{_h(dim["valueLabel"])}</strong> · 证据类型：{_h(evidence)} · 不确定性：{_h(dim["uncertaintyLabel"])}'
    if dim.get("conflictSourceLabels"):
        text += f' · 冲突来源：{_h("；".join(dim["conflictSourceLabels"]))}'
    return text


def _weights_text(obj: dict[str, Any]) -> str:
    parts = " / ".join(
        f"{obj['synthesisWeights'].get(dim_id, 0)}%" for dim_id in EXPECTED_DIMENSIONS
    )
    return f"{parts}（总和 {obj['synthesisWeightsTotalPct']}%）"


def render_formulation_html(index: dict[str, Any], config: dict[str, Any]) -> str:
    """Render dist/formulation/index.html from the derived formulation index."""
    name = config["siteName"]
    counts = index["counts"]
    dimension_values = index["dimensionValues"]
    objects = index["objects"]

    dimension_legend = "".join(
        f"<li><strong>{_h(dim['label'])}</strong></li>" for dim in index["dimensions"]
    )
    evidence_legend = "、".join(_h(item["label"]) for item in index["evidenceTypes"])
    uncertainty_legend = "、".join(_h(label) for label in UNCERTAINTY_LEVEL_LABELS.values())

    object_panels = []
    for obj in objects:
        actives = "、".join(obj["coreActives"]) if obj["coreActives"] else "未记录具名核心活性"
        ingredient_line = (
            f'{_h(obj["ingredientListStatusLabel"])} · 具名成分线索 '
            f'{obj["ingredientItemCount"]} 条'
        )
        weight_parts = _weights_text(obj)
        dimension_rows = "".join(
            f'<div class="field"><dt>{_h(dim["label"])}</dt><dd>{_dimension_detail_html(dim)}</dd></div>'
            for dim in obj["dimensions"]
        )
        object_panels.append(
            f"""
  <section class="panel" id="p-{_h(obj['productId'])}">
    <h2><a href="../p/{_h(obj['productId'])}/index.html">{_h(obj['productName'])}</a></h2>
    <p class="note">{_h(obj['categoryLabel'])} · 市场 {_h(obj['marketLabel'])} · 版本标签：{_h(obj['versionLabel'])}</p>
    <dl class="fields">
      <div class="field"><dt>成分表记录</dt><dd>{ingredient_line}</dd></div>
      <div class="field"><dt>核心活性</dt><dd>{_h(actives)}</dd></div>
      <div class="field"><dt>配方结构</dt><dd>{_h(obj['formulaStructureStatusLabel'])}</dd></div>
      <div class="field"><dt>六维状态</dt><dd>已评估 {obj['knownDimensionCount']} · 未知 {obj['unknownDimensionCount']} · 冲突 {obj['conflictedDimensionCount']}</dd></div>
    </dl>
    <h3>六维评价</h3>
    <dl class="fields">
      {dimension_rows}
    </dl>
    <p class="note">综合定性：{_h(obj['synthesisStanceLabel'])}。六维权重依次为 {_h(weight_parts)}
    （宣称证据／风险／场景适配／叠加约束／标签版本／实用性），只作公开权重的定性汇总，不是单一总分；
    本对象未知维度 {obj['unknownDimensionCount']} 个、冲突维度 {obj['conflictedDimensionCount']} 个，
    未知与冲突保持可见，不做推断填补。</p>
  </section>"""
        )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>配方与多标准评价 · {_h(name)}</title>
<meta name="description" content="同一配方按六个相互独立的标准分别展示，不做单一总分">
<link rel="icon" href="data:,">
<link rel="stylesheet" href="../assets/style.css">
</head>
<body data-page="formulation">
<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="../index.html">{_h(name)}</a>
    <nav class="topnav" aria-label="主导航">
      <a class="nav-link" href="../index.html">返回日常选购</a>
      <a class="nav-link" href="../about/index.html">选购与核验说明</a>
      <a class="nav-link nav-link-rx" href="../index.html?board=rx">治疗／创面</a>
    </nav>
  </div>
</header>
<main class="about-page">
  <p class="crumbs"><a href="../index.html">首页</a> / 配方与多标准评价</p>
  <h1>配方与多标准评价</h1>
  <p class="lede">同一配方按六个相互独立的标准分别展示，不压成一个单一总分。每条结果都保留自己的证据状态；未知和冲突是正式结果，不会被平均掉，也不会被补写成正面结论。</p>

  <section class="panel" id="scope">
    <h2>当前数据范围</h2>
    <dl class="fields">
      <div class="field"><dt>批次</dt><dd>{_h(index['batch']['id'])} · {_h(index['batch']['status'])} · {counts['batchMembers']} 个对象</dd></div>
      <div class="field"><dt>配方与评价记录</dt><dd>产品配方 {counts['productFormulas']} 条 · 六维评价 {counts['evaluations']} 条</dd></div>
      <div class="field"><dt>可复用成分与来源</dt><dd>成分 {counts['ingredients']} 条 · 来源 {counts['sources']} 条</dd></div>
      <div class="field"><dt>有具名成分线索</dt><dd>{counts['enrichedObjects']} / {counts['batchMembers']} 个对象</dd></div>
      <div class="field"><dt>未知与冲突</dt><dd>至少一个未知维度的对象 {counts['unknownObjects']} 个 · 存在开放冲突的对象 {counts['conflictedObjects']} 个</dd></div>
      <div class="field"><dt>维度值</dt><dd>已评估 {dimension_values['known']} 个 · 未知 {dimension_values['unknown']} 个 · 冲突 {dimension_values['conflicted']} 个（共 {dimension_values['total']} 个）</dd></div>
      <div class="field"><dt>版本</dt><dd>{_h(index['schemaVersion'])} · {_h(index['rubricVersion'])}</dd></div>
    </dl>
    <p class="note">该页是公开可读的派生视图；完整字段、来源引用、逐条理由和未知／冲突条目保留在版本化的配方数据层中。批次满额只表示确定性成员已齐，不表示配方知识完整。</p>
  </section>

  <section class="panel" id="standards">
    <h2>六个相互独立的标准</h2>
    <ol class="about-list">
      {dimension_legend}
    </ol>
    <p class="note">每维都有独立取值、证据与不确定性。证据类型图例：{evidence_legend}。不确定性图例：{uncertainty_legend}。若展示综合定性，只使用公开权重的定性汇总，不使用单一分数，也不把未知或冲突维度抹平。</p>
  </section>
{''.join(object_panels)}

  <div class="about-actions">
    <a class="btn-primary" href="../index.html">回到日常选购指南</a>
    <a class="btn-secondary" href="../about/index.html">查看选购与核验说明</a>
  </div>
</main>
<footer>
  <p>{_h(config['footerNote'])}</p>
  <p class="small">配方与多标准评价来自版本化数据层；未知与冲突保持可见，不替代个人耐受判断或医生诊断。</p>
</footer>
</body>
</html>
"""
