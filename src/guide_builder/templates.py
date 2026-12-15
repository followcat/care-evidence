"""Static HTML templates for index, about, and two-tier product detail pages."""

from __future__ import annotations

import html
from typing import Any


def h(value: Any) -> str:
    """HTML-escape text safely including quotes."""
    return html.escape("" if value is None else str(value), quote=True)


def render_index_html(catalog_index: dict[str, Any], config: dict[str, Any]) -> str:
    """Render root dist/index.html using relative paths compatible with / and /care-evidence/."""
    name = config["siteName"]
    counts = catalog_index["counts"]
    daily_cats = sum(1 for c in catalog_index["facets"]["cats"] if c["dailyCount"] > 0)

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(name)}</title>
<meta name="description" content="{h(config['siteTagline'])}">
<link rel="icon" href="data:,">
<link rel="stylesheet" href="assets/style.css">
</head>
<body data-page="index">
<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="index.html">{h(name)}</a>
    <nav class="topnav" aria-label="主导航">
      <a class="nav-link is-active" href="index.html" data-board="daily">日常选购</a>
      <a class="nav-link nav-link-rx" href="index.html?board=rx" data-board="rx">治疗／创面 <span class="nav-count">{counts['rx']}</span></a>
      <a class="nav-link" href="about/index.html">方法与核对说明</a>
    </nav>
  </div>
</header>
<main>
  <section class="hero">
    <div class="hero-top">
      <div>
        <h1>{h(name)}</h1>
        <p class="tagline">{h(config['siteTagline'])}</p>
      </div>
      <div class="hero-meta">
        <span class="pill-stat">日常个护 <strong>{counts['daily']}</strong> 款（{daily_cats} 个品类）</span>
        <span class="pill-stat">有参考购买链接 <strong>{counts['withLinks']}</strong> 款</span>
        <span class="pill-stat pill-stat-rx">治疗／创面专区 <strong>{counts['rx']}</strong> 款</span>
      </div>
    </div>
    <p class="lede" id="lede">默认展示日常洗护和护肤用品，可按场景、预算和渠道筛选；治疗与创面护理已单独分出，不会混在日常列表里。</p>
    <details class="quick-guide">
      <summary>挑选前看一眼：可靠度三档怎么看、下单核对什么（点击展开 · <a href="about/index.html">完整说明</a>）</summary>
      <div class="quick-guide-body">
        <ul>
          <li><strong>可靠度三档怎么看</strong>：「证据较扎实」代表有公开人体对照研究或特殊化妆品注册人体测试；「有一定依据」指有同系列配方测试或人体活性研究线索；「基础配方参考」主要依据成分原理、公开备案或品牌资料，挑选时重点看肤感、预算和自身耐受。</li>
          <li><strong>下单前核对三件事</strong>：站内链接只作跳转参考，不保证最终页面、实时库存或实时价格；下单前请核对包装规格与备案／特字批号、确认官方旗舰或平台自营店铺身份，并以商品页实时价为准。</li>
          <li><strong>我们不做什么</strong>：不做跨品类总分排行，不替代医生诊断，也不做「一定适合某人」的绝对断言；适合情况与避坑点都摆在台面上，留给你自己权衡。</li>
        </ul>
      </div>
    </details>
  </section>

  <div id="app" aria-live="polite">
    <p class="loading">正在载入日常选购目录…</p>
  </div>
  <div id="compare-root"></div>
</main>
<footer>
  <p>{h(config['footerNote'])}</p>
  <p class="small">当前共整理 {counts['total']} 款产品信息（含 {counts['daily']} 款日常个护、{counts['rx']} 款治疗／创面护理）。所有外链均标「{h(config['purchaseLabel'])}」，下单前请核对包装规格、店铺身份和实时价 · <a href="about/index.html">选购与核验说明</a></p>
