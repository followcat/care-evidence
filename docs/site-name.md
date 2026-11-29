# 站名说明

站名只有一个开关：**`src/config.json` 里的 `siteName`**。现在填的是「个护有据」（repo 名 `care-evidence`）。

构建时 `src/build.py` 会把这个值铺到全站——首页标题、页头品牌、详情页标题都读它。所以**改一处，全站生效**，别去 `dist/` 或生成后的 HTML 里逐个改。

## 换成最终项目名

1. 改 `src/config.json`：

   ```json
   {
     "siteName": "最终项目名",
     "repoName": "care-evidence"
   }
   ```

2. 重新构建并验证：

   ```bash
   python3 src/build.py
   python3 src/verify.py
   ```

3. 想连 repo 名一起换，同时改 `repoName`，并按新仓库名调整项目页前缀约定。`.github/workflows/pages.yml` 不用动：它只负责从 `src/` 构建并发布根 `dist/`，不关心站名。

> `siteName` 与 `repoName` 分开：前者是页面上显示的站名，后者是 GitHub 仓库名（决定项目页 URL 前缀 `/<repoName>/`）。只改显示名称时动 `siteName` 即可。
