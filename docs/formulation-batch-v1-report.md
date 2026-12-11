# v29 A2 首批配方扩库与多标准评价报告

## 0. 交付说明（t136）

- 任务：`t136` — v29 A2 replacement first-batch formulation expansion and evaluation。
- 依赖：merged `t134` 的 simplified schema contract；本报告与数据不使用记录级 `knowledge_status`。
- d1 Commit range：`3e45e1a..699adde`（`427212d` feat、`e41be49` test、`fc636cf` docs、`699adde` delivery-summary docs）。
- d2 rework range：`699adde..dc04a48`（f01–f05：来源 provenance/Chanel URL、evidence-type 收窄、无稳定价格对象的 practicality=unknown、Curel 冲突引用与措辞、评价按 id 排序/简体文本/Atopalm 措辞）。
- f06 supplemental range：`dc04a48..09d2661`；把已发生的 `#6215` `cr-cerave-c` AnySearch 搜索作为 1 个 search unit 计入，外部 total=4；零新增 live 调用，本地 `anysearch_cli.py doc` 为 0 单位。
- d4 repair range：`09d2661..HEAD`（t138 阻塞修复：`ss-mentholatum` 的 `二乙基己基丁酰胺基三嗪酮` 纠正为 Diethylhexyl Butamido Triazone，替换错误映射的 Ethylhexyl Triazone；`cr-cerave-c` 移除无产品级依据的 `direct_product` 并把 label/version 维度改为 `unverified`；`cr-aestura`/`cr-cerave-c` 的不稳定价格 band 改为 `unknown`；同步 t138 文字校对。零新增 live 调用，外部仍 total=4）。
- 变更位置：`data/formulation/*`、`verification/build_formulation_v1_batch.py`、`verification/v29-a2-batch-summary.json`、`verification/v29-a2-external-budget.json`、`verification/test_formulation_v1.py`、`docs/formulation-data-v1.md`、本报告。
- 验证：见第 8 节；四条命令均已实际运行。
- 未做：站点渲染/导航接入（A3）、push/PR/Pages、购买链 admission 变更、v25–v28 冻结产物改动。

版本：`formulation.a2-summary.v1` / `formulation.a2-budget.v1`  
日期：2026-12-10  
范围：12 个现有库内对象；不新增产品、不改购买链 admission、不改 v25–v28 冻结产物、不 push/PR/Pages。

## 1. 结果摘要

| 指标 | 结果 |
|---|---|
| attempted（尝试评估） | 12 |
| evaluated（有六维评价记录） | 12 |
| 有条目成分线索的对象 | 11/12 |
| 至少一个 unknown 维度的对象 | 10/12 |
| open conflict 对象 | 1/12（`cr-curel`） |
| 维度值 | known 49、unknown 22、conflicted 1 |
| 记录 | sources 26、ingredients 18、product_formulas 12、evaluations 12 |
| 批次成员/排除 | 12/12 成员、145 条候选排除（均有理由） |
| 外部单位 | 4（search 2、brand/public HTTP 2、ecommerce 0、community 0；另有 1 次本地 doc 0 单位） |

`enriched` 在这里取“至少有一个具名成分条目”的 11/12；`ss-allie` 没有任何 batch-specific INCI 或可确认的 SPF/PFA 披露，因此其配方记录保持 unknown，而不是为了凑数写成正面结论。

## 2. 批次选择规则与对象

候选池为 `data/products.json` 中 `cream`、`bodylotion`、`sunscreen` 且 `actives` 非空、`cites` 或 `official` 非空的现有库内对象（共 157 个）。先纳入 acceptance 指定的 7 个 priority/example id；剩余 5 席按品类 round-robin（cream → bodylotion → sunscreen，品类内 id 升序）取最低剩余 id；最终成员按 `product_id` 升序。该规则与 145 条排除理由都写在 `data/formulation/batch-v1.json`，没有静默放宽。

成员（按 id 升序）：

