# 产品更新流程：改数据 → 提 PR → 自动上线

这份文档说明四件事：**改哪个文件、怎么提、多久上线、怎么复核**。

站点是纯静态的：权威商品数据放在 git 里，构建由 GitHub Actions 运行，产物部署到 GitHub Pages，不需要后端服务器或数据库。

---

## 1. 改哪个文件

商品数据只有一份权威输入：**`data/products.json`**（产品总数和分区计数都在构建时由文件内容动态计算）。

两个生成物不要手改，也不要提交：

- `data/products.jsonl`：逐行工具副本，由 `python3 src/pipeline/export_products_jsonl.py` 生成；已在 `.gitignore` 中忽略；
- `dist/`：静态站构建产物（包含首页、`about/index.html`、轻量索引 `catalog-index.json` 和全部详情页），由 `python3 src/build.py` 生成；已在 `.gitignore` 中忽略。

小范围、经过核对的字段修正可以直接编辑 `data/products.json`；批量导入、购买链或证据更新应走 `src/pipeline/` 里的受控入口：默认 dry-run，核对证据和变更差异后再写入。证据不足就保持原样，不把未经核对的弱线索写进商品数据。

### 单条商品改动示例

比如给 `sr-revox-line` 补充一条已核验的渠道链接：

1. 打开 `data/products.json`，找到 `"id": "sr-revox-line"` 这一条；
2. 照着已有 `buy.channels` 字段结构补充条目，不要自造字段名；没有稳定直链时保持空数组或写明提示；
3. 本地重新构建并做全链路校验：

   ```bash
   python3 src/build.py
   python3 src/verify.py
   ```

4. 确认 `git diff` 只动了预期的商品和字段，再提交并提 PR。

**注意边界**：密钥和 `.env` 绝不入库；`dist/` 和 `data/products.jsonl` 不要手改；`data/products.json` 里不要写入未核验来源的链接或超范围功效宣称。

---

## 2. 怎么提

用分支 + PR，不直接往 `main` 推送：

```bash
git checkout -b data/fix-tmall-links
# 编辑 data/products.json
python3 src/build.py
python3 src/verify.py
git add data/products.json
git commit -m "data: 补齐部分商品天猫参考渠道"
env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
  git push -u origin data/fix-tmall-links
```

随后在 GitHub 上创建指向 `main` 的 PR。合并方式用 Squash 或普通 Merge 都可以，关键是合入 `main` 后 Pages 工作流会自动触发。

### commit message 约定

| 前缀 | 用途 | 例子 |
|---|---|---|
| `data:` | 商品数据字段更新 | `data: 修正 sr-vichy-89 的参考价` |
| `src:` | 构建层、展示派生、页面样式或交互 | `src: 调整窄屏下筛选栏布局` |
| `docs:` | 流程与说明文档 | `docs: 补充首次发布自查项` |
| `fix:` | 修复问题 | `fix: 修正详情页返回链接上下文` |

一个 PR 尽量只解决一件事，在描述里写清改了哪些条目以及依据来源。

---

## 3. 多久上线

`main` 收到推送后，Actions 自动执行 `.github/workflows/pages.yml`：

```text
push 到 main
  → checkout
  → python3 src/pipeline/export_products_jsonl.py
  → python3 src/build.py
  → python3 src/verify.py
  → actions/upload-pages-artifact（上传根 dist/）
  → actions/deploy-pages（发布到 Pages）
```

- PR 合入 `main` 之前线上站点不会变化；合入后一般几分钟内完成部署，在仓库 **Actions** 页看该次运行变绿即可。
- 如需手动重发：在 Actions 页面选中 **Deploy site to GitHub Pages**，点击 **Run workflow**。
- 部署分支默认是 `main`，若要更换只需修改工作流里的 `on.push.branches`。

---

## 4. 怎么复核

### 4.1 构建产物与全链路一致性

```bash
python3 src/verify.py
```

