# v8 src/dist 结构重构设计与迁移映射

状态：**历史设计文档；t21 已按本文实施搬迁**。实施结果与验证证据见 `verification/v8-structure-refactor-report.md` 和 `verification/v8-structure-validation.json`。本文保留 t20 设计时的迁移映射与旧路径说明，仅作历史对照，不作为当前操作命令来源。

计数口径说明：本文残留的 **476** 只是 v8 迁移设计时的历史基线数字；v14 起运行时构建、验证、装配与公开说明使用动态 count contract，不把 476 或任何固定数字当当前产品总数。

依据：`req/v8.md` §C，Plan r8 §C0-C4/§D-t20，Acceptance r8 item 13-16，Binding #873（初始方向）、#890（AD-1 三项结构决策）、#892（producer 审核修订）、#915（v8 dispatch）。

## 0. AD-1 符合性结论

| 项目 | 结论 |
|---|---|
| AD-1 偏离点 | **空集：无偏离** |
| AD-1 硬冲突 | **空集：无硬冲突** |
| 是否需要 producer/user 再确认 | **不需要**；t21 可直接按本设计实施 |
| 是否需要 supersede AD-1 | **不需要** |

AD-1 三项决策的落地点如下：

| AD-1 决策 | 本设计落地点 | 机器验证方式 |
|---|---|---|
| 直接切换新路径，不保留 `site/build.py` / `site/verify.py` operational wrapper | 实施后删除整个 `site/` 操作树；构建/验证入口只有 `src/build.py` 与 `src/verify.py` | live operational stale path 扫描零命中；`test ! -d site`；`python3 src/build.py`、`python3 src/verify.py` PASS |
| 根 `dist/` 是本地与 CI 构建生成产物，不手改、不作为权威输入、默认 gitignore 不入库 | `src/build.py` 输出根 `dist/`；`.gitignore` 忽略 `/dist/`；旧 `site/dist/` 跟踪产物作为生成物删除，不搬迁为源文件；Actions 每次重新构建并上传根 `dist/` | git 状态不出现 `dist/`；装配仓库不含已提交 `dist/`；workflow upload path 为 `dist`；验证 `dist/index.html`、`dist/p/<id>/index.html`、`dist/data/products.json` |
| `data/products.json` 唯一权威；`products.jsonl` 只能脚本生成并机器校验；持续开发工具进 `src/tools` / `src/pipeline` | `site/data/products.json` 字节保留迁到 `data/products.json`；`data/products.jsonl` 保留为**本地/CI 生成副本但不提交**；新增 `src/pipeline/export_products_jsonl.py`；现有 `tools/` 迁入 `src/tools` | 迁移前后 `products.json` 字节哈希一致；生成器输出行数等于权威 JSON 的动态行数且逐对象相等；若 JSONL 存在但不一致则 verify FAIL；`tools/` 操作目录消失 |

## 1. 现状问题（v8 历史设计基线）

当前 integration 工作区的公开站点能力混在 `site/` 与根 `tools/` 中：

- `site/build.py` 读 `site/data/products.json` 或装配仓库根 `data/products.json`，输出 `site/dist/`；studio 与公开仓库实际路径不完全一致。
- `site/verify.py` 也按 `site/dist/` 验证，并在存在讨论包时做额外比较。
- `site/src/app.js`、`site/src/style.css` 只是前端资源，但用户要求的「处理能力」和「持续开发能力」并不只属于前端。
- `tools/check_links.py`、`tools/haina_mcp.py` 是持续核验工具，却在根 `tools/`，不在 `src/`。
- `site/data/products.json` 是当前权威产品数据；根 `data/products.json` 在 integration 工作区尚不存在。当前设计基线字节数 1,551,579，SHA-256 为 `12b4496118b0bfd03492bc1194e4e0d3f5b37e4848391378728192906bf655da`，476 条且 id 唯一。
- `site/dist/` 当前是已跟踪生成产物，含 476 个详情页；根 `dist/` 尚不存在。目标状态下它只应被重建，不应作为源码或权威输入搬迁。
- `data/products.jsonl` 当前只在装配公开仓库时临时生成；没有独立、可复用的生成入口，也没有明确的提交/忽略策略。
- README、docs、workflow、`deploy/assemble.sh`、`deploy/prepare-local-repo.sh`、`deploy/validate-local-repo.py` 仍以 `site/` 和根 `tools/` 为操作路径。

