# v29 配方学习与多标准评价 — 最终报告（A3）

范围：v29 A3 replacement render/build integration and final report。本文覆盖 acceptance criterion 3，并记录实际运行结果。
数据事实仍以 A2 合并产物为准；A3 未改写任何 A2 证据或批次语义，也未新增 live 外部调用。

## 1. 批次与扩库结果

| 指标 | 实际值 |
|---|---|
| 候选池 | 157 个现有库内对象（`cream` / `bodylotion` / `sunscreen`，有 actives 且 cites 或 official 非空） |
| 批次成员 / 排除 | 12 / 145，排除项均有显式理由 |
| 有六维评价的对象 | 12 / 12 |
| 至少有一个具名成分条目的对象 | **11 / 12** |
| `ss-allie` | 无具名 INCI、无确认 SPF/PFA 或 pack/文号，保持 `unknown`（honest no-op 子结果） |
| 配方记录 / 评价记录 | 12 / 12 |
| 成分记录 / 来源记录 | 18 / 26 |
| 成分条目总数 | 31 条具名线索（12 + 12 + 18 + 26 = 68 条配方层记录） |
| 构建时从权威数据读取的目录总数 | 520（动态 `len(products)`，未在 `src/` 写死） |

## 2. unknown / conflicted 与覆盖度

- 至少一个 `unknown` 维度的对象：**10 / 12**。
- 存在开放冲突的对象：**1 / 12**（`cr-curel`，伪神经酰胺 8% 与当前国行版本标签不闭合）。
- 维度值（12 × 6 = **72** 个）：`known=49`、`unknown=22`、`conflicted=1`。
- 无 unknown 维度的两个对象：`bl-chanel-no5-bodycreme`、`ss-mentholatum`。

validator 计算的**非权威覆盖度**（`coverage.authoritative=false`，仅作报告辅助，不代表结论或评分）：

- records：`closed=19`、`partial=46`、`unknown=1`、`conflicted=2`、`no_status=0`；
- observations：`closed=137`、`open=31`、`unknown=35`、`conflicted=3`；
- 0 个作者手写或渲染的记录级 `knowledge_status`；作者只写字段级 status、`unknowns` 与 `conflicts`（plan/6187、AD-56）。

`cr-curel` 的冲突在 formula、version differences 和 `label_filing_version_formula_trust` 评价维度中保持 open；页面显示三个不同来源标题，不做平均或选边。`ss-allie` 的配方身份、多个维度与实用性保持 unknown；`cr-aestura`、`cr-cerave-c`、`ss-allie` 的标签/备案信任度为 `unverified`，页面不显示 `direct_product`。

## 3. 实际外部单位（按类别）

`t137` 零新增 live 调用；以下为 `t136` 已记录并复用的累计预算：

| 类别 | 单位 | 明细 |
|---|---|---|
| search | **2** | `cr-curel` request `f1345cbfbd4f43f7a250edab68579794`；`cr-cerave-c` request `2b3155963f464fc9875a77476d43f1f2` |
| brand / regulator / public HTTP | **2** | `cr-curel` 的花王中国 `crl_facecream_00/` 与 `crl_facecream_01/` 产品页 |
| academic | 0 | 只使用库内已捕获的 DOI/登记线索 |
| ecommerce | 0 | 未以电商页作为配方事实 |
| community | 0 | 未以社区内容作为配方事实 |
| zero-unit action | 0 | `anysearch_cli.py doc` 本地文档查询 |
| **total** | **4 / 30**（hard cap 45） | `per_object_max=3`；`cr-curel: 3`、`cr-cerave-c: 1` |

空/无结果没有被写成不存在或下架；ecommerce/community 仍为 0。

## 4. 主要配方与方法学习