校验内容覆盖：

- `src/config.json` 与 `data/products.json` 结构合法、id 唯一、动态计数一致；
- `dist/index.html`、`dist/about/index.html` 与全部 `dist/p/<id>/index.html` 相对路径正常、无断链；
- `dist/assets/` 与 `src/web/` 全部 ES Modules / CSS 文件一致；
- `dist/data/products.json` 与权威数据逐字节一致，`dist/data/catalog-index.json` 与视图模型派生一致且体积压缩达标；
- 详情页上下分层顺序正确、「治疗／创面」置顶警示完整、参考渠道链接齐全，且用户可见产物中禁用内部术语零命中；
- 若本地存在 `data/products.jsonl`，逐行比对它与权威 JSON 一致。

### 4.2 生成逐行副本

```bash
python3 src/pipeline/export_products_jsonl.py
python3 src/pipeline/export_products_jsonl.py --check
```

`data/products.jsonl` 只供逐行脚本读取，不是第二份权威数据。过期或校验失败时直接重新运行导出脚本即可。

### 4.3 按需核查购买链可达性

```bash
python3 src/tools/check_links.py \
  --from-products data/products.jsonl \
  --output links-check.jsonl
```

只查少量条目时，也可自建 JSONL（每行 `{"id","url","field"}`）：

```bash
python3 src/tools/check_links.py \
  --input my-links.jsonl \
  --output my-links-out.jsonl \
  --domain-interval 2.0 --concurrency 4 --timeout 20 --retries 2
```

判定口径见 `src/tools/README.md`：`onsale` 表示页面可达且有在售特征，`dead` 表示失效或下架，`blocked` 表示遇到反爬或登录墙（需人工核对），`domain-error` 表示连接或域名异常，`unknown` 表示跳转壳或无法判定。**HTTP 200 不等于确认在售**，应以 `verdict` 与人工确认结果为准。

本地生成的检查文件不要提交进公开 PR。

### 4.4 可选：在 CI 中手动复核购买链（默认不启用）

如需要在 GitHub Actions 里按需批量跑 `check_links.py`，可参考以下手动触发工作流模板（不需要配置密钥；若使用外部检索接口，请通过 GitHub Secrets 注入 `HAINA_MCP_HTTP` / `HAINA_MCP_KEY`，切勿硬编码）：

```yaml
# .github/workflows/verify-links.yml（可选，手动触发）
name: Verify buy links (optional)
on:
  workflow_dispatch:

permissions:
  contents: read

jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Generate JSONL
        run: python3 src/pipeline/export_products_jsonl.py
      - name: Check links
        run: |
          python3 src/tools/check_links.py \
            --from-products data/products.jsonl \
            --output links-check.jsonl \
            --limit 50
      - name: Upload result
        uses: actions/upload-artifact@v4
        with:
          name: link-verification
          path: links-check.jsonl
```

---

## 5. 首次发布清单（用户侧操作）

首次把站点推送到 GitHub 并开启 Pages 由你自己在 GitHub 上操作，完整命令步骤见 **`docs/publish-runbook.md`**：

1. **装配本地公开仓库**：运行 `bash deploy/prepare-local-repo.sh` 生成并验证 `deploy/care-evidence/` 与本地 `main` 提交。
2. **建库并推送**：进入 `deploy/care-evidence/`，按 runbook 第 3 节创建仓库或推送到 `origin`。
3. **开启 Pages**：在仓库 **Settings → Pages → Source** 选择 **GitHub Actions**。
4. **按需改名**：站名配置在 `src/config.json` 的 `siteName`，改法见 `docs/site-name.md`。
5. **等待部署**：推送 `main` 后 Actions 自动构建并发布，完成后访问 `https://<你的账号>.github.io/care-evidence/`。

> 如果首次访问出现 404，请先确认仓库 Pages 来源已设为 **GitHub Actions**，再检查该次 workflow 的 deploy 步骤是否成功完成。
