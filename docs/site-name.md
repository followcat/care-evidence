# 站名与全局文案配置说明

全站的站名、标语、页脚提示和渠道标签都集中在 **`src/config.json`**。当前配置示例：

```json
{
  "siteName": "个护有据 · 日用选购指南",
  "repoName": "care-evidence",
  "basePath": "/care-evidence/",
  "siteTagline": "按日常场景、预算和渠道挑个护日用品，研究出处与备案线索也能展开核对",
  "footerNote": "页面只整理公开研究、备案线索和参考购买渠道，不下单、不代付款，也不替代医生诊断。",
  "purchaseLabel": "参考渠道"
}
```

构建时 `src/build.py` 会读取这份配置，铺到首页（`dist/index.html`）、说明页（`dist/about/index.html`）以及所有商品详情页（`dist/p/<id>/index.html`）。所以**改一处重新构建就能全站生效**，不要去 `dist/` 里逐个修改生成的 HTML。

## 修改站名或标语的步骤

1. 编辑 `src/config.json` 中对应的字段（例如修改 `siteName` 或 `siteTagline`）。
2. 重新构建并执行全链路验证：

   ```bash
   python3 src/build.py
   python3 src/verify.py
   ```

3. 如果需要连同 GitHub 仓库名一起更换，再同步修改 `repoName` 与 `basePath`（例如 `/<新仓库名>/`）。`.github/workflows/pages.yml` 不需要改动，它只负责从 `src/` 与 `data/` 构建并发布根 `dist/`。

> `siteName` 与 `repoName` 各管一件事：前者是页面展示的站名，后者是 GitHub 仓库名（决定项目页 URL 前缀 `/<repoName>/`）。只调整品牌展示名时，只改 `siteName` 即可。
