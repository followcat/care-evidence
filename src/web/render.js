/**
 * Consumer catalog rendering: top navigation state, scenes, category pills,
 * filter toolbar, active chips, progressive category groups, and decision cards.
 */

import { SORT_OPTIONS } from "./filters.js";
import { FLAT_PAGE_LIMIT, INITIAL_GROUP_LIMIT, hasActiveFilter } from "./state.js";
import { buildDetailHref } from "./url_sync.js";

export function esc(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[ch]));
}

export function renderTopNavState(state) {
  const navLinks = document.querySelectorAll(".topnav [data-board]");
  navLinks.forEach((link) => {
    const targetBoard = link.getAttribute("data-board");
    const active = targetBoard === state.board;
    link.classList.toggle("is-active", active);
    if (active) {
      link.setAttribute("aria-current", "page");
    } else {
      link.removeAttribute("aria-current");
    }
  });
}

function renderCatButtonsInner(catalog, state, catCounts) {
  const boardCats = (catalog.facets.cats || []).filter((c) =>
    state.board === "daily" ? c.dailyCount > 0 : c.rxCount > 0
  );
  const allLabel = state.board === "daily" ? "全部日常品类" : "全部治疗／创面";
  const parts = [
    `<button class="choice cat-pill" type="button" data-cat="__all__" aria-pressed="${
      state.cat === "__all__"
    }">${allLabel}<small>${catCounts.total} 款</small></button>`,
  ];

  for (const c of boardCats) {
    const cnt = catCounts.counts.get(c.id) || 0;
    const isSelected = state.cat === c.id;
    const dimClass = cnt === 0 && !isSelected ? " is-zero" : "";
    parts.push(
      `<button class="choice cat-pill${dimClass}" type="button" data-cat="${esc(
        c.id
      )}" aria-pressed="${isSelected}">${esc(c.label)}<small>${cnt} 款</small></button>`
    );
  }
  return parts.join("");
}

export function updateCategoryCountsInPlace(catalog, state, catCounts) {
  const container = document.getElementById("cat-choices");
  if (container) {
    container.innerHTML = renderCatButtonsInner(catalog, state, catCounts);
  }
}

function renderTopControls(catalog, state, catCounts) {
  const counts = catalog.counts;
  const boardBar =
    `<div class="board-bar" role="tablist" aria-label="选购分区">` +
    `<button class="board-tab" type="button" role="tab" data-board="daily" aria-selected="${
      state.board === "daily"
    }" aria-pressed="${state.board === "daily"}">` +
    `日常个护选购 <small>${counts.daily} 款</small></button>` +
    `<button class="board-tab board-tab-rx" type="button" role="tab" data-board="rx" aria-selected="${
      state.board === "rx"
    }" aria-pressed="${state.board === "rx"}">` +
    `治疗／创面专区 <small>${counts.rx} 款</small></button>` +
    `</div>`;

  const rxBanner =
    state.board === "rx"
      ? `<div class="rx-alert rx-alert-list" role="note">` +
        `<div class="rx-alert-copy">` +
        `<strong>非日常日用品 · 请遵医嘱或按说明书使用</strong>` +
        `<p>本专区收录医用敷料、药字号洗剂及特定治疗护理品，已与日常洗护和护肤用品分开存放，不会出现在日常搜索和场景入口里，不建议当作普通日用品长期自用。</p>` +
        `</div>` +
        `<button class="btn-secondary rx-back-btn" type="button" data-board="daily">返回日常选购</button>` +
        `</div>`
      : "";

  let sceneSection = "";
  if (state.board === "daily") {
    const sceneButtons = (catalog.facets.scenes || [])
      .map((sc) => {
        const active = state.scene === sc.id;
        return (
          `<button class="choice scene-pill" type="button" data-scene="${esc(
            sc.id
          )}" aria-pressed="${active}">` +
          `<span class="scene-name">${esc(sc.label)}</span>` +
          `<small>${esc(sc.subtitle)} · ${sc.count} 款</small>` +
          `</button>`
        );
      })
      .join("");
    sceneSection =
      `<section class="step scene-step" aria-label="常见日常场景">` +
      `<div class="step-head"><h2>常见日常场景</h2><span class="step-hint">点选需求快速筛选（仅含日常个护）</span></div>` +
      `<div class="choices choices-scroll">${sceneButtons}</div>` +
      `</section>`;
  }

  const catSection =
    `<section class="step cat-step" aria-label="按品类筛选">` +
    `<div class="step-head"><h2>按品类筛选</h2><span class="step-hint">同品类可选 2–4 款加入底部对比</span></div>` +
    `<div class="choices choices-scroll" id="cat-choices">${renderCatButtonsInner(
      catalog,
      state,
      catCounts
    )}</div>` +
    `</section>`;

  return boardBar + rxBanner + sceneSection + catSection;
}