| # | id | 品类 | 选择理由 |
|---|---|---|---|
| 1 | `bl-biaoting-vit-e` | bodylotion | round-robin 填充；甘油/矿脂/生育酚与备案线索 |
| 2 | `bl-chanel-no5-bodycreme` | bodylotion | round-robin 填充；官方/filing 身份与香精风险 |
| 3 | `cr-aestura` | cream | round-robin 填充；仅品牌临床叙事 |
| 4 | `cr-atopalm-mle` | cream | round-robin 填充；60 人敏感肌研究 |
| 5 | `cr-cerave-c` | bodylotion | priority；神经酰胺屏障脂质定位与邻近人体研究 |
| 6 | `cr-cetaphil-ml` | cream | priority；阿达帕林半脸注册研究、公开结果有限 |
| 7 | `cr-curel` | cream | priority；命名产品开放单臂研究 + 8%/版本冲突 |
| 8 | `cr-lrp-lipikar-apm` | bodylotion | priority；同线 RCT/登记线索 |
| 9 | `cr-neutrogena-hbwg` | cream | priority；组合干预/部位/版本限制 |
| 10 | `cr-winona2` | cream | priority；35 人二代半脸研究 |
| 11 | `ss-allie` | sunscreen | round-robin 填充；无可用配方/标签证据，保持 unknown |
| 12 | `ss-mentholatum` | sunscreen | priority；NIFDC 功效披露与斑贴摘要 |

品类覆盖：cream 6、bodylotion 4、sunscreen 2，满足至少 3 个品类。

## 3. 外部预算

| 类别 | 单位 | 对象 | 结果 |
|---|---|---|---|
| search | 1 | `cr-curel` | 找到营销/电商片段与花王官方页；电商全成分未作为配方来源 |
| search | 1 | `cr-cerave-c` | 仅电商/社区/品牌介绍片段，无官方 CN 全成分页；未作为配方事实（request `2b3155963f464fc9875a77476d43f1f2`） |
| brand/regulator/public HTTP | 2 | `cr-curel` | Kao 中国 40g/70g 页面可达；确认关键成分/定位，但未公布完整 INCI |
| academic | 0 | — | 使用库内已捕获的 DOI/登记线索，未重新抓取论文 |
| local doc | 0 | — | `anysearch_cli.py doc` 本地离线查文档，0 外部单位 |
| ecommerce/community | 0 | — | 未以电商/社区内容作为配方事实 |

上限核对：total 4 ≤ target 30 ≤ hard 45；search 2 ≤ 15；brand/regulator/public HTTP 2 ≤ 20；单对象最大 3（`cr-curel`=3、`cr-cerave-c`=1）；ecommerce/community = 0；本地 doc 0。空/无官方结果不等于不存在；本次没有把空结果写成下架或不存在。

## 4. 学到了什么

1. **现有库足以启动，但不足以给出完整配方。** 12 个对象都能从库内 `actives`、`cites`、`official`、`price` 字段获得至少一条可追溯线索；11/12 能建立具名成分条目。但没有任何对象拥有可直接引用的完整 batch INCI，浓度/排序基本停在 `not_disclosed`/`unknown`，因此“有成分表”没有被写成“功效成立”。
2. **证据路径必须分开。** `cr-curel`、`cr-atopalm-mle`、`cr-lrp-lipikar-apm`、`cr-winona2`、`ss-mentholatum` 有直接产品/监管级线索；`cr-cerave-c` 更接近成分/邻近产品证据；`cr-aestura` 主要是品牌叙事；`ss-allie` 仅剩电商 lead。rubric 的 `claim_evidence_strength` 分别落在 limited/moderate/unknown，而不是统一升格。
3. **一个真实冲突值得保留。** 2014 Seghers 研究把试验产品描述为 8% 伪神经酰胺；当前 Kao 中国页面/标签未写 8%，且没有证据证明当前国行版本与试验版本一致。该冲突在 formula、version_differences 和评价的 label/version 维度三处都保持 open，没有被平均掉。
4. **版本/地区差异比配方本身更常见。** Neutrogena 的 2017 试验版本与台湾现行“NMF 升级”版本不能等同；CeraVe/Atopalm/Aestura 的跨境版本、Lipikar 的试验配方匹配、Chanel 的香精复配都属于“有线索但未闭合”的版本问题。
5. **成本/使用负担可以作为独立维度。** 低价基础身体乳（Biaoting）与高价香氛身体霜（Chanel）有可核价格；Winona2、Aestura、CeraVe 只有粗 band 或跨境/未绑定 pack 的 lead，已改为 unknown，而不是把粗 band 冒充数值价格；所有对象都没有黑盒总分。
6. **可复用知识层开始形成。** 18 条 ingredient 记录覆盖甘油、矿脂、生育酚、三种神经酰胺、胆固醇、HA、烟酰胺、假神经酰胺、蓝桉叶、乳木果油、Aqua Posae Filiformis（透明颤菌发酵产物）、四种防晒剂与香精；每条都带来源、适用边界、证据等级与显式 concentration unknown。