## 2. 目标布局

实施后的公开仓库与 studio/integration 工作区共享同一套公开内容布局。studio 额外的内部目录只留在 studio，不进公开仓库、不进 Pages。

```text
data/                         # 产品数据权威输入源
  products.json               # 唯一权威产品数据；迁移时字节保留
  products.jsonl              # 可选本地/CI 生成副本；gitignore，不提交，不手改

src/                          # 所有持续开发与处理能力
  build.py                    # 静态站构建入口：data + src/web + config → dist
  verify.py                   # 数据/产物一致性验证入口
  config.json                 # 站名、repoName、basePath、用户可见配置
  web/                        # 前端源码
    app.js
    style.css
  tools/                      # 可持续维护/核验工具
    README.md
    check_links.py
    haina_mcp.py
    smoke/                    # 已脱敏的策展冒烟样例，不是 raw evidence
  pipeline/                   # 数据处理、购买链/证据更新的长期入口
    README.md                 # 边界、输入输出、禁入规则、后续入口约定
    export_products_jsonl.py  # 权威 JSON → JSONL 的确定性生成/校验入口

dist/                         # 构建生成的 Pages/可公开结果；gitignore，不提交，不手改
  index.html
  assets/
    app.js
    style.css
  data/
    products.json             # 从 data/products.json 复制，供前端 fetch
    meta.json
  p/<id>/index.html           # 每个产品一个详情页

docs/                         # 人类流程文档
  site.md                     # 由 site/README.md 改写迁移而来
  update-flow.md
  publish-runbook.md
  site-name.md
  restructure-v8-design.md    # 本文，作为历史迁移设计允许保留旧路径映射

.github/workflows/pages.yml   # 从 src 构建，上传根 dist 到 Pages
README.md                     # 先讲持续开发/数据处理/构建/发布，再讲静态站
```

studio/integration 额外保留但不装配进公开仓库：

```text
verification/                 # 内部核验证据、研究报告、validation；不进公开仓库/Pages
deploy/                       # 装配公开仓库脚本与装配产物；脚本留在 studio
review/                       # 原始讨论包审阅 notes；内部
skincare-discussion-pack-2026-11-24/  # 原始讨论包；只读、内部、不公开
```

### `src/pipeline/` 的边界

`t21` 初始只落地两个真实文件：`README.md` 与 `export_products_jsonl.py`。不为了凑目录创建空壳脚本。`src/pipeline/README.md` 必须写明：

1. 权威输入永远是 `data/products.json`；任何数据更新必须产生可审阅 diff 与机器摘要。
2. 购买链/证据更新入口若需要落地，放在 `src/pipeline/`（建议命名为 `apply_product_update_plan.py` 或按任务拆成明确脚本），默认 dry-run，只有显式 `--write` 才写权威数据。
3. 内部 raw evidence 只读自 `verification/`；pipeline 可以引用证据 id/文件路径做审计，但不得把 raw evidence 复制进 `dist/` 或公开仓库。
4. 现有 `verification/apply_link_updates.py` 等脚本是历史一次性证据处理脚本，不作为持续 operational API；后续需要复用时，应抽取通用逻辑到 `src/pipeline/`，而不是把历史脚本原样公开。

未来购买链/证据更新入口的最低合同（供 t25 或首个合格更新任务实现）：

- 建议入口：`python3 src/pipeline/apply_product_update_plan.py --plan verification/<plan>.json`；默认 dry-run，只有显式 `--write` 才写 `data/products.json`。
- plan 必须机器可读，逐条包含产品 id、字段路径、操作、值、证据文件/evidence id、UTC 时间戳与 director 认可状态；购买链 URL 必须能在 raw evidence 中逐字找到完全相同字符串。
- 入口必须验证权威数据为非空数组、id 唯一、非目标产品无无关变化，输出机器摘要到 `verification/`；证据不足或 plan 非空但未获认可时 strict no-op。
- 该入口只引用内部 evidence 做审计，不把 raw evidence 复制到公开仓库或 `dist/`。