1. **现有库能启动，但不足以给出完整配方。** 12 个对象都能从库内 actives/cites/official 得到可追溯线索，11 个能建立具名成分条目；但没有对象拥有可直接引用的完整 batch INCI，浓度/排序基本停在 `not_disclosed` / `unknown`。
2. **证据类型必须严格分开。** `claim_evidence_strength` 含 `direct_product` 的对象共 **7** 个：`cr-atopalm-mle`、`cr-cetaphil-ml`、`cr-curel`、`cr-lrp-lipikar-apm`、`cr-neutrogena-hbwg`、`cr-winona2`、`ss-mentholatum`。任意 provenance 或非 claim 维度含 `direct_product` 的对象共 **9** 个（以上 7 个另加 `bl-biaoting-vit-e`、`bl-chanel-no5-bodycreme`）。任意位置都没有 `direct_product` 的只有 **3** 个：`cr-aestura`、`cr-cerave-c`、`ss-allie`；页面不为它们显示“产品直接证据”。
3. **开放冲突值得保留。** 2014 Seghers 研究写 8% 伪神经酰胺，当前中国页面/标签未写 8%，也无证据证明当前国行版本与试验版本一致；冲突在数据与页面都保持可见。
4. **版本/地区差异比配方本身更常见。** Neutrogena 试验版本与现行版本、CeraVe/Atopalm/Aestura 跨境版本、Lipikar 试验配方匹配、Chanel 香精复配都属“有线索但未闭合”。
5. **INCI 身份必须精确。** `ss-mentholatum` 使用 `二乙基己基丁酰胺基三嗪酮` = Diethylhexyl Butamido Triazone（DBT / Iscotrizinol / Uvasorb HEB），不是 Ethylhexyl Triazone（EHT / Uvinul T 150）；页面只出现正确分子名。
6. **可复用成分层开始形成。** 18 条成分记录覆盖甘油、矿脂、生育酚、三种神经酰胺、胆固醇、HA、烟酰胺、假神经酰胺、蓝桉叶、乳木果油、Aqua Posae Filiformis、四种防晒剂与香精；每条都带来源、边界、证据等级和显式浓度 unknown。

## 5. A3 站点/构建接入

新增或修改的 additive 文件：

- `src/guide_builder/formulation.py`：读取 `data/formulation/` 的 batch、rubric、sources、ingredients、product formulas 与 evaluations；校验版本、六维、批次成员、证据类型、不确定性等级、冲突来源和权重总和 1.0；生成公开索引与独立配方页；fail-closed 拦截 JSONL 作者记录级 `knowledge_status` 与 evaluation/synthesis 的 scalar `score`。
- `src/build.py`：写入 `dist/data/formulation-index.json`、`dist/formulation/index.html`；仅在该层存在时向首页/说明页导航注入配方页入口；`dist/data/meta.json` 记录配方索引摘要。**不注入详情页**，`dist/p/<id>/index.html` 保持原样。
- `src/verify.py`：重新派生索引并逐对象比对；检查配方页对象链接、首页/说明页入口、证据类型图例、不确定性标签、空证据维度的“无适用证据”，以及无 `direct_product` 来源的对象不出现产品直接证据标签；formulation 加载/派生失败时 fail-closed，不落入误导性的 skipped 分支。
- `verification/test_formulation_integration_v1.py`：13 个离线集成测试，覆盖动态批次一致性、证据类型图例与不确定性派生/渲染、权重总和 100%、定性 stance、无 `knowledge_status`/score、Curel 冲突来源、Mentholatum INCI 身份、Aestura/CeraVe/Allie 零 `direct_product`、JSONL/evaluation/synthesis 注入 fail-closed、缺失 `data/formulation` 返回 `None`。
- `docs/site.md`、`README.md`、`docs/formulation-data-v1.md`：说明新页面、产物路径、行为边界与校验范围。
- `data/formulation/README.md`：5 行公开装配链接调整（因 `deploy/` 不打包内部 `verification/`）；7 个结构化 JSON/JSONL 数据集文件未改动。
- `deploy/assemble.sh` / `deploy/validate-local-repo.py`：本地公开装配副本携带配方数据层与新增源码/文档，并校验配方构建产物。

站点行为：`data/formulation/` 存在时生成独立配方页与索引；缺失时旧站点仍可构建/校验，配方入口不注入。`src/guide_builder/templates.py` 未改动（已冻结的 v25 guard 依赖），导航入口由构建期注入。

本地检查方式：

```bash
python3 src/build.py
python3 src/verify.py
python3 verification/test_formulation_integration_v1.py
# 浏览器打开 dist/formulation/index.html
```

## 6. 实际验证与构建结果

以下命令均在 `work/t137`（分支 `backlot/skincare-2/t137`）根目录逐条实际运行：

