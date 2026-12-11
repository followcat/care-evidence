# data/formulation v1

Versioned, additive formulation knowledge layer for v29.

- Schema: `schema-v1.json` (`formulation.schema.v1`)
- Rubric: `rubric-v1.json` (`formulation.rubric.v1`)
- Record datasets: `sources-v1.jsonl`, `ingredients-v1.jsonl`, `product-formulas-v1.jsonl`, `evaluations-v1.jsonl`
- Batch: `batch-v1.json` (v29 A2: `status=complete`, 12 members, 145 pool exclusions with reasons)
- Batch report: `../../docs/formulation-batch-v1-report.md`
- Final v29 report: `../../docs/formulation-v29-final-report.md`
- External budget evidence and the deterministic materializer live in the workspace's internal
  `verification/` directory; that directory is not shipped in the public assembly.
- Migration, coverage and compatibility notes: `../../docs/formulation-data-v1.md`

Each JSONL file starts with exactly one `dataset_meta` line. A1 shipped an empty
initial state (`population_status=empty`); A2 appends records after the meta
line (`population_status=partial`). Do not rewrite `data/products.json`, and
do not put unknown or conflicted findings into a single black-box score.

There is no author-entered record-level knowledge status. Records carry
explicit per-field statuses (`ingredient_list.status`,
`formula_structure.status`, `version_differences.status`, claim status,
concentration status, rubric dimension values) plus explicit `unknowns` and
`conflicts`. The validator computes a deterministic, non-authoritative
coverage summary (`formulation.coverage.v1`) for reporting only; it never
replaces an explicit unknown or conflict and is not a truth verdict.

A2 uses existing library evidence first. It adds 12 product formulas, 12 six-dimension
evaluations, 18 reusable ingredient records and 26 source records. Most formula
lists are partial or unknown; one Curel pseudo-ceramide concentration/version conflict stays open. Four external
units were used (two searches plus two Kao China brand pages); one local AnySearch doc lookup cost 0
units. No ecommerce or community source was used as formula evidence.

```bash
python3 verification/validate_formulation_v1.py
python3 verification/test_formulation_v1.py
```