## 3. 发布仓库与 studio/integration 映射

| 公开仓库路径 | studio/integration 路径 | 关系与边界 |
|---|---|---|
| `data/products.json` | `data/products.json` | 同一路径、同一权威输入；装配时字节一致复制；迁移本身不得改变字节 |
| `data/products.jsonl` | `data/products.jsonl` | 同为生成副本；两边都不提交、都 gitignore；需要时由 `src/pipeline/export_products_jsonl.py` 生成 |
| `src/**` | `src/**` | 同一路径装配已跟踪公开源文件；包含构建、验证、前端、tools、pipeline |
| `docs/**` | `docs/**` | 同一路径装配公开流程文档；本文作为历史设计文档可含旧路径，但必须列入 stale scan allowlist |
| `dist/**` | `dist/**` | 两边都只由构建生成；不提交、不装配为源文件；CI 上传到 Pages |
| `.github/workflows/pages.yml` | 同左 | 同一路径装配；workflow 只认 `src` 与 `dist` |
| `README.md` | `README.md` | 同一路径装配；重写后目录说明必须与真实布局一致 |
| 无 | `verification/**` | studio 内部核验证据/报告，不进公开仓库 |
| 无 | `deploy/**` | studio 内部装配机制，不作为公开仓库内容；其输出 `deploy/care-evidence/` 才是公开仓库工作副本 |
| 无 | `review/**`、讨论包 | 内部只读材料，不进公开仓库 |

关键变化是：公开仓库与 integration 不再使用「根 `data/` 只在装配后出现」这种双重心智模型。迁移后两边都以根 `data/products.json`、根 `src/`、根 `dist/` 为操作路径；studio 只是多了内部目录。

## 4. 迁移映射与废弃表

| 现有路径 | 目标路径 | 处理 | 说明 |
|---|---|---|---|
| `site/build.py` | `src/build.py` | **迁移并改写** | 路径常量改为根 `data/`、根 `dist/`、`src/web/`；删除 `--refresh-data` 从讨论包拷贝的构建语义；构建不再隐式改权威数据 |
| `site/verify.py` | `src/verify.py` | **迁移并改写** | 验证根 `dist/` 与根 `data/products.json`；不再比较讨论包；若 `data/products.jsonl` 存在，验证其与 JSON 逐对象一致 |
| `site/config.json` | `src/config.json` | **字节保留迁移** | 功能配置不变；文案线后续只改用户可见配置字段 |
| `site/src/app.js` | `src/web/app.js` | **迁移并小幅改写** | 交互逻辑不变；本地服务器错误提示从 `site/dist` 改为 `dist` |
| `site/src/style.css` | `src/web/style.css` | **字节保留迁移** | 样式无路径依赖 |
| `site/data/products.json` | `data/products.json` | **字节保留迁移** | 用 `git mv` 或等价方式迁移；迁移前后 SHA-256 必须一致；不改任何产品字段 |
| `site/dist/**` | `dist/**` | **不作为源码搬迁** | 旧生成产物从 git 中删除；实施后由 `python3 src/build.py` 重建根 `dist/`；`dist/` gitignore，不提交 |
| `site/README.md` | `docs/site.md` | **改写迁移** | 保留静态站说明、交互与限制，改掉全部 `site/` 操作路径；不再是第二份 README |
| `tools/check_links.py` | `src/tools/check_links.py` | **迁移** | 保持 CLI 能力；文档命令改为 `python3 src/tools/check_links.py`；可顺带让输出目录自动创建（实现细节） |
| `tools/haina_mcp.py` | `src/tools/haina_mcp.py` | **迁移** | 保持密钥只从环境/.env 进程内读取；文档命令改新路径 |
| `tools/README.md` | `src/tools/README.md` | **迁移并改写** | 全部命令、输入示例、`smoke/` 路径改到 `src/tools/` |
| `tools/smoke/**` | `src/tools/smoke/**` | **迁移** | 这些是已脱敏策展冒烟样例，可公开；不得混入新的内部 raw evidence |
| 根 `tools/` | 无 | **废弃删除** | 所有持续维护工具集中在 `src/tools/`；不保留 operational wrapper |
| 根 `site/` | 无 | **废弃删除** | 直接切换，不保留 `site/build.py` / `site/verify.py` wrapper；旧路径只在历史迁移文档/机器计划中允许出现 |
| `verification/**` | `verification/**` | **保留在 studio 内部** | 历史研究和审计证据不批量迁移、不进公开仓库；通用能力未来抽取到 `src/pipeline/` |
| `deploy/**` | `deploy/**` | **保留在 studio 内部但改写** | 装配脚本使用新路径；不进入公开仓库内容本身 |
| 讨论包、`.env`、内部 evidence | 无公开路径 | **继续禁入** | 不进 `dist/`、不进公开仓库、不进 Pages |

