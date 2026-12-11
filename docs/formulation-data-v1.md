# 配方知识数据层 v1（v29 A1 基础 + A2 首批）

本文件说明 `data/formulation/` 的版本化、可追溯、机器可读数据层，以及它与现有商品模型、A2 批次和站点构建的关系。v29 A1 建立 schema、validator、测试和空初始状态；v29 A2 已在此契约上物化 12 个现有库内对象、18 条成分记录与 12 条六维评价；v29 A3 已把该层以 additive 方式接入站点派生页与 `src/verify.py`。A2 仍不声称拥有完整批次 INCI；未知/冲突按字段保留。

## 1. 版本与范围

| 项目 | 值 |
|---|---|
| schema 版本 | `formulation.schema.v1` |
| rubric 版本 | `formulation.rubric.v1` |
| coverage 版本 | `formulation.coverage.v1` |
| 数据层版本 | `v1` |
| 文件命名 | 所有 JSON/JSONL 文件带 `v1` 后缀 |
| 作用方式 | additive：不重写 `data/products.json`，不改 v25–v28 冻结产物 |
| A1 范围 | schema、rubric、validator、正/负 fixtures、空初始状态、迁移文档 |
| A2 范围 | 12 个现有库内对象、配方/成分/来源/六维评价、确定性 batch、候选排除理由、外部预算台账 |
| A1/A2 明确不做 | 站点渲染改造（A3 已完成 additive 接入）、push/PR/Pages、购买链 admission 变更、v28 ecommerce probe/SkinCeuticals rescue |

**核心约定：不存在作者手写的记录级 knowledge status。** 作者只写每类字段自己的显式状态、`unknowns` 与 `conflicts`；validator 可以计算一份覆盖率摘要，但那只用于报告，不是作者输入，也不是事实裁决。

## 2. 精确产物

| 文件 | 作用 |
|---|---|
| `data/formulation/schema-v1.json` | JSON Schema 2020-12 子集描述，定义所有记录类型、枚举与 coverage 词表 |
| `data/formulation/ingredients-v1.jsonl` | 18 条 A2 成分记录（A1 为空初始状态） |
| `data/formulation/product-formulas-v1.jsonl` | 12 条 A2 产品配方记录（A1 为空初始状态） |
| `data/formulation/evaluations-v1.jsonl` | 12 条 A2 六维评价记录（A1 为空初始状态） |
| `data/formulation/sources-v1.jsonl` | 26 条来源记录（库内记录 + 库内引文 + 2 个 Kao 页面，A1 为空初始状态） |
| `data/formulation/batch-v1.json` | 确定性批次；A2 `status=complete`、`members=12`、`excluded=145` |
| `data/formulation/rubric-v1.json` | 六维 rubric、取值枚举、证据类型与等级定义、状态策略 |
| `verification/validate_formulation_v1.py` | 离线确定性 validator + coverage 计算 |
| `verification/test_formulation_v1.py` | schema、provenance/evidence、rubric、显式 unknown/conflicted、coverage、A2 batch、正/负 fixtures 回归测试 |
| `verification/build_formulation_v1_batch.py` | 离线、stdlib-only、确定性的 A2 批次物化器 |
| `verification/v29-a2-batch-summary.json` | A2 attempted/enriched/unknown/conflicted、记录数和外部单位摘要 |
| `verification/v29-a2-external-budget.json` | 4 个外部单位的分类、对象、结果与上限核对（另有 1 次 0 单位本地 doc） |
| `docs/formulation-batch-v1-report.md` | 面向用户的中文 A2 首批报告 |
| `verification/fixtures/formulation-v1/` | 正/负 fixtures；只用于验证机制，不是实质证据 |

## 3. JSONL 元数据契约

每个 JSONL 文件的第一行必须是且只能是一个 `dataset_meta` 记录：

```json
{"record_type":"dataset_meta","schema_version":"formulation.schema.v1","dataset":"ingredients","dataset_version":"v1","population_status":"empty","updated_at":"YYYY-MM-DD","notes":"..."}
```