function renderToolbar(catalog, state) {
  const facets = catalog.facets || {};
  const buildOpts = (list, current, allLabel) => {
    const out = [`<option value="">${esc(allLabel)}</option>`];
    for (const item of list || []) {
      out.push(
        `<option value="${esc(item.id)}"${current === item.id ? " selected" : ""}>${esc(
          item.label
        )}</option>`
      );
    }
    return out.join("");
  };

  const sortOpts = SORT_OPTIONS.map(
    (opt) =>
      `<option value="${esc(opt.id)}"${state.sort === opt.id ? " selected" : ""}>${esc(
        opt.label
      )}</option>`
  ).join("");

  return (
    `<div class="toolbar" role="search" aria-label="筛选与搜索">` +
    `<label class="grow">搜索品名 / 品牌 / 成分 / 场景` +
    `<input id="q" type="search" placeholder="如：防晒、神经酰胺、含氟、敏肌、京东" value="${esc(
      state.q
    )}" autocomplete="off">` +
    `</label>` +
    `<label>参考预算<select id="band">${buildOpts(
      facets.bands,
      state.band,
      "全部预算"
    )}</select></label>` +
    `<label>参考渠道<select id="channel">${buildOpts(
      facets.channels,
      state.channel,
      "全部渠道"
    )}</select></label>` +
    `<label>证据可靠度<select id="rel">${buildOpts(
      facets.reliabilities,
      state.rel,
      "全部可靠度"
    )}</select></label>` +
    renderTierFilter(facets, state) +
    `<label>排序方式<select id="sort">${sortOpts}</select></label>` +
    `<button class="reset" type="button" id="reset">清空条件</button>` +
    `</div>`
  );
}

function renderTierFilter(facets, state) {
  // The independent L1 filter stays on the daily board only: L1 records never
  // enter the rx partition.  When the catalog has no L1 record the control is
  // still rendered (empty option) so the toolbar layout stays stable.
  if (state.board !== "daily") return "";
  const tierFacets = (facets.listingTiers || [])[0];
  const count = tierFacets && tierFacets.count ? tierFacets.count : 0;
  const label = tierFacets ? tierFacets.label : "购买链已验·结果待补";
  return (
    `<label>收录层级<select id="listing-tier" aria-label="按收录层级筛选">` +
    `<option value="">全部收录层级</option>` +
    `<option value="listing_pending"${
      state.listingTier === "listing_pending" ? " selected" : ""
    }>${esc(label)}（${count} 款）</option>` +
    `</select></label>`
  );
}

function renderActiveFilterChips(catalog, state) {
  const facets = catalog.facets || {};
  const chips = [];
  const labelLookup = (list, id) => {
    const hit = (list || []).find((x) => x.id === id);
    return hit ? hit.label : id;
  };

  if (state.board === "daily" && state.scene) {
    chips.push({
      key: "scene",
      text: `场景：${labelLookup(facets.scenes, state.scene)}`,
    });
  }
  if (state.cat && state.cat !== "__all__") {
    chips.push({
      key: "cat",
      text: `品类：${labelLookup(facets.cats, state.cat)}`,
    });
  }
  if (state.band) {
    chips.push({
      key: "band",
      text: `预算：${labelLookup(facets.bands, state.band)}`,
    });
  }
  if (state.channel) {
    chips.push({
      key: "channel",
      text: `渠道：${labelLookup(facets.channels, state.channel)}`,
    });
  }
  if (state.rel) {
    chips.push({
      key: "rel",
      text: `可靠度：${labelLookup(facets.reliabilities, state.rel)}`,
    });
  }
  if (state.listingTier) {
    const tierFacet = (facets.listingTiers || []).find(
      (t) => t.id === state.listingTier
    );
    chips.push({
      key: "tier",
      text: `收录层级：${tierFacet ? tierFacet.label : state.listingTier}`,
    });
  }
  if (state.q) {
    chips.push({
      key: "q",
      text: `关键词：${state.q}`,
    });
  }
  if (state.sort && state.sort !== "default") {
    chips.push({
      key: "sort",
      text: `排序：${labelLookup(SORT_OPTIONS, state.sort)}`,
    });
  }

  if (!chips.length) return "";

  const chipHtml = chips
    .map(
      (c) =>
        `<button type="button" class="filter-chip" data-clear-filter="${esc(
          c.key
        )}">${esc(c.text)} <span aria-hidden="true">×</span></button>`
    )
    .join("");

  return `<div class="active-filters" aria-label="当前已选条件"><span class="active-label">已选条件：</span>${chipHtml}<button type="button" class="filter-chip-clear" id="clear-all-chips">清空全部</button></div>`;
}

