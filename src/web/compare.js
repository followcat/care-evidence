/**
 * Same-category comparison bar and side-by-side comparison drawer (2-4 items).
 * Prevents cross-category mixing and keeps sticky first-column scroll on narrow screens.
 */

import { esc } from "./render.js";
import { MAX_COMPARE, MIN_COMPARE } from "./state.js";
import { buildDetailHref } from "./url_sync.js";

function renderCompareNotice(notice) {
  if (!notice) return "";
  if (notice.type === "cat-mismatch") {
    return (
      `<div class="compare-toast" role="status" aria-live="polite">` +
      `<div class="compare-toast-text">` +
      `只能对比同一品类的商品：当前已选「${esc(
        notice.currentCatLabel
      )}」，不能把「${esc(notice.targetCatLabel)}」加进来一起比。` +
      `</div>` +
      `<div class="compare-toast-actions">` +
      `<button type="button" class="btn-chip" data-compare-replace="${esc(
        notice.targetId
      )}">清空并改选「${esc(notice.targetCatLabel)}」</button>` +
      `<button type="button" class="btn-chip-ghost" data-compare-dismiss>知道了</button>` +
      `</div>` +
      `</div>`
    );
  }
  if (notice.type === "listing-excluded") {
    return (
      `<div class="compare-toast" role="status" aria-live="polite">` +
      `<div class="compare-toast-text">` +
      `「${esc(
        notice.targetProduct
      )}」属于「购买链已验·结果待补」收录层级，功效证据待补、不作为推荐，暂不参与同品类并排对比。` +
      `</div>` +
      `<div class="compare-toast-actions">` +
      `<button type="button" class="btn-chip-ghost" data-compare-dismiss>知道了</button>` +
      `</div>` +
      `</div>`
    );
  }
  if (notice.type === "max-limit") {
    return (
      `<div class="compare-toast" role="status" aria-live="polite">` +
      `<div class="compare-toast-text">` +
      `同品类最多可同时对比 ${esc(notice.limit)} 款商品，请先移出一款再添加。` +
      `</div>` +
      `<div class="compare-toast-actions">` +
      `<button type="button" class="btn-chip-ghost" data-compare-dismiss>知道了</button>` +
      `</div>` +
      `</div>`
    );
  }
  return "";
}

function renderCompareTableRows(selectedItems, state) {
  const colHeader = selectedItems
    .map((item) => {
      const href = buildDetailHref(item.id, state);
      return (
        `<th>` +
        `<div class="compare-col-head">` +
        `<a class="compare-col-title" href="${esc(href)}">${esc(item.product)}</a>` +
        `<button type="button" class="compare-col-remove" data-compare-remove="${esc(
          item.id
        )}">移出对比</button>` +
        `</div>` +
        `</th>`
      );
    })
    .join("");

  const renderCells = (fn) =>
    selectedItems.map((item) => `<td>${fn(item)}</td>`).join("");

  const rows = [
    {
      label: "价位与参考价",
      render: (item) =>
        `<span class="badge badge-band">${esc(item.bandLabel)}</span>` +
        `<div class="compare-subline">${esc(item.price || "以商品页实时展示为准")}</div>`,
    },
    {
      label: "证据可靠度",
      render: (item) =>
        `<span class="badge badge-rel rel-${esc(item.reliability)}">${esc(
          item.reliabilityLabel
        )}</span>` +
        (item.practicalBadge
          ? ` <span class="badge badge-practical">${esc(item.practicalBadge)}</span>`
          : ""),
    },
    {
      label: "适合情况",
      render: (item) => esc(item.suit || "日常对应肤质或场景"),
    },
    {
      label: "主打作用",
      render: (item) => esc(item.role || "日常基础护理"),
    },
    {
      label: "缺点与避坑",
      render: (item) => esc(item.drawback || "暂无额外限制说明，请留意个人耐受"),
    },
    {
      label: "使用注意",
      render: (item) => esc(item.caution || "首次使用建议先局部试用，如有不适请停用"),
    },
    {
      label: "活性／配方线索",
      render: (item) => esc(item.actives || "具体全成分以国行中文包装标签为准"),
    },
    {
      label: "参考购买渠道",
      render: (item) => {
        const links = item.channels || [];
        if (!links.length) {
          return `<span class="unknown">暂未收录稳定的官方或自营参考链接</span>`;
        }
        return (
          `<div class="compare-channels">` +
          links
            .map(
              (ch) =>
                `<a class="buy-link" href="${esc(
                  ch.href
                )}" target="_blank" rel="noopener noreferrer nofollow">${esc(
                  ch.label
                )}</a>`
            )
            .join("") +
          `</div>`
        );
      },
    },
    {
      label: "详情与依据",
      render: (item) =>
        `<a class="detail-link" href="${esc(
          buildDetailHref(item.id, state)
        )}">查看完整详情与依据 →</a>`,
    },
  ];

  const bodyRows = rows
    .map(
      (row) =>
        `<tr><th scope="row">${esc(row.label)}</th>${renderCells(row.render)}</tr>`
    )
    .join("");

  return (
    `<table class="compare-table">` +
    `<thead><tr><th scope="col">对比维度</th>${colHeader}</tr></thead>` +
    `<tbody>${bodyRows}</tbody>` +
    `</table>`
  );
}