- `dataset` 必须与文件名对应：`ingredients`、`product_formulas`、`evaluations`、`sources`。
- `population_status` 为 `empty | partial | complete | blocked`；`empty` 时不得有数据记录，`partial`/`complete` 时必须有记录。
- A2 只在 meta 行之后追加记录；不要插入第二个 meta 行。
- A1 的四个 JSONL 文件只有 meta 行；A2 已把它们更新为 `population_status=partial` 并在 meta 之后追加 12 条产品配方、12 条评价、18 条成分和 26 条来源记录。空 JSONL 不是“无数据”结论。

## 4. 记录模型

### 4.0 ID 与引用约定

| 对象 | ID 前缀 | 示例 |
|---|---|---|
| 来源 | `src-` | `src-cn-brand-page` |
| 成分 | `ing-` | `ing-niacinamide` |
| 产品配方 | `pf-` | `pf-cr-curel` |
| 评价 | `eval-` | `eval-cr-curel-v1` |
| 宣称 | `claim-` | `claim-cr-curel-barrier` |
| 批次 | `batch-` | `batch-v29-a2` |

跨记录引用使用以下前缀之一：`src-…`、`pf-…`、`ing-…`、`eval-…`、`claim-…`、`product:<product_id>`、`artifact:<仓库相对路径>`、`rubric:formulation.rubric.v1#<dimension>`。`artifact:` 只接受仓库内路径；`product:` 必须指向 `data/products.json` 中已存在的对象。

### 4.1 `source`

来源记录登记标题、来源类型、发布方、定位符（仓库相对路径或公开 URL）、语言、访问级别、证据等级提示、捕获日期、可达性状态和不确定性。A1 未联网；A2 对 `cr-curel` 使用 1 次公开搜索 + 2 个花王中国官网页面，对 `cr-cerave-c` 使用 1 次公开搜索（仅电商/社区/品牌介绍片段，未作为配方事实），共 4 个外部单位；另有 1 次 `anysearch_cli.py doc` 本地查文档为 0 单位。其余来源为库内记录或库内引文，因此多数 `url_status` 仍为 `not_checked` 或 `not_a_url`，只有 2 个 Kao 页面为 `reachable`。

来源类型：`brand_official`、`regulator_filing`、`peer_reviewed`、`public_review`、`reference_database`、`retailer_page`、`internal_research_pack`、`library_record`、`other`。

`url_status` 是来源自身的显式状态，不是记录级结论：`not_checked` 表示尚未核实，`reachable`/`blocked`/`dead`/`not_a_url` 是已完成的来源判断，`unknown` 表示无法判断。

### 4.2 `ingredient`

成分记录包含 INCI 名、中文名、别名、功能枚举、`provenance`、`unknowns`、`conflicts`，可选 `version_context`。功能枚举覆盖 active、antioxidant、barrier_support、chelator、emollient、emulsifier、exfoliant、fragrance、humectant、occlusive、preservative、solvent、soothing、surfactant、thickener、uv_filter 等。功能列表至少一项；未知功能直接写 `unknown`，并在 `unknowns` 里说明缺什么。

### 4.3 `product_formula`

产品配方记录通过 `product_id` 指向现有 `data/products.json` 对象，不复制、不重写商品主数据。主要字段：

- `product_id` / `product_name` / `category` / `market` / `version_label`；
- `ingredient_list`：`status` 为 `complete | partial | absent | unknown`，`items` 按 `order` 记录，每项含名称、INCI、可选成分引用、角色、浓度线索、证据类型和来源；
- `core_actives`：核心活性、排序线索、浓度状态、证据类型/等级、来源和 claim 引用；
- `formula_structure`：`described | partial | unknown | not_applicable`；
- `claims`：宣称文本、类型、证据类型/等级、来源、支持状态；
- `version_context` 与 `version_differences`：市场、版本标签、配方修订、日期、已知差异；条目 `status` 为 `known | unknown | conflicted`，整体 `status` 为 `none_known | documented | unknown | conflicted`。`status=conflicted` 的条目必须有至少两个不同的 `src-` 引用，且整体 `status` 必须为 `conflicted`；
- `provenance`：来源、证据类型、证据等级、适用边界、不确定性；
- `unknowns`、`conflicts`：显式缺失与冲突；每个记录都带这两个数组，可以为空。