export function renderCardHtml(rec, state) {
  const detailHref = buildDetailHref(rec.id, state);
  const relCls = `badge badge-rel rel-${esc(rec.reliability)}`;
  const practical = rec.practicalBadge
    ? `<span class="badge badge-practical">${esc(rec.practicalBadge)}</span>`
    : "";
  const listingBadge = rec.listingTier
    ? `<span class="badge badge-listing-tier"><span class="listing-badge-main">${esc(
        rec.listingBadgeText || "购买链已验·结果待补"
      )}</span><span class="listing-badge-sub">${esc(
        rec.listingBadgeSubtext || "不作为功效推荐"
      )}</span></span>`
    : "";
  const rxBadge =
    rec.board === "rx"
      ? `<span class="badge badge-rx">治疗／创面</span>`
      : "";

  const links = rec.channels || [];
  const buyHtml = links.length
    ? `<div class="buys"><span class="tag">参考渠道</span>${links
        .slice(0, 4)
        .map(
          (ch) =>
            `<a class="buy-link" href="${esc(
              ch.href
            )}" target="_blank" rel="noopener noreferrer nofollow">${esc(
              ch.label
            )}</a>`
        )
        .join("")}</div>`
    : `<div class="buys"><span class="unknown">暂未收录稳定的官方或自营参考链接</span></div>`;

  const isSelected = state.compareIds.includes(rec.id);
  // L1 listing-pending records are excluded from the comparison drawer
  // (AD-63 9-7): the card shows the non-recommendation hint instead.
  const compareActionHtml = rec.listingTier
    ? `<span class="compare-excluded" title="结果证据待补，暂不参与同品类对比">结果证据待补 · 暂不参与对比</span>`
    : `<button type="button" class="compare-toggle" data-compare-toggle="${esc(
        rec.id
      )}" aria-pressed="${isSelected}">${
        isSelected ? "✓ 已选对比" : "+ 加入对比"
      }</button>`;

  const cardTierClass = rec.listingTier ? ` card-listing-pending` : "";
  return (
    `<li class="card${isSelected ? " is-compared" : ""}${cardTierClass}" data-id="${esc(rec.id)}">` +
    `<div class="card-head">` +
    `<a class="pname" href="${esc(detailHref)}">${esc(rec.product)}</a>` +
    `<div class="card-badges">` +
    rxBadge +
    `<span class="badge badge-cat">${esc(rec.catLabel)}</span>` +
    `<span class="badge badge-band">${esc(rec.bandLabel)}</span>` +
    `<span class="${relCls}">${esc(rec.reliabilityLabel)}</span>` +
    practical +
    listingBadge +
    `</div>` +
    `</div>` +
    `<p class="card-price">参考价：${esc(rec.price || rec.bandLabel)}</p>` +
    `<p class="card-line"><strong>适合：</strong>${esc(
      rec.suit || "日常对应肤质或场景"
    )}</p>` +
    `<p class="card-line"><strong>作用：</strong>${esc(
      rec.role || "日常基础护理"
    )}</p>` +
    `<p class="card-line muted"><strong>避坑：</strong>${esc(
      rec.drawback || "请留意个人肤感与耐受"
    )}</p>` +
    `<div class="card-foot">` +
    buyHtml +
    `<div class="card-actions">` +
    compareActionHtml +
    `<a class="detail-link" href="${esc(detailHref)}">查看详情与依据 →</a>` +
    `</div>` +
    `</div>` +
    `</li>`
  );
}