export function renderCompareUI(compareRoot, catalog, state, itemMap, catLabels) {
  if (!compareRoot) return;

  const selectedItems = state.compareIds
    .map((id) => itemMap.get(id))
    .filter(Boolean);

  document.body.classList.toggle("has-compare-bar", selectedItems.length > 0);
  document.body.classList.toggle(
    "has-compare-drawer",
    Boolean(state.compareOpen && selectedItems.length >= MIN_COMPARE)
  );

  const toastHtml = renderCompareNotice(state.compareNotice);
  if (selectedItems.length === 0) {
    compareRoot.innerHTML = toastHtml;
    return;
  }

  const catLabel =
    catLabels.get(state.compareCat) || selectedItems[0].catLabel || "同品类";
  const canOpen = selectedItems.length >= MIN_COMPARE;

  const selectedPills = selectedItems
    .map(
      (item) =>
        `<span class="compare-pill">` +
        `<span class="compare-pill-name">${esc(item.product)}</span>` +
        `<button type="button" class="compare-pill-remove" data-compare-remove="${esc(
          item.id
        )}" aria-label="移出 ${esc(item.product)}">×</button>` +
        `</span>`
    )
    .join("");

  const barHtml =
    `<section class="compare-bar" id="compare-bar" aria-label="同品类对比栏">` +
    `<div class="compare-bar-inner">` +
    `<div class="compare-bar-meta">` +
    `<strong>同品类对比 · ${esc(catLabel)}（${selectedItems.length} / ${MAX_COMPARE}）</strong>` +
    (canOpen
      ? `<span class="compare-bar-hint">点右侧按钮并排看价位、适用情景、避坑点和购买渠道</span>`
      : `<span class="compare-bar-hint">再挑 1–3 款同品类商品就能并排对比</span>`) +
    `</div>` +
    `<div class="compare-bar-pills">${selectedPills}</div>` +
    `<div class="compare-bar-actions">` +
    `<button type="button" class="btn-ghost compare-clear-btn" id="compare-clear">清空</button>` +
    `<button type="button" class="btn-primary compare-open-btn" id="compare-open"${
      canOpen ? "" : " disabled"
    }>并排对比 (${selectedItems.length})</button>` +
    `</div>` +
    `</div>` +
    `</section>`;

  let drawerHtml = "";
  if (state.compareOpen && canOpen) {
    drawerHtml =
      `<div class="compare-drawer" id="compare-drawer" role="dialog" aria-modal="true" aria-labelledby="compare-drawer-title">` +
      `<div class="compare-backdrop" data-compare-close></div>` +
      `<div class="compare-dialog">` +
      `<div class="compare-dialog-head">` +
      `<div>` +
      `<h2 id="compare-drawer-title">同品类并排对比 · ${esc(catLabel)}（${selectedItems.length} 款）</h2>` +
      `<p class="compare-dialog-sub">把同品类商品的参考价、优缺点和公开依据摆在一起对照，不做优劣排名；下单前请核对包装规格和实时价格。</p>` +
      `</div>` +
      `<button type="button" class="btn-secondary" id="compare-close" data-compare-close>关闭对比</button>` +
      `</div>` +
      `<div class="compare-table-wrap">${renderCompareTableRows(
        selectedItems,
        state
      )}</div>` +
      `<div class="compare-dialog-foot">` +
      `<span>提示：左右滑动可看完整对比列（首列维度固定）；点品名或详情链接可展开查看完整研究出处与备案线索。</span>` +
      `<button type="button" class="btn-ghost" data-compare-close>返回选购列表</button>` +
      `</div>` +
      `</div>` +
      `</div>`;
  }

  compareRoot.innerHTML = toastHtml + barHtml + drawerHtml;
}