浓度只允许表达为 `declared_percent`、`declared_range`、`order_only`、`not_disclosed` 或 `unknown`；`order_only` 不等于浓度百分比，不能据此升级功效结论。

### 4.4 `evaluation`

评价记录引用一个 `product_formula`，使用 `formulation.rubric.v1`，必须包含全部六个维度。每个维度包含：

- `value`：rubric 中该维度的机器枚举；
- `rubric_ref`：`formulation.rubric.v1#<dimension>`；
- `evidence_refs`：可解析的来源/配方/成分/产品/仓库产物/rubric 引用；
- `evidence_types`：四类证据类型；
- `rationale`：非空理由；
- `uncertainty`：等级与说明；
- `unknown_reason`：仅 `value=unknown` 时必填；
- `conflict_refs`：`value=conflicted` 时至少两个互不重复、可解析且来自不同来源的引用；重复同一引用或只有单一来源都无效。

评价记录同样只有各维度状态和 `unknowns`/`conflicts`，没有额外的手写总分或记录级状态。

### 4.5 `batch`

批次文件不是知识记录，而是选择清单。A2 批次文件（`batch-v29-a2-populated`）声明：

- `status=complete`、`size_target=12`、12 个 `members`、145 个 `excluded`；
- `selection_rule.categories` 为 `cream/bodylotion/sunscreen`；
- `require_actives=true`、`require_any_evidence=true`、`deterministic_sort=id_asc`；
- 先纳入 7 个 acceptance priority/example id，再按品类 round-robin（cream→bodylotion→sunscreen，品类内 id 升序）填满 12 席，最后成员按 product_id 升序排列；
- `complete` 只表示确定性成员满额，不表示知识完整；
- 每个纳入和排除对象都有理由；候选池没有被静默放宽。

A2 的可复现物化器是 `verification/build_formulation_v1_batch.py`；它读取 `data/products.json`，重建四个 JSONL、batch、summary 与预算台账，不执行联网。若未来候选池或规则变化，应新建 batch 版本而不是原地改写本批语义。

## 5. 证据模型：四类证据不可互相冒充

| 证据类型 | 含义 | 使用边界 |
|---|---|---|
| `direct_product` | 对该产品/精确市场版本的产品级证据 | 版本、市场、终点不匹配时不能当作 direct |
| `ingredient_level` | 成分或成分类证据 | 不能直接证明成品配方达到同一效果 |
| `mechanistic_inference` | 机制/配方结构推断 | 不能单独把 claim 提升到 strong/moderate |
| `unsupported` | 无可用来源、无适用终点或被否定 | 必须保持 unsupported，不能为了产出改写成 unknown 或正面值 |

证据等级：`strong | moderate | limited | weak | none | conflicted | unknown`。

一致性规则（validator 强制执行；全部直接作用于显式字段，不做记录级 rollup）：

- `evidence_grade` 不是 `none`/`unknown` 时，`provenance.source_refs` 至少一条、`evidence_types` 至少一项；
- `strong`/`moderate` 必须至少包含 `direct_product` 或 `ingredient_level`，不能只靠 `mechanistic_inference`/`unsupported`；
- 存在任意 open conflict 时，`provenance.evidence_grade` 必须为 `conflicted`；反之 `evidence_grade=conflicted` 必须有 open conflict；
- 记录内出现 `partial`/`absent`/`not_checked`/`unknown` 等未闭合字段状态时，该记录（若有 `unknowns` 数组）必须至少写一条 unknown，说明缺什么；
- 记录内出现 `conflicted` 字段状态时，该记录（若有 `conflicts` 数组）必须至少写一条 open conflict，不得静默选边；
- `version_differences` 任一条目 `status=conflicted` 时必须有两个不同的 `src-` 引用，且整体 `version_differences.status=conflicted`；
- 评价的 `value=unknown` 必须写 `unknown_reason`；`value=conflicted` 必须有至少两个不同来源的 `conflict_refs`。

