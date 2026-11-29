# 个护有据 · care-evidence

这是一个长期维护的个护证据浏览仓库，覆盖护肤、洗护、口腔等日用个护品类。仓库把三件事分开放：

- `data/` 是权威输入；
- `src/` 放处理能力和持续开发能力；
- `dist/` 只放构建生成的 Pages 静态产物，不手改、不提交。

公开页面只整理公开证据和购买线索，供核对；不下单、不代付款，也不替代医生诊断。

## 仓库结构

```text
data/
  products.json             # 唯一权威产品数据（当前 476 条）
  products.jsonl            # 可选逐行副本；脚本生成、gitignore、不提交、不手改

src/
  build.py                  # 静态站构建入口：data + src → dist
  verify.py                 # 数据与构建产物一致性验证
  config.json               # 站名、repoName、basePath 与用户可见配置
  web/                      # 前端源码（原生 JS/CSS）
  tools                     # 链接核验、MCP 检索等持续维护工具
  pipeline                  # 数据处理与后续证据/购买链更新入口

dist/                       # 本地或 CI 构建产物；gitignore，不作为权威输入
  index.html
  assets/
  data/
  p/<id>/

docs/                       # 更新、发布、站名与结构说明
.github/workflows/pages.yml # 从 src 构建并上传根 dist/ 到 Pages
```

在 studio/integration 工作区里还可能出现 `verification/`、`deploy/`、`review/` 和原始讨论包。它们是内部材料或装配机制，不进入公开仓库，也不进入 Pages。

## 本地构建、验证与预览

只需要 Python 3 标准库，不需要 `pip install`：

```bash
python3 src/pipeline/export_products_jsonl.py
python3 src/pipeline/export_products_jsonl.py --check
python3 src/build.py
python3 src/verify.py
python3 -m http.server -d dist 8000
```

打开 `http://localhost:8000/` 就能看。`dist/` 每次都由 `src/build.py` 整体重建，别手改里面的 HTML、JS、CSS 或数据拷贝。

## 数据怎么更新

1. 权威输入只有 `data/products.json`。小范围、已审阅的字段修正可以直接改它；批量导入、购买链或证据更新要走 `src/pipeline/` 里的明确入口。
2. 数据更新要留下能审阅的 diff，并保持 476 条、id 唯一。证据不足就别写弱线索进去。
3. `data/products.jsonl` 只是逐行工具输入。要用时运行生成脚本；过期或不一致时别手改，重新生成就行。
4. 内部原始证据、密钥、讨论包和大体积核验输出，都不能进 `dist/` 或公开仓库。

详细流程见 `docs/update-flow.md`。`src/pipeline/README.md` 写明后续购买链/证据更新入口的 dry-run、证据回溯和 strict no-op 合同。

## 持续开发能力在哪里

- 构建与验证：`src/build.py`、`src/verify.py`；
- 页面源码：`src/web/app.js`、`src/web/style.css`；
- 链接核验与 MCP 检索：`src/tools/`，用法见 `src/tools/README.md`；
- 数据处理入口：`src/pipeline/`，当前提供 `export_products_jsonl.py`；
- 人类流程文档：`docs/`。

链接核验工具的常见入口：

```bash
python3 src/pipeline/export_products_jsonl.py
python3 src/tools/check_links.py \
  --from-products data/products.jsonl \
  --output verification/links.jsonl
```

`verification/` 输出是本地核验材料，按需保留或清理，不作为公开结果发布。

## 构建产物与 Pages

GitHub Actions 在推送到 `main` 后执行：

```bash
python3 src/pipeline/export_products_jsonl.py
python3 src/build.py
python3 src/verify.py
```

随后把根 `dist/` 作为 Pages artifact 上传。Pages 上看到的就是每次从 `data/` 和 `src/` 重新构建的结果，不是仓库里手工维护的一份静态文件。

首次建库、推送、开 Pages 还是由你决定并操作；步骤见 `docs/publish-runbook.md`。站名统一配在 `src/config.json`，改法见 `docs/site-name.md`。

## 静态浏览站本身

首屏先选「日常」或「治疗／创面」，再选品类，然后看单个条目。列表能搜索，能按证据档、P 档筛选和排序；详情页展示 E/S/P/D 四组信息、字段明细和购买线索。购买链都标「仅供核验」，下单前还是要核对包装、店铺身份和实时价格。

更多实现细节见 `docs/site.md`；v8 结构迁移设计留档在 `docs/restructure-v8-design.md`。

## studio/integration 装配（维护者）

在 studio/integration 工作区中，可用下面的脚本装配公开仓库副本并做本地验证：

```bash
bash deploy/assemble.sh
python3 deploy/validate-local-repo.py
CARE_EVIDENCE_REMOTE_URL="" bash deploy/prepare-local-repo.sh
```

这些脚本不推送、不建远程仓库、不改 Pages。`prepare-local-repo.sh` 只是在 `deploy/care-evidence/` 准备本地 `main` 提交；是否推送仍由用户决定。