| 命令 | 结果 |
|---|---|
| `python3 verification/validate_formulation_v1.py` | **PASS**；ingredients=18、product_formulas=12、evaluations=12、sources=26；batch complete 12/12；coverage records closed=19 partial=46 unknown=1 conflicted=2 no_status=0；observations closed=137 open=31 unknown=35 conflicted=3；errors=0；coverage 为非权威统计（`coverage.authoritative=false`），无记录级 `knowledge_status` |
| `python3 verification/test_formulation_v1.py` | **OK**；33 tests |
| `python3 verification/test_formulation_integration_v1.py` | **OK**；13 tests |
| `python3 src/build.py` | **exit 0**；520 个条目页 + 首页 + 说明页 + 配方页 12 个对象（未知对象 10、冲突对象 1）；轻量索引 605399 B（压缩 66.33%） |
| `python3 src/verify.py` | **PASS**；products=520、detail_pages=520、index=1、about=1、compression=66.33%、forbidden_hits=0；formulation objects=12、bytes=33244、sha256=07aa891d4ad3… |
| `bash deploy/assemble.sh` | **PASS**；装配仓库 520 条数据 + 公开源码 + 文档；配方页 12 个对象；内部 verify 通过 |
| `python3 deploy/validate-local-repo.py` | **PASS**；`build.formulation objects=12`、`public.no_internal_jargon hits=0`、failures=0 |
| `git diff --check` | **exit 0** |

继承的 stage 基线失败（不是本地命令，也不是 A3 缺陷）：`v25-results`（AD-42，`checks/6449-v25-results.log`）与 `v28-prereg`（v28 post-live 产物已存在，`checks/6449-v28-prereg.log`）；未编辑相关冻结产物。

## 7. A2 数据一致性与延后项

复核结果：批次成员、12 条配方、12 条评价、18 条成分、26 条来源、11/12 具名成分、10/12 unknown 对象、1/12 冲突对象、22 个 unknown 维度值、1 个 conflicted 维度值与 4 个外部单位均与 A2 summary/budget 一致。**未发现需要改写的 A2 数据不一致**；`data/formulation/` 下 7 个结构化 JSON/JSONL 文件完全未改动，`data/formulation/README.md` 仅有上述 5 行公开装配链接调整。

非阻塞 A2 残留（deferred to batch v2，未改写）：

1. `src-citation-cr-curel-seghers` 的 publisher 写 `Dermatologic Therapy (Heidelb)`，与 *Dermatology and Therapy (Heidelb)* 名称不一致。
2. 未核验对象 `cr-cerave-c` 与 `cr-aestura` 的 `applicability.scope` 仍保留 `product_specific`。
3. `docs/formulation-batch-v1-report.md` §5.2 的 `cr-cerave-c` 条目未重复标注 `unverified`。
4. AD-57 已列为 batch v2 的粒度项：`pf-cr-cerave-c` 的 `脂肪酸类` / `Ceramide NP/AP/EOP` 拆分、`pf-cr-neutrogena-hbwg` 的 `version_differences.items[]` 补充、`src-citation-cr-lrp-lipikar-apm-registry` 拆分。

这些均不改变本批 unknown/conflicted 计数或页面结论；本次没有静默修改 A2 证据语义。

## 8. 规模化路径（batch v2+）

1. **先绑定对象身份与版本。** 每个对象最多 3 个单位；优先官方/监管页面，先确认 pack/文号/revision，再谈浓度。
2. **官方完整 INCI 才进入 complete。** 非特殊化妆品公开 CN 官方页面经常不披露完整 INCI；拿不到就保持 partial/unknown，电商/社区只作线索。
3. **继续扩充可复用成分层。** 优先补同一成分在不同成品中的浓度/版本差异，保持成分级证据与成品级证据分开。
4. **复用确定性物化器与派生层。** `verification/build_formulation_v1_batch.py` 负责数据层批次；`src/guide_builder/formulation.py` 负责站点派生；两者都不写回商品主数据。
5. **保持轻验证。** validator、tests、build、verify 作为门；coverage 只用于报告，不是事实裁决或人工复核替代。
6. **诚实扩展。** 只有电商 lead 或版本未确认的对象继续标 unknown/unverified，不以批次数量目标升格结论。

## Decisions / Discoveries for siblings

- 站点只消费公开派生字段；`src-` 引用、内部路径和英文逐条 rationale 留在 `data/formulation`，不进入 `dist`。
- 配方页/索引是 additive：没有 `data/formulation/` 时构建与校验必须继续成功，不要把它做成硬依赖。
- `src/guide_builder/formulation.py` 会校验 rubric 的六维顺序、批次成员引用、证据类型、不确定性等级和权重总和；新增维度或改 rubric 版本时应新建派生契约，不要原地漂移。
- 导航入口在构建期注入 `dist/index.html` 与 `dist/about/index.html`，不改动 `src/guide_builder/templates.py`；该模板属于已冻结的 v25 守卫依赖，直接改它会破坏 v25-prereg 的链哈希。
- 公开装配副本现在携带 `data/formulation` 与配方页；内部验证目录仍不随公开副本分发。