## 5. `products.jsonl` 生成与提交策略

这是 t20 在 AD-1 授权范围内作出的明确选择：

| 项 | 策略 |
|---|---|
| 是否保留 JSONL | **保留**，作为 `check_links.py` 等逐行工具的稳定输入接口 |
| 是否权威 | **否**；`data/products.json` 是唯一权威输入 |
| 是否提交到 integration | **否** |
| 是否提交到公开仓库 | **否** |
| 是否 gitignore | **是**：`/data/products.jsonl` |
| 生成入口 | `python3 src/pipeline/export_products_jsonl.py` |
| 校验入口 | `python3 src/pipeline/export_products_jsonl.py --check`；`python3 src/verify.py` 也必须在 JSONL 存在时做一致性检查 |
| 行格式 | 每行一个 JSON object，顺序与 `data/products.json` 数组一致；`ensure_ascii=False`；每行以 `\n` 结束；不写额外 metadata |
| 一致性语义 | 行数等于 `products.json` 的动态行数；逐行可解析；第 N 行解析对象与 `products.json` 第 N 个对象相等；id 不缺失、不重复 |
| 过期/手改处理 | JSONL 存在但缺失、行数不符、对象不等或不可解析时，`--check` / verify FAIL；修复方式是重新生成，不手改 |

选择「不提交」的理由：JSONL 是派生副本，提交会产生双写、合并噪声和 stale 风险；不提交更符合「`products.json` 唯一权威输入」与「`dist` 派生物不入库」的同一原则。公开仓库用户需要运行链接核验时，先运行生成命令即可，CI/装配验证也用同一命令覆盖该路径。

## 6. 构建、Pages、装配同步方案

### 6.1 `src/build.py`

实施后的构建入口：

```bash
python3 src/build.py
```

行为要求：

1. `ROOT = Path(__file__).resolve().parents[1]`；固定读取 `ROOT/data/products.json`。
2. 固定读取 `ROOT/src/config.json`、`ROOT/src/web/app.js`、`ROOT/src/web/style.css`。
3. 输出 `ROOT/dist/`：先删除旧输出，再整体重建 `index.html`、`assets/`、`data/`、`p/<id>/index.html`。
4. `dist/data/products.json` 必须是 `data/products.json` 的字节拷贝；`meta.json` 只含可公开构建摘要。
5. 继续校验数据为非空数组与 id 唯一；失败时不产出坏站点。
6. 删除 `--refresh-data` 的「从讨论包拷贝」语义。讨论包不是公开仓库一部分，构建不应隐式改权威输入。未来若要从新上游快照导入，必须是显式 pipeline 步骤并产生可审阅 diff。

### 6.2 `src/verify.py`

实施后的验证入口：

```bash
python3 src/verify.py
```

行为要求：

1. 验证 `data/products.json` 可解析、为非空数组、id 唯一。
2. 验证 `dist/index.html` 存在，详情页数量、missing/extra 与产品 id 集合一致。
3. 抽查代表性条目的渲染文本、E/S/P/D 与购买链。
4. 验证 `dist/data/products.json` 与权威 `data/products.json` 字节一致。
5. 若 `data/products.jsonl` 存在，按第 5 节策略验证一致；不存在不视为失败，因为它是可选生成副本。
6. 不再比较讨论包；讨论包只是历史上游，不是当前权威源。

### 6.3 GitHub Pages workflow

`.github/workflows/pages.yml` 改为：

```bash
python3 src/pipeline/export_products_jsonl.py
python3 src/build.py
python3 src/verify.py
```

然后 `actions/upload-pages-artifact` 上传：

```yaml
path: dist
```