## 5. 冲突与未知

### 5.1 Open conflict（1）

- `cr-curel` / `pseudo_ceramide_concentration_and_version`：
  - 竞争来源：`src-citation-cr-curel-seghers`（2014 开放单臂研究，8% 伪神经酰胺）、`src-library-cr-curel`（当前国行页面/库记录未写 8%）与 `src-kao-cn-curel-facecream`（本次抓取的 Kao 中国页面，同样未写 8%）。
  - 影响：不能把 2014 研究直接当作当前国行配方的产品级证据；评价的 `label_filing_version_formula_trust` 为 `conflicted`，synthesis 为 `caution`。
  - 未解决：国行当前 revision 的精确浓度/版本匹配。

### 5.2 主要 unknown（22 个维度值）

- `ss-allie`：claim、risk、fit、layering、practicality 全部 unknown；label identity 为 `unverified`。原因是没有可确认的 batch INCI、SPF/PFA 披露或 pack/文号；这是本批的 honest no-op 子结果。
- `cr-aestura`：risk、fit、layering、practicality 为 unknown；label 为 `unverified`，因为只有韩国跨境定位，没有确认 CN filing；价格只有跨境 band，也不是可绑定的数值价格。
- `cr-cetaphil-ml`：risk 与 practicality 为 unknown；前者缺 tolerance 结果，后者缺稳定价格/pack。
- `cr-cerave-c`、`cr-lrp-lipikar-apm`、`bl-biaoting-vit-e`：risk unknown（缺产品级 tolerance/patch 证据）；其中 `cr-cerave-c` 的 practicality 也为 unknown（只有未绑定 pack/version 的 ¥60–90 band）。
- `cr-atopalm-mle`：layering 与 practicality unknown（缺共用/频率数据；只有粗 ≈¥300 band 与跨境波动，无数值价格）；`cr-winona2`：risk、layering 与 practicality unknown（小样本不耐受细节、缺共用数据、只有粗 ≈¥1000 band）。
- `cr-neutrogena-hbwg`：risk unknown（当前版本香精/配方未确认）。
- `cr-curel`：risk unknown（当前 revision 缺 tolerance 证据）。

未闭合的共性：完整 INCI、浓度/排序、精确市场版本/文号、区域香精差异、产品级 tolerance。它们都在对应记录的 `unknowns` 中写明，不使用 coverage 摘要替代。

## 6. 多标准评价怎么读

- 每条 evaluation 固定六维：`claim_evidence_strength`、`irritation_allergy_barrier_risk`、`skin_type_scenario_fit`、`layering_conflict_use_constraints`、`label_filing_version_formula_trust`、`practicality_cost_burden`。
- 每维有版本化 value、rubric_ref、evidence_refs/rationale/uncertainty；unknown 带 `unknown_reason`，conflicted 带两个不同来源的 `conflict_refs`。
- synthesis 只在需要时给出 `weighted_qualitative` 的定性 stance；权重固定公开为 0.25/0.20/0.15/0.15/0.15/0.10，不含 scalar score。未知/冲突维度不会被权重平均吞掉。
- `ss-allie` 的 stance 为 `unknown`；`cr-curel` 为 `caution`；其余为 `mixed` 或 `caution`，没有为了好看统一写成 favorable。