</footer>
<script type="module" src="assets/app.js"></script>
</body>
</html>
"""


def render_about_html(catalog_index: dict[str, Any], config: dict[str, Any]) -> str:
    """Render dist/about/index.html using ../ relative paths."""
    name = config["siteName"]
    counts = catalog_index["counts"]
    reliabilities = catalog_index["facets"]["reliabilities"]
    rel_items = "".join(
        f"<li><strong>{h(item['label'])}</strong>：{h(item['desc'])}</li>"
        for item in reliabilities
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>选购与核验说明 · {h(name)}</title>
<meta name="description" content="了解可靠度三档口径、下单前核对三要素与治疗／创面隔离说明">
<link rel="icon" href="data:,">
<link rel="stylesheet" href="../assets/style.css">
</head>
<body data-page="about">
<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="../index.html">{h(name)}</a>
    <nav class="topnav" aria-label="主导航">
      <a class="nav-link" href="../index.html">返回日常选购</a>
      <a class="nav-link nav-link-rx" href="../index.html?board=rx">治疗／创面 <span class="nav-count">{counts['rx']}</span></a>
    </nav>
  </div>
</header>
<main class="about-page">
  <p class="crumbs"><a href="../index.html">首页</a> / 选购与核验说明</p>
  <h1>选购与核验说明</h1>
  <p class="lede">这里把公开的研究文献、药监备案信息和主流购买渠道整理成好读的日用选购参考（当前共收录 {counts['total']} 款，其中日常个护 {counts['daily']} 款、治疗／创面护理 {counts['rx']} 款）。</p>

  <section class="panel" id="reliability">
    <h2>一、可靠度三档是怎么分的</h2>
    <p>为了让挑选时一眼看清依据强弱，站内把公开研究和备案支撑分成了三档：</p>
    <ul class="about-list">
      {rel_items}
    </ul>
    <p class="note">补充说明：部分商品还带有「基础用途优选」「条件适用」等实用评估小标，只代表已有专项整理结论；没有这个标记，不等于产品不好或不能买。想查具体出处时，可以点进详情页底部的「公开研究、备案与评估依据」折叠区查看。站内不做防晒、洁面、牙膏等跨品类总分排名。</p>
  </section>

  <section class="panel" id="check">
    <h2>二、购买渠道与下单前核对三要素</h2>
    <p>站内整理的京东、天猫、官网与跨境链接统一标为「{h(config['purchaseLabel'])}」，只作跳转线索参考，<strong>不代表对跳转后最终落点、实时库存、配送范围或促销价格的担保</strong>。</p>
    <ol class="about-list">
      <li><strong>核对包装规格与备案批号</strong>：区分容量（如 40ml 与 50ml、单瓶与多件装）及国产／进口备案或特殊化妆品批号（例如防晒、防脱产品需核对国妆特字／特进字）。</li>
      <li><strong>确认店铺与会员身份</strong>：优先核验品牌官方旗舰店、平台自营店或大药房自营身份；少数平台会员门槛渠道（如 1号会员店）或区域即时零售渠道会受会员资格与所在地区库存限制。</li>
      <li><strong>以商品页实时价和说明为准</strong>：页内价格区间与参考价仅作预算对比参考，实际到手价与活动规格请以平台实时结算页为准。</li>
    </ol>
  </section>

  <section class="panel" id="rx-boundary">
    <h2>三、为什么把「治疗／创面」单独隔离</h2>
    <p>当前收录的 <strong>{counts['rx']}</strong> 款治疗／创面产品包含医用敷料（械字号）、国药准字洗剂、高浓度尿素软膏及特定皮炎／湿疹护理品。这类产品有明确的医疗器械适用范围、用药周期或不良反应注意，不应和日常保湿、洁面、沐浴产品混在一起挑选。</p>
    <p class="note">所以首页日常搜索和常见场景入口默认不会混入这类产品；切到「治疗／创面」专区或打开相应详情页时，顶部都会置顶提示：请遵医嘱或按说明书使用。</p>
  </section>

  <section class="panel" id="honesty">
    <h2>四、内容与合规边界</h2>
    <ul class="about-list">
      <li>不虚构临床疗效，不把品牌宣传语或消费者自评当作本品的独立对照试验证据。</li>
      <li>不做个人肤质唯一适配或绝对推荐断言；每个人的肤质、头皮状态和耐受差异很大，页面只列出适用情景与已知缺点供权衡。</li>
      <li>非特殊化妆品备案的普通护肤品，不作美白、祛斑或医疗功效宣称；具体法规属性以商品中文标签及国家药监局公开备案信息为准。</li>
    </ul>
  </section>

  <div class="about-actions">
    <a class="btn-primary" href="../index.html">回到日常选购指南</a>
    <a class="btn-secondary" href="../index.html?board=rx">前往治疗／创面专区</a>
  </div>
</main>
<footer>
  <p>{h(config['footerNote'])}</p>
  <p class="small">当前共整理 {counts['total']} 款产品信息，由商品公开数据构建生成。</p>
</footer>
</body>
</html>
"""


