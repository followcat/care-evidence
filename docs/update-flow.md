# 产品更新流程：改数据 → 提 PR → 自动上线

这份文档讲清楚四件事：**改哪个文件、怎么提、多久上线、怎么复核**。最后一节是首次发布清单。

站点是纯静态的：权威数据放在 git 里，构建在 Actions 里跑，产物发布到 GitHub Pages。没有服务器，也不需要数据库。

---

## 1. 改哪个文件

产品数据只有一份权威输入：**`data/products.json`**（当前 476 条，全表）。

两个容易搞混的派生文件，别手改：

- `data/products.jsonl`：逐行工具输入，由 `python3 src/pipeline/export_products_jsonl.py` 生成；已 gitignore，不提交；
- `dist/`：Pages 构建产物，由 `python3 src/build.py` 生成；已 gitignore，不提交。

小范围、已审阅的字段修正可以直接编辑 `data/products.json`。批量导入、购买链或证据更新要走 `src/pipeline/` 里的明确入口：默认 dry-run，确认证据充分、有人认可后再写入权威数据。证据不足就严格 no-op，不把弱线索写进产品数据。

### 单条产品改动示例

比如给 `sr-revox-line` 补一个已核验的天猫购买链：

1. 打开 `data/products.json`，找到 `"id": "sr-revox-line"` 这条；
2. 照着已有字段结构改 `buy`，别自造字段名；不确定的值写「未知／待核」；
3. 本地构建并验证：

   ```bash
   python3 src/build.py
   python3 src/verify.py
   ```

4. 确认 diff 只动了预期的产品、预期的字段，再提交并开 PR。

**不要碰的东西**：密钥和 `.env` 不进仓库；`dist/` 别手改；`data/products.jsonl` 别手改；那些看着像官方、其实没有证据支撑的链接，别填。

---

## 2. 怎么提

用分支 + PR，不直接推 `main`：

```bash
git checkout -b data/fix-tmall-links
# 改 data/products.json
python3 src/build.py
python3 src/verify.py
git add data/products.json
git commit -m "data: 补齐 3 条天猫购买链"
env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
  git push -u origin data/fix-tmall-links
```

然后在 GitHub 上开 PR 指向 `main`。合并用 Squash 或普通 Merge 都行，关键是最后要落到 `main`——Pages 工作流只监听 `main`。

### commit message 约定

| 前缀 | 用途 | 例子 |
|---|---|---|
| `data:` | 产品数据字段 | `data: 修正 sr-vichy-89 的参考价` |
| `src:` | 页面模板、样式、交互或处理入口 | `src: 窄屏下工具栏竖排` |
| `docs:` | 流程和说明文档 | `docs: 补充首次发布清单` |
| `fix:` | 修 bug | `fix: 详情页购买链重复渲染` |

一个 PR 只做一件事。描述里写清改了哪几条、依据是什么；购买链或证据更新要能看到对应的证据和核验结论。

---

## 3. 多久上线

`main` 一有推送，Actions 自动跑 `.github/workflows/pages.yml`：

```text
push 到 main
  → checkout
  → python3 src/pipeline/export_products_jsonl.py
  → python3 src/build.py
  → python3 src/verify.py
  → actions/upload-pages-artifact（上传根 dist/）
  → actions/deploy-pages（发布到 Pages）
```

- PR 合进 `main` 之前站点不会变；合进后几分钟内就好，看 Actions 页面那次 run 变绿就行。
- 想手动重发：在 Actions 页面选这个工作流，点 **Run workflow**，不用改代码。
- 部署分支默认 `main`，要换分支就改工作流里的 `on.push.branches`。

---

## 4. 怎么复核

### 4.1 栏目与字段一致性

```bash
python3 src/verify.py
```

它会检查：权威数据能解析、476 条且 id 不重复；详情页数量和 id 集合对得上；抽查条目的 E/S/P/D 和购买链渲染一致；`dist/data/products.json` 和权威数据字节一致；若 `data/products.jsonl` 存在，也会验证它和权威 JSON 逐条一致。

### 4.2 生成逐行副本

```bash
python3 src/pipeline/export_products_jsonl.py
python3 src/pipeline/export_products_jsonl.py --check
```

`data/products.jsonl` 只是工具输入，不是第二份权威数据。发现它过期或不一致时，别手改，重新生成就好。

### 4.3 购买链可达性

```bash
python3 src/tools/check_links.py \
  --from-products data/products.jsonl \
  --output verification/links.jsonl
```

只查少量改动条目时，可以自写 JSONL（每行 `{"id","url","field"}`）：

```bash
python3 src/tools/check_links.py \
  --input my-links.jsonl \
  --output verification/my-links.jsonl \
  --domain-interval 2.0 --concurrency 4 --timeout 20 --retries 2
```

判定规则见 `src/tools/README.md`：`onsale` 可达有在售迹象，`dead` 失效下架，`blocked` 反爬或登录墙（记「待人工核」，不是不可达），`domain-error` 域名/连接异常，`unknown` 跳转壳或无法判定。**HTTP 200 不等于可达**，只看 `verdict`。

`verification/` 里的输出是本地产物，按需忽略或不提交，别把大文件塞进 PR。

### 4.4 可选：在 CI 里跑复核（默认关闭）

下面这个 job 是手动触发的，默认不跑。它只跑 `check_links.py`，不需要密钥。如果要同时跑 MCP 交叉验证（需要 `HAINA_MCP_HTTP` / `HAINA_MCP_KEY`），一律用 GitHub Secrets 引用，别写死在文件里。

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
            --output verification/links.jsonl \
            --limit 50
      - name: Upload result
        uses: actions/upload-artifact@v4
        with:
          name: link-verification
          path: verification/links.jsonl
```

---

## 5. 首次发布清单（用户侧操作）

这一步要你自己在 GitHub 上做；studio 不建仓库、不推送、不开 Pages。完整的命令级步骤见 **`docs/publish-runbook.md`**。

1. **装配内容**：`bash deploy/prepare-local-repo.sh` 会生成并验证 `deploy/care-evidence/`，同时准备好 `main` 分支的本地提交。
2. **建仓库并推送**：进到 `deploy/care-evidence/` 后，按 runbook 第 3 节执行建库或 push 命令。
3. **设 Pages 来源**：仓库 Settings → Pages → Source 选 **GitHub Actions**。
4. **回填站名**：站名只配在 `src/config.json` 的 `siteName` 一处。改名只需改这一处，重新构建就全站生效，详见 `docs/site-name.md`。
5. **触发首次部署**：推送 `main` 后 Actions 会自动跑；也可以到 Actions 页面手动 Run workflow。跑绿后访问 `https://<你的账号>.github.io/care-evidence/`。

> 第一次部署后如果 404：先确认 Pages 来源已设成 GitHub Actions，再确认那次 run 的 deploy 步骤有没有成功。