这些规则都读取具体字段，不要求作者压缩成 `known`/`partial`/`unknown`/`conflicted` 的记录级判断。记录可以同时保留已闭合与未闭合的字段，这是正常状态。

## 6. 六维 rubric

`formulation.rubric.v1` 固定六个相互独立的维度：

1. `claim_evidence_strength` — 宣称功效证据强度；
2. `irritation_allergy_barrier_risk` — 刺激/致敏/屏障风险；
3. `skin_type_scenario_fit` — 肤质与使用场景适配；
4. `layering_conflict_use_constraints` — 叠加使用/成分冲突/使用约束；
5. `label_filing_version_formula_trust` — 标签、备案/版本与配方可信度；
6. `practicality_cost_burden` — 实用性/成本或使用负担。

每个维度在 rubric 中都有机器枚举、中文标签、逐值 criteria、`evidence_refs_rule`、`rationale_rule`、`unknown_rule` 和 `conflict_rule`。例如：

- 证据强度：`strong | moderate | limited | weak | unsupported | unknown | conflicted`
- 风险：`low_risk | moderate_risk | high_risk | unknown | conflicted`
- 适配：`good_fit | conditional_fit | poor_fit | unknown | conflicted`
- 叠加约束：`no_major_constraint | some_constraints | high_constraint | unknown | conflicted`
- 标签/版本可信度：`verified | partially_verified | unverified | conflicted | unknown`
- 实用性：`low_burden | moderate_burden | high_burden | not_applicable | unknown | conflicted`

**禁止黑盒单一分数。** 如出现综合结论，只允许 `weighted_qualitative` 的定性 stance，必须公开全部六维权重且总和为 1.0；`synthesis` 对象明确禁止 `score` 字段。未知或冲突维度不得被权重平均吞掉；存在未知或冲突维度时，stance 必须保持诚实（通常为 `unknown`、`mixed` 或 `caution`）。rubric 的 `status_policy` 明确声明手动记录级状态被禁止、coverage 非权威。

## 7. validator 计算的 coverage 摘要

coverage 不是 schema 中的作者字段，而是 `validate_formulation_v1.py` 的输出：

- 版本：`formulation.coverage.v1`；`authoritative: false`；
- 数据来源：schema 顶层 `x-coverage` 声明 `status_keys` 与四个互斥词表（`closed_values`、`open_values`、`unknown_values`、`conflicted_values`）；
- 算法：validator 泛型遍历记录，遇到 `status`/`concentration_status`/`url_status` 或 rubric 维度的 `value` 时分类；不按具体字段名逐个写分支；
- rubric 维度只使用通用规则：`unknown`/`conflicted` 保持未闭合，其他已评估值算 closed；新增维度取值无需逐字段改 validator；
- 每条记录得到 `closed | partial | unknown | conflicted | no_status` 之一：有 conflicted 优先，其次 unknown-only，其次 open/unknown/未知条目，最后 closed；无显式状态且无 unknown 条目则为 `no_status`；
- 输出同时给出各数据集的记录状态计数、状态观测计数、每条记录明细和整体 `closed_ratio`。

**诚实性要求：** coverage 只统计显式写出的状态，不证明记录完整；大多数记录很可能仍是 `partial`/`unknown`/`conflicted`，这是允许且应被报告的结果。不得把 `closed_ratio` 当作事实置信度，不得用它替代 `unknowns`、`conflicts` 或逐维度 unknown。`--json` 输出包含完整 coverage；普通输出只打印一行非权威摘要。

## 8. 与现有模型/构建的兼容与迁移