def render_detail_html(vm: dict[str, Any], config: dict[str, Any]) -> str:
    """Render two-tier dist/p/<id>/index.html using ../../ relative paths."""
    name = config["siteName"]
    purchase_label = config["purchaseLabel"]
    back_href = f"../../index.html?board={h(vm['board'])}&cat={h(vm['cat'])}"

    rx_banner = ""
    if vm["isRx"]:
        rx_banner = (
            '<div class="rx-alert" role="note">'
            "<strong>非日常日用品 · 请遵医嘱或按说明书使用</strong>"
            "<p>这款产品归类为治疗／创面护理用途，不建议当作普通日用护肤或洗护品长期日常使用。购买和使用前请核对医疗器械注册证、药品说明书，或先咨询医生。</p>"
            "</div>"
        )

    practical_html = (
        f'<span class="badge badge-practical">{h(vm["practicalBadge"])}</span>'
        if vm["practicalBadge"]
        else ""
    )
    board_badge_cls = "badge badge-rx" if vm["isRx"] else "badge badge-board"

    # v32 L1 listing-pending: an independent, visually distinct badge so the
    # record can never be mistaken for a qualified recommendation (AD-63).
    listing_badge_html = ""
    listing_notice_html = ""
    if vm.get("listingNotice"):
        ln = vm["listingNotice"]
        listing_badge_html = (
            f'<span class="badge badge-listing-tier">'
            f'<span class="listing-badge-main">{h(ln["badgeText"])}</span>'
            f'<span class="listing-badge-sub">{h(ln["badgeSubtext"])}</span>'
            f"</span>"
        )
        listing_notice_html = (
            '<div class="listing-notice" role="note">'
            f'<strong>{h(ln["badgeText"])}</strong>'
            f'<p>{h(ln["publicNotice"])}</p>'
            '<p class="listing-notice-sub">购买链四门（合规渠道、逐字备案、正装单件、价格锚点）已逐门核验闭合；'
            "功效层面的公开结果证据仍在补齐中，本条信息不构成功效推荐。</p>"
            "</div>"
        )

    # v32 C: sunscreen regulator-endpoint anchor label, fail-closed to
    # cat=sunscreen with a special certificate and structured SPF/PFA label.
    regulator_html = ""
    regulator_evidence_field = ""
    if vm.get("regulatorAnchorLabel"):
        regulator_html = (
            '<div class="regulator-note" role="note">'
            f'<strong>{h(vm["regulatorAnchorLabel"])}</strong>'
            "<p>该防晒品以特殊化妆品注册证及包装标签标注的 SPF/PFA 值作为结果证据终点，"
            "属于监管终点证据，并非独立人体临床试验结论。</p>"
            "</div>"
        )
        regulator_evidence_field = (
            '<div class="field"><dt>结果证据终点</dt><dd>'
            f'{h(vm["regulatorAnchorLabel"])}（特殊化妆品注册证 + 标签 SPF/PFA，非独立人体试验）</dd></div>'
        )

    listing_anchor_field = ""
    if vm.get("listingNotice"):
        status_text = "待补" if vm.get("listingAnchorStatus") == "pending" else "暂不可得"
        listing_anchor_field = (
            '<div class="field"><dt>结果证据状态</dt><dd>'
            f'功效证据{h(status_text)}（购买链四门已闭合，结果级公开证据待补，不作为推荐）</dd></div>'
        )

    if vm["channels"]:
        links_html = "".join(
            f'<li>'
            f'<span class="ch-group">{h(ch["groupLabel"])}</span>'
            f'<a class="buy-btn" href="{h(ch["href"])}" rel="noopener noreferrer nofollow" target="_blank">{h(ch["label"])}</a>'
            f'<span class="tag">{h(purchase_label)}</span>'
            f"</li>"
            for ch in vm["channels"]
        )
        buy_block = f'<ul class="buylist">{links_html}</ul>'
    else:
        buy_block = '<p class="unknown">暂未收录稳定的官方或平台自营参考链接，如需购买请先到品牌官方旗舰店或药房自营渠道核实。</p>'

    buy_note_html = (
        f'<p class="buy-note"><strong>规格与渠道提示：</strong>{h(vm["buyNote"])}</p>'
        if vm["buyNote"]
        else ""
    )

    ev = vm["evidenceSummary"]
    e_text = f"7 级中的第 {ev['eLevel']} 级" if ev["eLevel"] is not None else "证据层级待核"
    s_text = f"{ev['score']} / 13 分" if ev["score"] is not None else "待核"

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(vm['product'])} · {h(name)}</title>
<meta name="description" content="{h(vm['catLabel'])} · {h(vm['reliabilityLabel'])} · {h(vm['role'])}">
<link rel="icon" href="data:,">
<link rel="stylesheet" href="../../assets/style.css">
</head>
<body data-page="detail">
<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="../../index.html">{h(name)}</a>
    <nav class="topnav" aria-label="详情页导航">
      <a class="nav-link" id="back-to-list" href="{back_href}">返回选购列表</a>
      <a class="nav-link" href="../../about/index.html">选购与核验说明</a>
    </nav>
  </div>
