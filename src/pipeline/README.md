# src/pipeline — 数据处理入口

这里放长期维护的数据处理脚本。当前只有一个真实入口：

```bash
python3 src/pipeline/export_products_jsonl.py
python3 src/pipeline/export_products_jsonl.py --check
```

`export_products_jsonl.py` 从权威输入 `data/products.json` 生成逐行 JSON 副本 `data/products.jsonl`。这份副本只给 `src/tools/check_links.py` 这类逐行工具用：

- 别手改；
- 不当权威输入；
- 不提交进 git（根 `.gitignore` 已忽略）；
- 过期或不一致时重新生成，不用人工修补。

## 数据边界

1. `data/products.json` 是唯一权威产品数据。任何数据更新都要留下可审阅的 diff 和机器摘要。
2. 购买链、监管证据或其他产品字段的长期更新入口，放在本目录，建议按任务命名，例如 `apply_product_update_plan.py`。
3. 更新入口默认必须是 dry-run；只有显式传 `--write` 才能写 `data/products.json`。
4. 更新计划要机器可读，逐条写清产品 id、字段路径、操作、值、证据文件或证据 id、UTC 时间戳和负责人认可状态。
5. 购买链 URL 必须能在原始证据里逐字找到完全相同的字符串；证据不足或计划没获认可时严格 no-op。
6. 内部原始证据只用来审计回溯，不能复制进 `dist/`、公开仓库或 Pages。

## 暂不做什么

本目录不放空壳脚本，也不把历史一次性核验脚本原样搬进来。以后确实要复用某段逻辑，再抽成这里可维护、可测试、默认 dry-run 的入口。