JSONL 生成步骤的目的不是提交它，而是在 CI 中机器覆盖「生成副本可生成且与 JSON 一致」这条策略；`dist/` 只在 workflow 工作区存在并作为 Pages artifact 上传。

### 6.4 `deploy/` 装配同步

`deploy/assemble.sh` 实施后必须按白名单装配公开仓库。初始白名单为：`data/products.json`；`src/build.py`、`src/verify.py`、`src/config.json`、`src/web/app.js`、`src/web/style.css`、`src/tools/README.md`、`src/tools/check_links.py`、`src/tools/haina_mcp.py`、`src/tools/smoke/**`、`src/pipeline/README.md`、`src/pipeline/export_products_jsonl.py`；`docs/site.md`、`docs/update-flow.md`、`docs/publish-runbook.md`、`docs/site-name.md`、`docs/restructure-v8-design.md`；`.github/workflows/pages.yml`；根 `README.md`。

- 复制 `data/products.json`；
- 按显式白名单复制已跟踪的 `src/` 公开源文件（含 `web/`、`tools/`、`pipeline/`），排除 `__pycache__`、本地缓存和未跟踪临时文件；
- 按显式白名单复制 `docs/` 中面向公开仓库的流程文档、根 `README.md`、`.github/workflows/pages.yml`，不批量拷贝未跟踪或内部文档；
- 生成公开仓库 `.gitignore`，至少含 `.env`、`.env.*`、`*.zip`、`__pycache__/`、`*.pyc`、`/dist/`、`/data/products.jsonl`、`/verification/`；
- 不复制 `verification/`、`review/`、讨论包、`.env`、zip、内部 raw evidence、已生成的 `dist/` 或 studio 的 `deploy/` 自身；
- 在装配目录运行 `python3 src/pipeline/export_products_jsonl.py`、`python3 src/build.py`、`python3 src/verify.py`，确认公开仓库自包含。

`deploy/prepare-local-repo.sh` 只把构建/验证命令改成新路径；仍不得配置 remote、不得 push、不得执行 GitHub 写操作。

`deploy/validate-local-repo.py` 改为验证：

1. `OUT/data/products.json` 与 integration 的 `data/products.json` 字节一致；
2. `OUT/src/build.py`、`OUT/src/verify.py`、`OUT/src/web/`、`OUT/src/tools/`、`OUT/src/pipeline/` 存在；
3. `OUT/site/` 不存在；
4. `OUT/dist/index.html`、`OUT/dist/p/<id>/index.html`、`OUT/dist/data/products.json` 由本地构建生成且符合预期；
5. `OUT/data/products.jsonl` 若存在则与 JSON 一致，并确认它被 `.gitignore` 忽略、不会进入提交；
6. `OUT/.gitignore` 忽略 `/dist/`；
7. 禁入文件扫描继续覆盖 `.env`、zip、讨论包，并扩展到内部 evidence 目录。

### 6.5 README/docs 更新清单

实施后必须同步：

| 文件 | 更新要求 |
|---|---|
| `README.md` | 重写成先讲持续开发、数据处理、构建、验证和发布，再讲静态浏览站；目录树使用 `data/`、`src/`、`dist/`；命令全部改为新路径 |
| `docs/update-flow.md` | 数据更新只认 `data/products.json`；构建/验证命令为 `python3 src/build.py`、`python3 src/verify.py`；链接核验先生成 JSONL，再用 `python3 src/tools/check_links.py` |
| `docs/publish-runbook.md` | 装配、build/verify、站名路径全部改为新布局；继续保持 studio 不建库、不推送、不开 Pages |
| `docs/site-name.md` | `site/config.json` 改为 `src/config.json`；`site/build.py` 改为 `src/build.py` |
| `docs/site.md` | 由 `site/README.md` 改写迁移；说明静态站实现、交互、限制与新命令 |
| `src/tools/README.md` | 工具命令改为 `python3 src/tools/...`；`products.jsonl` 使用生成副本策略 |
| `.github/workflows/pages.yml` | 见 6.3 |
| `.gitignore` | integration 忽略 `/dist/`、`/data/products.jsonl`；继续忽略 `.env`、讨论包、装配产物 |