</header>
<main class="detail">
  <section class="decision-zone" aria-label="选购决策信息">
    {rx_banner}
    <p class="crumbs">
      <a href="../../index.html">首页</a> /
      <a href="../../index.html?board={h(vm['board'])}">{h(vm['boardLabel'])}</a> /
      <a href="{back_href}">{h(vm['catLabel'])}</a>
    </p>
    <h1>{h(vm['product'])}</h1>
    <div class="detail-badges">
      <span class="badge badge-cat">{h(vm['catLabel'])}</span>
      <span class="{board_badge_cls}">{h(vm['boardLabel'])}</span>
      <span class="badge badge-band">{h(vm['bandLabel'])}</span>
      <span class="badge badge-rel rel-{h(vm['reliability'])}">{h(vm['reliabilityLabel'])}</span>
      {practical_html}
      {listing_badge_html}
    </div>
    <p class="reliability-note">{h(vm['reliabilityDesc'])}</p>
    {listing_notice_html}
    {regulator_html}

    <section class="panel decision-panel">
      <h2>选购速览</h2>
      <dl class="fields">
        <div class="field"><dt>适合情况</dt><dd>{h(vm['suit'])}</dd></div>
        <div class="field"><dt>主打作用</dt><dd>{h(vm['role'])}</dd></div>
        <div class="field"><dt>参考价位</dt><dd>{h(vm['bandLabel'])} · {h(vm['price'])}</dd></div>
        <div class="field"><dt>缺点与限制</dt><dd>{h(vm['drawback'])}</dd></div>
        <div class="field"><dt>使用注意</dt><dd>{h(vm['caution'])}</dd></div>
      </dl>
    </section>

    <section class="panel buy-panel">
      <h2>去哪里买（{h(purchase_label)}）</h2>
      {buy_block}
      {buy_note_html}
      <div class="checkout-checklist">
        <strong>下单前核对三要素：</strong>
        <span>① 核对包装规格、容量与备案／特字批号；② 确认官方旗舰或平台自营店铺身份；③ 跳转链接只作参考线索，不保证最终落点、实时库存或实时价，请以商品页实时展示为准。</span>
        <a href="../../about/index.html#check">核对方法说明</a>
      </div>
    </section>

    <div class="detail-actions">
      <a class="btn-secondary" id="back-to-list-btn" href="{back_href}">返回同类选购列表</a>
      <a class="btn-ghost" href="../../index.html">回到全站日常指南</a>
    </div>
  </section>

  <section class="evidence-zone" aria-label="公开研究与备案依据">
    <details class="evidence-details">
      <summary>公开研究、备案与评估依据（点击展开核查）</summary>
      <div class="evidence-body">
        <dl class="fields">
          <div class="field"><dt>活性／配方线索</dt><dd>{h(vm['actives'])}</dd></div>
          <div class="field"><dt>主要评估指标与测法</dt><dd>{h(vm['endpoint'])}</dd></div>
          {regulator_evidence_field}
          {listing_anchor_field}
          <div class="field"><dt>公开研究与出处</dt><dd>{h(vm['cites'])}</dd></div>
          <div class="field"><dt>合规／备案线索</dt><dd>{h(vm['official'])}</dd></div>
          <div class="field"><dt>渠道与来源说明</dt><dd>{h(vm['channelNote'])}</dd></div>
        </dl>

        <div class="eval-explain">
          <h3>证据确定性与评估依据说明</h3>
          <dl class="fields">
            <div class="field"><dt>证据确定性层级</dt><dd>{h(vm['reliabilityLabel'])}（{h(e_text)}，{h(ev['verdictPlain'])}）</dd></div>
            <div class="field"><dt>历史参考分与组成</dt><dd>综合参考分 {h(s_text)}（{h(ev['breakdown'])}）——只反映公开研究的可核查程度，不做跨品类优劣排名，也不等于更值得买。</dd></div>
            <div class="field"><dt>依据说明</dt><dd>{h(ev['grade'])}</dd></div>
            <div class="field"><dt>实用选购评估</dt><dd>{h(ev['pExplain'])}</dd></div>
            <div class="field"><dt>差异化研究信号</dt><dd>{h(ev['dExplain'])}</dd></div>
            <div class="field"><dt>条目标识</dt><dd class="mono">{h(vm['id'])}</dd></div>
          </dl>
        </div>
      </div>
    </details>
  </section>
</main>
<footer>
  <p>{h(config['footerNote'])}</p>
  <p class="small"><a href="../../about/index.html">查看可靠度分档与购买核对说明</a></p>
</footer>
<script type="module">import {{ restoreDetailBackLinks }} from "../../assets/url_sync.js"; restoreDetailBackLinks();</script>
</body>
</html>
"""
