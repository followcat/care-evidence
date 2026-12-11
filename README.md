# 个护有据 · 日用选购指南（care-evidence）

这是一个纯静态的日用个护选购指南仓库，覆盖防晒、洁面水乳、修护屏障、面霜、身体乳、沐浴液、洗发护发和牙膏等品类，同时把治疗／创面护理品单独分出存放。

仓库把三件事分开放：

- `data/` 放唯一权威的商品数据；
- `src/` 放构建脚本、校验脚本、前端源码和持续维护工具；
- `dist/` 只放每次构建出来的静态站点文件，不手改，也不提交。

页面只整理公开研究文献、药监备案线索和主流参考购买渠道，不下单、不代付款，也不替代医生诊断。

## 目录结构

```text
data/
  products.json                # 唯一权威商品数据（条数随文件内容动态计算）
  products.jsonl               # 可选逐行副本，由脚本生成；已 gitignore，不提交、不手改
  formulation/                 # 版本化配方知识层（schema、rubric、来源/成分/配方/评价与批次）

src/
  build.py                     # 静态站构建入口：schema -> viewmodel -> templates -> dist
  verify.py                    # 数据一致性、轻量索引、分层页面、配方派生与合规校验入口
  config.json                  # 站名、repoName、basePath 与全局展示文案配置
  guide_builder/               # Python 3 标准库构建模块（避免与标准库 site 重名）
    __init__.py
    schema.py                  # 权威数据与配置结构校验
    viewmodel.py               # 消费向字段派生、文本清洗、场景映射与轻量索引构建
    formulation.py             # 配方/评价数据读取、公开派生索引与配方页渲染（不写回商品数据）
    templates.py               # 静态 HTML 模板（首页、说明页、分层详情页）
  web/                         # 浏览器端原生 ES Modules 与分层样式（零打包依赖）
    app.js                     # 模块入口：加载 data/catalog-index.json 与事件绑定
    state.js                   # 视图状态、分区切换与同品类对比篮状态
    url_sync.js                # URLSearchParams 双向同步与详情页返回上下文恢复
    filters.js                 # 日用场景、预算、渠道、可靠度筛选与排序
    render.js                  # 场景入口、品类栏、决策卡片与隔离横幅渲染
    compare.js                 # 同品类（2–4 款）底部对比栏与并排对比抽屉
    style.css                  # 样式主入口
    tokens.css                 # 色彩、字号、间距变量
    components.css             # 卡片、对比抽屉、分层详情与窄屏响应式样式
  tools/                       # 链接核验与检索辅助工具
  pipeline/                    # 数据导出与后续更新脚本约定

dist/                          # 构建生成的静态站；已 gitignore，不提交
  index.html                   # 首页（默认展示日常个护选购列表）
  formulation/index.html       # 配方与多标准评价公开页（同一配方六维分别展示）
  data/formulation-index.json  # 配方页使用的派生索引（不含内部来源路径）
  about/index.html             # 选购与核验说明页（可靠度三档、下单核对与隔离边界）
  assets/                      # 前端 JS/CSS 模块副本
  data/
    products.json              # 权威数据逐字节副本（供核对）
    catalog-index.json         # 首页首屏使用的轻量目录索引
    meta.json                  # 动态条数与文件校验摘要
  p/<id>/index.html            # 商品详情页（上半区选购速览 + 下半区可展开证据依据）

docs/                          # 站点说明、改名方法、更新流程与发布清单
.github/workflows/pages.yml    # GitHub Actions 自动构建并部署 dist/ 到 Pages
```

## 本地构建、验证与预览

只需要 Python 3 标准库，不用装 Node，也不用 `pip install`：

```bash
python3 src/pipeline/export_products_jsonl.py
python3 src/pipeline/export_products_jsonl.py --check
python3 src/build.py
python3 src/verify.py
python3 -m http.server -d dist 8000
```