export function renderListRegionHtml(catalog, state, filtered) {
  const chipsHtml = renderActiveFilterChips(catalog, state);
  const countPrefix = `<p class="result-count">当前共找到 <strong>${filtered.length}</strong> 款`;

  if (!filtered.length) {
    return (
      chipsHtml +
      countPrefix +
      `</p>` +
      `<div class="empty">` +
      `<p>没有找到符合这些条件的商品，试试换个关键词，或放宽预算和渠道限制。</p>` +
      `<button type="button" class="btn-secondary" id="empty-reset">清空筛选条件</button>` +
      `</div>`
    );
  }

  if (state.board === "daily" && state.cat === "__all__" && !hasActiveFilter(state)) {
    const groups = new Map();
    for (const item of filtered) {
      if (!groups.has(item.cat)) groups.set(item.cat, []);
      groups.get(item.cat).push(item);
    }

    const sections = [];
    for (const c of catalog.facets.cats || []) {
      const list = groups.get(c.id);
      if (!list || !list.length) continue;
      const expanded = Boolean(state.expandedCats[c.id]);
      const visible = expanded ? list : list.slice(0, INITIAL_GROUP_LIMIT);

      let footerAction = "";
      if (list.length > INITIAL_GROUP_LIMIT) {
        footerAction = expanded
          ? `<div class="group-more"><button class="btn-secondary" type="button" data-collapse-cat="${esc(
              c.id
            )}">收起「${esc(c.label)}」</button><button class="btn-ghost" type="button" data-cat="${esc(
              c.id
            )}">仅看本类 ${list.length} 款 →</button></div>`
          : `<div class="group-more"><button class="btn-secondary" type="button" data-expand-cat="${esc(
              c.id
            )}">展开「${esc(c.label)}」全部 ${list.length} 款</button></div>`;
      }

      sections.push(
        `<section class="cat-group" data-group-cat="${esc(c.id)}">` +
          `<div class="group-head">` +
          `<h3 class="group-title">${esc(c.label)} <span>${list.length} 款</span></h3>` +
          `<button class="group-focus-link" type="button" data-cat="${esc(
            c.id
          )}">只看本类 →</button>` +
          `</div>` +
          `<ul class="list">${visible.map((r) => renderCardHtml(r, state)).join("")}</ul>` +
          footerAction +
          `</section>`
      );
    }

    return (
      chipsHtml +
      countPrefix +
      `（按品类分组展示，每组先列出前 ${INITIAL_GROUP_LIMIT} 款，可展开全部或加入同品类对比）</p>` +
      sections.join("")
    );
  }

  const visibleFlat = state.showAll ? filtered : filtered.slice(0, FLAT_PAGE_LIMIT);
  const moreFlat =
    !state.showAll && filtered.length > FLAT_PAGE_LIMIT
      ? `<div class="group-more"><button class="btn-secondary" type="button" id="show-all-flat">展开剩余 ${
          filtered.length - FLAT_PAGE_LIMIT
        } 款（共 ${filtered.length} 款）</button></div>`
      : "";

  return (
    chipsHtml +
    countPrefix +
    `</p>` +
    `<ul class="list">${visibleFlat.map((r) => renderCardHtml(r, state)).join("")}</ul>` +
    moreFlat
  );
}

export function renderAppShell(appEl, ledeEl, catalog, state, filtered, catCounts) {
  renderTopNavState(state);
  if (ledeEl) {
    ledeEl.textContent =
      state.board === "rx"
        ? "当前为治疗／创面专区（非日常日用品，请遵医嘱或按说明书使用）。"
        : "默认展示日常洗护和护肤用品，可按场景、预算和渠道筛选；治疗与创面护理已单独分出，不会混在日常列表里。";
  }

  appEl.innerHTML =
    renderTopControls(catalog, state, catCounts) +
    renderToolbar(catalog, state) +
    `<div id="list-region">${renderListRegionHtml(catalog, state, filtered)}</div>`;
}

export function renderListRegionInPlace(catalog, state, filtered, catCounts) {
  updateCategoryCountsInPlace(catalog, state, catCounts);
  const region = document.getElementById("list-region");
  if (region) {
    region.innerHTML = renderListRegionHtml(catalog, state, filtered);
  }
}

export function syncCardCompareButtons(state) {
  const selectedSet = new Set(state.compareIds);
  document.querySelectorAll(".card[data-id]").forEach((card) => {
    const id = card.getAttribute("data-id");
    const isSelected = selectedSet.has(id);
    card.classList.toggle("is-compared", isSelected);
    const btn = card.querySelector("[data-compare-toggle]");
    if (btn) {
      btn.setAttribute("aria-pressed", String(isSelected));
      btn.textContent = isSelected ? "✓ 已选对比" : "+ 加入对比";
    }
  });
}