## 7. `dist/` 与公开结果边界

当前 v8 的公开结果只有静态浏览站及其运行时数据拷贝：

- `dist/index.html` 与 `dist/p/<id>/index.html`；
- `dist/assets/app.js`、`dist/assets/style.css`；
- `dist/data/products.json`（权威公开数据的运行时字节拷贝）；
- `dist/data/meta.json`（可公开构建摘要）。

`dist/` 不存放内部 raw evidence、密钥、讨论包、大体积核验输出、浏览器/HTTP 原始页面、未脱敏日志。`verification/` 不进入 Pages。

未来若要发布策展后的公开结果，可新增 `dist/results/` 或等价目录，但必须同时满足：

1. 由 `src/pipeline/` 或 `src/build.py` 生成，不手工复制；
2. 内容已是公开可说明的结论/摘要，不是 raw evidence；
3. 无密钥、请求头、Bearer/token、账号信息；
4. 体积与格式适合公开仓库/Pages；
5. 在 README/docs 中说明来源与更新方式。

## 8. live operational stale path 扫描方案

### 8.1 扫描范围

`verification/check_v8_structure_outputs.py` 在 t21 实施时执行两组扫描：

1. **integration 扫描**：`README.md`、`docs/**`、`.github/workflows/**`、`deploy/**`、`src/**`、根 `.gitignore`。
2. **装配仓库扫描**：`deploy/care-evidence/README.md`、`docs/**`、`.github/workflows/**`、`src/**`、`.gitignore`。

扫描对象是 operational 文本：`*.md`、`*.py`、`*.sh`、`*.yml`/`*.yaml`、`*.js`、`src/config.json`、根 `.gitignore`。不扫描 `data/products.json` 或 generated JSONL 的产品事实内容；产品数据里的 URL/证据文本不是操作命令。

不扫描：`verification/**` 历史证据与一次性研究脚本、`review/**`、讨论包、`dist/**` 生成物、`deploy/care-evidence/.git/**`、`src/tools/smoke/**` 数据样例。这些路径不是 live operational interface。`deploy/care-evidence/` 的公开内容仍按第 2 组扫描。

### 8.2 匹配模式