在浏览器打开 `http://localhost:8000/` 就能看。每次执行 `python3 src/build.py` 都会整体重建 `dist/`，不要手动修改里面的 HTML、JS、CSS 或 JSON 文件。存在 `data/formulation/` 时，构建会同时生成「配方与多标准评价」页和派生索引；配方数据缺失时旧站点仍可正常构建。

## 页面怎么帮人挑日用品

- **首屏直接逛日常个护**：打开首页默认展示日常洗护和护肤用品，支持按常见日用场景（含日常功效场景与「高端／专柜精选」）、品类、关键词、预算区间、参考渠道和三档证据可靠度筛选，并可通过 URL 分享或从详情页返回原来的筛选位置。
- **卡片聚焦购买决策**：列表卡片直接呈现参考价、适合情况、主打作用、避坑提示、一档人话可靠度标签和带渠道名的「参考渠道」入口。
- **同品类并排对比**：同一品类下可选 2–4 款加入底部对比栏，在对比抽屉里并排核对价位、适用情景、优缺点、成分线索和参考渠道，不做跨品类混比或总分排名。
- **配方与多标准评价**：首页与说明页导航提供入口；独立配方页按对象展示成分表记录、核心活性、配方结构、六个维度的分别结果、逐维证据类型与不确定性等级，并附证据类型图例。未知、冲突和开放来源保持可见，不压成单一分数。
- **详情页上下分层**：上半区摆出选购速览、参考渠道与下单前核对三要素（核对规格与批号、确认官方旗舰或平台自营、以实时页价格与库存为准）；下半区把活性成分、评估指标、研究出处与备案线索收进可展开区块，方便进一步查证。
- **治疗／创面单独隔离**：医用敷料、药字号洗剂等非日常用品归入独立的「治疗／创面」分区，不混入日常搜索和场景入口，列表和详情页顶部均置顶「请遵医嘱或按说明书使用」提示。

更多结构与展示口径见 [docs/site.md](docs/site.md)；配方知识层的字段、版本与迁移约定见 [docs/formulation-data-v1.md](docs/formulation-data-v1.md)；v29 A3 结果与验证见 [docs/formulation-v29-final-report.md](docs/formulation-v29-final-report.md)。

## 数据怎么更新

1. 唯一权威数据是 `data/products.json`（商品条数在构建和验证时动态读取，不在代码或文档里写死）。
2. 小范围、经过核对的修正可以直接改 `data/products.json`；批量更新应通过 `src/pipeline/` 里的受控入口先 dry-run 再写入，证据不足时保持原样不动。
3. `data/products.jsonl` 只是逐行辅助副本；过期或不一致时运行 `python3 src/pipeline/export_products_jsonl.py` 重新生成。

详细更新与校验步骤见 [docs/update-flow.md](docs/update-flow.md)。本地按需检查外链可达性时，可使用 `src/tools/check_links.py`（说明见 `src/tools/README.md`）：

```bash
python3 src/pipeline/export_products_jsonl.py
python3 src/tools/check_links.py \
  --from-products data/products.jsonl \
  --output links-check.jsonl
```

本地生成的 `links-check.jsonl` 按需查看即可，不要提交进公开仓库。

## 构建与发布到 GitHub Pages

推送到 `main` 后，`.github/workflows/pages.yml` 会自动执行：

```bash
python3 src/pipeline/export_products_jsonl.py
python3 src/build.py
python3 src/verify.py
```

随后把根目录生成的 `dist/` 上传并部署到 GitHub Pages。公开仓库的首次建库、推送和 Pages 开启步骤见 [docs/publish-runbook.md](docs/publish-runbook.md)；站名和全局展示文案修改方式见 [docs/site-name.md](docs/site-name.md)。

## 维护者本地装配校验（工作区专用）

在维护工作区准备公开仓库副本并做离线全检时，可运行：

```bash
bash deploy/assemble.sh
python3 deploy/validate-local-repo.py
CARE_EVIDENCE_REMOTE_URL="" bash deploy/prepare-local-repo.sh
```

这些脚本只会在本地生成和校验 `deploy/care-evidence/`，不会自动配置远程仓库、不会执行推送，也不会改动线上 Pages。