## 7. 规模化路径

1. **下一批仍先做对象级身份绑定。** 对每个对象最多 3 个单位，优先官方/监管页面；能拿到完整 INCI 的进入 `ingredient_list.status=complete`，拿不到的保留 partial/unknown。
2. **把“版本绑定”作为独立字段工作。** 先确定 pack/文号/revision，再谈浓度；跨地区版本只作为 version_differences，不混入同一对象的 direct_product 结论。
3. **用现有 builder 扩批。** `verification/build_formulation_v1_batch.py` 已把选择规则、理由、summary 和预算台账确定化；下一批只需扩候选池和新增对象 spec，不改 v1 schema 语义。
4. **保持轻验证。** validator + tests + `src/verify.py` 作为门；coverage 只用于报告，不作为事实裁决或人工复核流程的替代。
5. **优先解决可复用性。** 继续补 ingredient 记录，尤其是同一成分在不同成品中的浓度/版本差异；把“成分级证据”与“成品级证据”保持分开。
6. **诚实扩展。** 如果某对象只有电商 lead 或版本未确认，继续标 unknown/unverified，不因批次数量目标而升格。

## 8. 验证结果（本工作树实际运行）

| 命令 | 结果 |
|---|---|
| `python3 verification/validate_formulation_v1.py` | PASS；ingredients=18、product_formulas=12、evaluations=12、sources=26；batch complete 12/12；coverage records closed=19 partial=46 unknown=1 conflicted=2 no_status=0；errors=0 |
| `python3 verification/test_formulation_v1.py` | OK；33 tests（含 A2 batch 确定性、预算/摘要一致性、Curel 冲突、ss-allie unknown、f01–f06 rework 与 t138 修复断言） |
| `python3 src/build.py` | 生成 dist：520 个条目页 + 首页 + 说明页；轻量索引 605399 B（压缩 66.33%） |
| `python3 src/verify.py` | PASS；products=520、detail_pages=520、index=1、about=1、compression=66.33%、forbidden_hits=0 |

固定命令（与 acceptance 一致）：

```bash
python3 verification/validate_formulation_v1.py
python3 verification/test_formulation_v1.py
python3 src/verify.py
```

如无 `dist/`，先运行构建：

```bash
python3 src/build.py
```

机器可读摘要：`verification/v29-a2-batch-summary.json`；外部预算：`verification/v29-a2-external-budget.json`；确定性物化器：`verification/build_formulation_v1_batch.py`。

## 9. Decisions / Discoveries for siblings

- 批次填充规则是“7 个 priority id + 品类 round-robin + 品类内 id 升序”，最终成员按 `product_id` 升序；后续批次若改规则，应新建 batch 版本，不要原地改写本批语义。
- 外部预算必须按实际已批准的 live 调用记账，包括没有返回官方页的搜索（`#6215`，`cr-cerave-c`，1 个 search unit）；本地 `anysearch_cli.py doc` 是 0 单位。不要因为结果不理想就不记。
- `verification/build_formulation_v1_batch.py` 会重写 `data/formulation/*`、batch、summary 与 budget；运行前确认这是期望的确定性重建。
- 电商/社区页面即使搜索片段给出完整 INCI，也不得作为配方事实；本批只把它们当 lead 或完全忽略。
- 现有库 `actives` 通常不是完整 INCI；`ingredient_list.ordered=false` 是必要的诚实表达，不能把展示顺序当 INCI 顺序。
- 一个 open conflict 会让 validator 强制 formula/evaluation 的 `provenance.evidence_grade=conflicted`；不要为了“好看”把 Curel conflict 改成 resolved。
- coverage 只是报告辅助，不是事实裁决；不要写回数据，也不要当作人工复核替代。
- 本报告同时作为本次交付报告；若后续 A3 做渲染，应从 summary JSON 读取统计，不要在页面里硬编码。
