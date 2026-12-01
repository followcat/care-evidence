# 发布 runbook：把 care-evidence 推上 GitHub 并开 Pages

这份操作指南由**你（仓库拥有者）按步骤手动执行**。本地准备脚本只负责把 `deploy/care-evidence/` 装配、构建、验证，并准备好**本地 `main` 分支提交**；**脚本不会自动建库、不会配置 remote、不会推送，也不会开启或改写 Pages**。

> 前置条件：本机已登录 GitHub CLI（或你准备使用 GitHub 网页操作）。切勿把 token 写入任何文件。
>
> 代理说明：本机代理可能会截断 `api.github.com` 的 POST 请求。下面涉及联网的 `gh` 和 `git` 命令都加上了 `env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy` 清空代理，每条都可以直接复制执行。

---

## 0. 确认登录状态

```bash
env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
  gh auth status
```

- 如果显示已登录账号，直接看第 1 步。
- 如果尚未登录或令牌过期，先运行：

  ```bash
  env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
    gh auth login
  ```

  登录完成后再重跑上面的状态检查；确认登录后再继续建库或推送。

---

## 1. 装配与本地准备（可重复运行）

在工作区根目录执行：

```bash
bash deploy/prepare-local-repo.sh
```

脚本会依次完成以下几步：

1. 装配最新的 `deploy/care-evidence/`（如果目录里已有 `.git`，保留原来的本地提交历史）；
2. 核对装配的 `data/products.json` 可解析为非空数组、id 不重复，且与源数据完全一致；
3. 检查装配目录里没有 `.env`、压缩包或内部材料目录；
4. 在装配目录内独立执行 `python3 src/pipeline/export_products_jsonl.py`、`python3 src/build.py` 和 `python3 src/verify.py`；
5. 默认用只读的 `git fetch` 读取公开仓库当前 `main` 作为父提交，在 `deploy/care-evidence/.git` 上创建或更新 `main` 分支提交（如需完全离线测试，可加前缀 `CARE_EVIDENCE_REMOTE_URL=""`）；**不配置 remote，也不 push**；
6. 输出明确的 `PASS` / `FAIL` 和关键数量摘要。

重复执行不会丢失 `.git` 历史；文件内容没变化时也不会产生空提交。脚本不会修改全局 git 配置；如果本机缺少 git 提交身份，会报错退出并提示你补充配置。

---

## 2. 推送前快速核对

```bash
cd deploy/care-evidence
git status --porcelain
git log --oneline -3
```

预期：`git status --porcelain` 输出为空；`git log` 能看到脚本准备好的 `main` 提交。若脚本读取了远程基线，远程 `main` 会是本地历史的祖先节点，推送可直接 fast-forward。

可选检查一下有没有误追踪敏感或内部文件：

```bash
git ls-files | grep -E '(^|/)\.env($|\.)|\.zip$|skincare-discussion-pack'
```

预期同样没有输出。

---

## 3. 建公开仓库并推送

### 3.1 仓库还不存在

在 `deploy/care-evidence/` 内执行：

```bash
env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
  gh repo create care-evidence --public --source=. --remote=origin --push
```

预期：在 GitHub 上新建公开仓库 `care-evidence`，并把本地 `main` 推送上去。

### 3.2 仓库已经存在

先确认远程仓库是你要推送的目标仓库：

```bash
env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
  gh repo view <你的账号>/care-evidence
```

在 `deploy/care-evidence/` 内检查当前 remote：

```bash
git remote -v
```

若还没有 `origin`：

```bash
git remote add origin https://github.com/<你的账号>/care-evidence.git
env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
  git push -u origin main
```

若已有 `origin` 且地址无误：

```bash
env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
  git push -u origin main
```

---

## 4. 把 Pages 来源设为 GitHub Actions

工作流使用官方 `actions/deploy-pages`，需要把仓库的 Pages 构建源设为 **GitHub Actions**。

网页操作：进入仓库 **Settings → Pages → Build and deployment → Source**，选择 **GitHub Actions**。