- `data/products.json` 保持唯一商品主数据；配方层只通过 `product_id` 引用，不新增、不删除、不改写商品字段。
- A3 以 additive 方式接入 `src/build.py` / `src/verify.py`：存在 `data/formulation/` 时生成独立的 `dist/formulation/index.html` 与 `dist/data/formulation-index.json`，并在 `dist/index.html` 与 `dist/about/index.html` 导航中注入配方页入口；配方页链向每个已评价对象的 `../p/<id>/index.html` 详情页。数据层缺失时旧站点构建与校验仍可正常完成。该接入不改写权威商品数据，也不改变既有详情页输出或页面路径。
- 现有 v25–v28 冻结 artifacts 和 purchase-chain admission 不受影响；本数据层不包含购买链 gate，也不做 v28 ecommerce probe/SkinCeuticals rescue。
- **从更早的 v29 草案迁移**：若任何草案记录带有手写记录级 knowledge status 字段，直接删除该字段即可；字段不属于 v1 契约，schema 会以 `schema.invalid` 拒绝。A1 初始状态为空，A2 记录均为本契约原生记录，没有早先草案字段需要迁移。
- **消费方迁移**：需要“整体闭合度”时读取 validator 的 coverage 输出，不要回写数据文件、不要把它变成新的作者字段、不要当作批准/拒绝门槛。需要事实结论时读取具体字段的 `status`/`value` 和 `unknowns`/`conflicts`。
- 新字段或语义变化必须新建 `schema-v2.json` / `rubric-v2.json` 和对应文件，不原地改写 v1 语义。v1 的记录可以按字段新增做兼容迁移，但 validator 只保证 v1 契约。
- 若未来需要把 v1 记录映射到站点视图，应使用 `src/guide_builder/formulation.py` 的派生层，不回写 `products.json`；派生索引只输出公开字段，不输出内部来源路径或逐条 rationale。
- A2 追加记录时保持 meta 的 `schema_version`/`dataset_version` 不变，只更新 `population_status` 和 `updated_at`。
- 空 JSONL 不是“无数据”结论；它只是 A1 未填充。不得把空结果写成产品不存在或配方不存在。

## 9. 验证命令与预期

```bash
python3 verification/validate_formulation_v1.py
python3 verification/test_formulation_v1.py
python3 src/verify.py
```

前两条为 A1 的 schema/validator/coverage 门；第三条用于确认未破坏现有站点校验。若本地没有 `dist/`，先运行实际构建命令：

```bash
python3 src/build.py
python3 src/verify.py
```

validator 的退出码：0 = 通过，1 = 失败。`--json` 输出机器可读的 counts、batch 状态、coverage 和 errors；`--data-dir` 可指向 fixtures 目录做定向验证。

`verification/fixtures/formulation-v1/negative-cases-v1.json` 中每个 case 都是对一个 positive fixture 的确定性变异，测试要求其失败并出现预期错误码。负 fixtures 覆盖：缺字段、错误枚举、手写记录级状态被拒绝、来源引用断裂、产品/配方引用断裂、证据等级/类型不一致、版本差异缺失、未闭合状态缺少显式 unknown、conflicted 状态缺少 open conflict、证据等级与 open conflict 不一致、冲突引用重复或只有单一来源、rubric 维度缺失/错值、权重不闭合、batch 数量/排序/类别覆盖/重复成员等。positive fixtures 含一条 section 状态全部闭合的对照记录，以及故意保持 partial/unknown/conflicted 的记录，使 coverage 能诚实显示多数记录并非 closed。

## 10. A1/A2 的明确限制

- A1 不联网；A2 仅使用 4 个外部单位（`cr-curel`：1 次搜索 + 2 个 Kao 中国页面；`cr-cerave-c`：1 次搜索，仅电商/社区/品牌介绍片段），另 1 次本地 doc 为 0 单位；未登录、未绕反爬、ecommerce/community=0。
- A2 不声称完整批次 INCI：11 个对象只有部分/关键成分线索，`ss-allie` 的配方身份保持 unknown；所有浓度/排序结论停在 `not_disclosed` 或 `unknown`。
- 不把成分表存在等同于功效；`direct_product`、`ingredient_level`、`mechanistic_inference`、`unsupported` 分开。
- 不新增 studio check、不恢复人工逐项审核、不做默认独立 audit。
- A2 不改 `src/build.py`/`src/verify.py` 的渲染路径；A3 只做 additive 派生与校验，不改变 A2 数据语义。