扫描器使用带命令边界的正则：``(?:^|[\s`"'=(])(?:\./)?site/`` 匹配废弃根 `site/` 引用；``(?:^|[\s`"'=(])(?:\./)?tools/`` 匹配废弃根 `tools/` 引用。正则要求旧路径出现在行首或空白、引号、反引号、括号/等号之后，因此不会把合法的 `src/tools/...` 或普通 URL 中的 `/site/` 误报为旧路径。至少必须能捕获以下示例：

```text
site/build.py
site/verify.py
site/config.json
site/README.md
site/src/
site/dist/
site/data/
python3 site/
http.server -d site/dist
tools/check_links.py
tools/haina_mcp.py
tools/README.md
tools/smoke/
python3 tools/
```

### 8.3 allowlist

| 路径 | 允许原因 |
|---|---|
| `docs/restructure-v8-design.md` | 历史迁移设计与旧路径映射，按 AD-1 允许保留 |
| `verification/v8-structure-migration-plan.json` | 机器可读历史迁移计划；且不在 live operational scan roots 内 |
| `verification/check_v8_structure_outputs.py` | 扫描器自身必须包含模式字符串；且不在 live operational scan roots 内 |

除此之外不允许新增例外。若实施时发现必须保留某个旧路径引用，t21 必须停下并上报 producer/director；不得自行扩大 allowlist。

### 8.4 PASS 条件

1. 非 allowlist 命中数为 0；
2. integration 根不存在 `site/` 与根 `tools/` 目录；
3. 装配仓库根不存在 `site/` 与根 `tools/` 目录；
4. `python3 src/build.py` 与 `python3 src/verify.py` PASS；
5. 装配验证确认公开仓库自包含且无禁入文件。

## 9. t21 推荐实施顺序

1. 记录迁移前 `site/data/products.json` 字节数与 SHA-256。
2. 用 `git mv` 或等价保留历史的方式迁移：`site/data/products.json → data/products.json`；立即复查字节哈希不变。
3. 迁移 `site/build.py`、`site/verify.py`、`site/config.json`、`site/src/*`、`tools/*` 到目标路径。
4. 新建 `src/pipeline/README.md` 与 `src/pipeline/export_products_jsonl.py`。
5. 改写 `src/build.py`、`src/verify.py`、`src/web/app.js` 的路径与提示。
6. 改写 `.github/workflows/pages.yml`、`.gitignore`、根 README、`docs/*`、`src/tools/README.md`、`deploy/*`。
7. 把 `site/README.md` 的有效内容改写为 `docs/site.md`；删除 `site/README.md`。
8. 从 git 删除已跟踪的 `site/dist/**` 生成产物；删除空的 `site/` 与根 `tools/` 目录。不要把这些旧产物复制进新 `dist/`。
9. 本地运行 JSONL 生成、build、verify、stale scan。
10. 运行装配与装配验证；优先使用无网络模式（例如 `CARE_EVIDENCE_REMOTE_URL=""`）避免把验证依赖在远程读取上。
11. 记录迁移后 `data/products.json` 字节哈希，必须与迁移前一致；若因先行合并的合法数据更新导致基线不同，t21 报告必须记录新的前后哈希并证明本次搬迁本身无字节变化。

## 10. 验证方案

### t20 本任务的离线自检

本任务只做设计，离线自检点为：

- `verification/v8-structure-migration-plan.json` 可被 Python `json` 解析；
- 机器计划包含目标布局、迁移映射、AD-1 落地点、`products.jsonl` 策略、旧路径废弃表、`dist` gitignore 策略、workflow/deploy/README/docs 更新清单、live operational stale path 扫描方案；
- AD-1 `deviations` 与 `hard_conflicts` 均为空数组；
- 工作区除 `docs/restructure-v8-design.md` 与 `verification/v8-structure-migration-plan.json` 外无内容改动。

### t21 实施后的必跑命令

```bash
python3 src/pipeline/export_products_jsonl.py
python3 src/pipeline/export_products_jsonl.py --check
python3 src/build.py
python3 src/verify.py
python3 verification/check_v8_structure_outputs.py
bash deploy/assemble.sh
python3 deploy/validate-local-repo.py
```

如运行完整 prepare，应优先明确禁用远程读取：

```bash
CARE_EVIDENCE_REMOTE_URL="" bash deploy/prepare-local-repo.sh
```

不得 push、不得建库、不得修改 Pages。

## 11. 在 AD-1 授权范围内作出的实现选择

这些不是 AD-1 偏离，而是 t20 被允许决定的目录/表达细节：

1. `products.jsonl` 不提交，作为 gitignored 的本地/CI 生成副本保留。
2. `site/README.md` 迁移为 `docs/site.md`，避免两份 README 冲突。
3. `src/pipeline/` 初始只创建真实可用的 JSONL 生成入口和边界说明；不创建空的购买链脚本。后续合格更新计划落地时，再按该边界新增具体入口。
4. `--refresh-data` 从构建器中移除；上游数据导入不混在静态站构建里。
5. `tools/smoke/` 继续随 `src/tools/` 公开，因为它是已脱敏的策展冒烟样例，不属于内部 raw evidence。

## 12. 风险与缓释

| 风险 | 缓释 |
|---|---|
| 直接切换造成旧命令失效 | 这是 AD-1 明确要求；用 stale scan 保证 README/docs/workflow/deploy/tools 全部同步 |
| JSONL 不提交导致用户不知道要生成 | README、`docs/update-flow.md`、`src/tools/README.md` 在 check_links 命令前固定写生成步骤；CI/装配也演示该步骤 |
| `verification/` 历史脚本仍含 `site/` 字符串 | 它们是冻结证据/一次性研究脚本，不是 live operational interface；扫描范围明确排除，未来通用能力必须抽到 `src/pipeline/` |
| 公开仓库误带内部 evidence | 装配采用白名单；validate 继续扫描 `.env`、zip、讨论包，并扩展内部 evidence 目录 |
| `dist/` 被误提交 | integration 与公开仓库 `.gitignore` 都忽略 `/dist/`；装配 validate 检查 git 状态与忽略规则 |
| 数据迁移误改字节 | 迁移前后记录 SHA-256；t21 validation 必须把数据字节一致作为 PASS 条件 |