也可以用命令行操作（把 `<你的账号>` 换成你的 GitHub 用户名）：

```bash
env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
  gh api -X POST repos/<你的账号>/care-evidence/pages -f build_type=workflow
```

如果返回 409「already enabled」，说明 Pages 已经开启，检查当前构建类型：

```bash
env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
  gh api repos/<你的账号>/care-evidence/pages --jq '.build_type'
```

预期输出：

```text
workflow
```

如果输出不是 `workflow`，可在网页 Settings 里改成 **GitHub Actions**，或用命令行更新：

```bash
env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
  gh api -X PUT repos/<你的账号>/care-evidence/pages -f build_type=workflow
```

---

## 5. 查看或重跑 Actions

推送 `main` 后会自动触发站点构建和发布。查看运行状态：

```bash
env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
  gh run list --repo <你的账号>/care-evidence --workflow=pages.yml --limit 3
```

如需手动触发一次：

```bash
env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
  gh workflow run pages.yml --repo <你的账号>/care-evidence
```

如需重跑某次失败的运行：

```bash
env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
  gh run rerun --repo <你的账号>/care-evidence <run-id>
```

运行成功后访问：

```text
https://<你的账号>.github.io/care-evidence/
```

---

## 6. 如果推送被拒绝为 non-fast-forward

看到 `non-fast-forward` 或 `fetch first` 时，**千万不要强推**。先做只读对比：

```bash
env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
  git fetch origin main
git log --oneline --graph --left-right main...origin/main
```

按下面顺序处理：

1. 如果本地 `main` 已经包含远程提交、只是本地追踪记录旧了，重新执行第 3.2 节的推送命令即可。
2. 如果远程有少量新提交、本地落后且可以快进，先快进合并再推送：

   ```bash
   git merge --ff-only origin/main
   env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
     git push -u origin main
   ```

3. 如果两边历史已经分叉，先停下来人工确认远程内容，不要使用 `--force`。在确认无误前不要继续推送。

---

## 7. 发布后页面自查

- 打开首页直接可见日常个护选购列表、8 个日用场景入口、品类筛选以及搜索／预算／参考渠道／可靠度筛选器；选同一品类的 2–4 款可打开底部对比抽屉并排核对。
- 切到顶栏「治疗／创面」分区时，列表顶部与相应详情页均置顶醒目的「非日常日用品 · 请遵医嘱或按说明书使用」提示；日常搜索和场景不会混入治疗／创面产品。
- 点开「方法与核对说明」（`about/index.html`）和任意商品详情页（`p/<id>/index.html`）都能正常访问，详情页上半区展示选购速览、「参考渠道」及下单核对三要素，下半区可展开查看研究出处与备案依据；暂缺链接的条目也有明确提示。
- 后续修改 `data/products.json` 并合入 `main` 后，等待 Actions 跑完即可自动刷新页面（流程见 `docs/update-flow.md`）。

---

## 遇到问题时怎么排查

- 登录状态报错：回到第 0 步重新登录，不要手动查找或拷贝 token。
- 建库提示仓库已存在：按第 3.2 节直接关联并推送。
- Pages 部署报错「Get Pages site failed」：先按第 4 步把 Pages 来源设为 **GitHub Actions**，再重跑 workflow。
- Actions 构建或部署失败：先查运行列表和日志：

  ```bash
  env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
    gh run list --repo <你的账号>/care-evidence --workflow=pages.yml --limit 3
  ```

  查看具体日志：

  ```bash
  env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
    gh run view --repo <你的账号>/care-evidence <run-id> --log
  ```

  确认 Pages 已启用后可重跑或重新触发：

  ```bash
  env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
    gh run rerun --repo <你的账号>/care-evidence <run-id>
  ```

  或：

  ```bash
  env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy \
    gh workflow run pages.yml --repo <你的账号>/care-evidence
  ```

- 页面访问 404：确认最近一次 Actions 运行已全部成功，且第 4 步的构建类型检查输出为 `workflow`。
- 想改站名或标语：只改 `src/config.json`，详见 `docs/site-name.md`。