## 11. A2 首批批次与报告

A2 的确定结果与机器可读摘要：

| 项目 | 值 |
|---|---|
| batch | `batch-v29-a2-populated`，`status=complete`，12/12 成员，145 条排除 |
| 对象品类 | cream 6、bodylotion 4、sunscreen 2 |
| 记录 | sources 26、ingredients 18、product_formulas 12、evaluations 12 |
| attempted / evaluated | 12 / 12 |
| 有条目成分线索的对象 | 11/12（`ss-allie` 为 unknown） |
| 至少一个 unknown 维度的对象 | 10/12 |
| open conflict 对象 | 1/12（`cr-curel` 的 8% 伪神经酰胺/版本匹配） |
| 维度值 | known 49、unknown 22、conflicted 1 |
| 外部单位 | total 4、search 2、brand/public HTTP 2、ecommerce 0、community 0；本地 doc 0；单对象 max 3 |

- 中文报告：`docs/formulation-batch-v1-report.md`
- 机器摘要：`verification/v29-a2-batch-summary.json`
- 外部预算：`verification/v29-a2-external-budget.json`
- 复现命令：`python3 verification/build_formulation_v1_batch.py`
- 校验命令：`python3 verification/validate_formulation_v1.py`、`python3 verification/test_formulation_v1.py`、`python3 src/verify.py`（如无 `dist/`，先运行 `python3 src/build.py`）。

A2 只做数据与评价层；站点渲染、导航与最终整合由 A3 以 additive 方式完成，详见第 12 节。

## 12. A3 站点/构建接入（additive）

A3 没有改写 A2 的数据或证据语义，只在现有构建/校验链上增加一个公开派生视图：

| 位置 | 作用 |
|---|---|
| `src/guide_builder/formulation.py` | 读取 schema/rubric/batch/四个 JSONL，轻量校验版本、六维、批次成员与引用完整性，生成确定性公开索引并渲染配方页 |
| `src/build.py` | 生成 `dist/data/formulation-index.json` 与 `dist/formulation/index.html`；仅在该层存在时向首页与说明页导航注入配方页入口；`dist/data/meta.json` 记录配方索引摘要 |
| `src/verify.py` | 重新派生索引并与构建产物逐对象比对；检查配方页存在性、对象链接、版本/维度/证据类型/不确定性 token 与首页/说明页入口 |
| `docs/site.md` / `README.md` | 说明新页面、产物路径与校验范围 |

行为约定：

- 派生页只输出公开字段（商品名/品类/市场/版本标签、成分状态与具名线索数、核心活性名称、配方结构状态、六维值、逐维证据类型与不确定性、定性 stance 与公开权重）。不输出 `src-` 引用、内部文件路径或英文逐条 rationale；这些留在数据层供本地核查。
- 未知与冲突维度仍逐条显示，并统计到页面顶部；综合定性只是公开权重的定性汇总，不生成单一分数。
- `data/formulation/` 不存在时（例如旧 checkout 或未携带该层的装配副本），构建跳过配方页与导航入口，`src/verify.py` 也跳过相应检查；既有首页/详情页/目录索引行为不变。
- 导航入口在构建期注入 `dist/index.html` 与 `dist/about/index.html`，不改动 `src/guide_builder/templates.py`，以免扰动已冻结的模板契约。
- `python3 verification/validate_formulation_v1.py` 与 `python3 verification/test_formulation_v1.py` 仍是数据契约门；`python3 src/build.py` 与 `python3 src/verify.py` 是站点门。验证目录属于内部校验材料，公开装配副本不包含它。
