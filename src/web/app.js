/**
 * Entry point for the consumer-oriented skincare & personal care shopping guide.
 * Loads dist/data/catalog-index.json with zero external runtime dependencies.
 */

import { renderCompareUI } from "./compare.js";
import { computeContextualCatCounts, filterAndSortItems } from "./filters.js";
import {
  esc,
  renderAppShell,
  renderListRegionInPlace,
  syncCardCompareButtons,
} from "./render.js";
import {
  MIN_COMPARE,
  clearCompare,
  clearFilters,
  createInitialState,
  replaceCompareWithItem,
  toggleCompareItem,
} from "./state.js";
import { readStateFromUrl, syncUrlFromState } from "./url_sync.js";

const appEl = document.getElementById("app");
const ledeEl = document.getElementById("lede");
let compareRoot = document.getElementById("compare-root");
if (!compareRoot && appEl && appEl.parentNode) {
  compareRoot = document.createElement("div");
  compareRoot.id = "compare-root";
  appEl.parentNode.insertBefore(compareRoot, appEl.nextSibling);
}

const state = createInitialState();
let catalog = null;
let items = [];
let itemMap = new Map();
let catLabels = new Map();
let isComposingSearch = false;

function refreshAll() {
  if (!catalog) return;
  const filtered = filterAndSortItems(items, state);
  const catCounts = computeContextualCatCounts(items, state);
  renderAppShell(appEl, ledeEl, catalog, state, filtered, catCounts);
  renderCompareUI(compareRoot, catalog, state, itemMap, catLabels);
}

function refreshListOnly() {
  if (!catalog) return;
  const filtered = filterAndSortItems(items, state);
  const catCounts = computeContextualCatCounts(items, state);
  renderListRegionInPlace(catalog, state, filtered, catCounts);
  syncCardCompareButtons(state);
}

function refreshCompareOnly() {
  if (!catalog) return;
  syncCardCompareButtons(state);
  renderCompareUI(compareRoot, catalog, state, itemMap, catLabels);
}

function switchBoard(nextBoard) {
  const normalized = nextBoard === "rx" ? "rx" : "daily";
  if (normalized === state.board) return;
  state.board = normalized;
  clearFilters(state);
  clearCompare(state);
  syncUrlFromState(state);
  refreshAll();
}

function bindEvents() {
  document.addEventListener("click", (ev) => {
    const topNavBoard = ev.target.closest(".topnav [data-board]");
    if (topNavBoard) {
      ev.preventDefault();
      switchBoard(topNavBoard.getAttribute("data-board"));
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  });

  appEl.addEventListener("click", (ev) => {
    const boardBtn = ev.target.closest("[data-board]");
    if (boardBtn) {
      switchBoard(boardBtn.getAttribute("data-board"));
      return;
    }

    const sceneBtn = ev.target.closest("[data-scene]");
    if (sceneBtn) {
      const sc = sceneBtn.getAttribute("data-scene") || "";
      state.scene = state.scene === sc ? "" : sc;
      state.cat = "__all__";
      state.showAll = false;
      syncUrlFromState(state);
      refreshAll();
      return;
    }

    const catBtn = ev.target.closest("[data-cat]");
    if (catBtn) {
      const nextCat = catBtn.getAttribute("data-cat") || "__all__";
      state.cat = nextCat;
      state.showAll = false;
      if (nextCat !== "__all__") {
        const afterCat = filterAndSortItems(items, state);
        if (afterCat.length === 0 && state.scene) {
          state.scene = "";
        }
      }
      syncUrlFromState(state);
      refreshAll();
      return;
    }

    const expBtn = ev.target.closest("[data-expand-cat]");
    if (expBtn) {
      const cid = expBtn.getAttribute("data-expand-cat");
      if (cid) {
        state.expandedCats[cid] = true;
        refreshListOnly();
      }
      return;
    }

    const colBtn = ev.target.closest("[data-collapse-cat]");
    if (colBtn) {
      const cid = colBtn.getAttribute("data-collapse-cat");
      if (cid) {
        delete state.expandedCats[cid];
        refreshListOnly();
      }
      return;
    }

    if (ev.target.closest("#show-all-flat")) {
      state.showAll = true;
      refreshListOnly();
      return;
    }

    const clearChip = ev.target.closest("[data-clear-filter]");
    if (clearChip) {
      const key = clearChip.getAttribute("data-clear-filter");
      if (key === "cat") state.cat = "__all__";
      else if (key === "scene") state.scene = "";
      else if (key === "band") state.band = "";
      else if (key === "channel") state.channel = "";
      else if (key === "rel") state.rel = "";
      else if (key === "tier") state.listingTier = "";
      else if (key === "q") state.q = "";
      else if (key === "sort") state.sort = "default";
      state.showAll = false;
      syncUrlFromState(state);
      refreshAll();
      return;
    }

    if (
      ev.target.closest("#reset") ||
      ev.target.closest("#clear-all-chips") ||
      ev.target.closest("#empty-reset")
    ) {
      clearFilters(state);
      syncUrlFromState(state);
      refreshAll();
      return;
    }

    const cmpToggle = ev.target.closest("[data-compare-toggle]");
    if (cmpToggle) {
      const pid = cmpToggle.getAttribute("data-compare-toggle");
      const item = itemMap.get(pid);
      toggleCompareItem(state, item, catLabels);
      syncUrlFromState(state);
      refreshCompareOnly();
    }
  });

  appEl.addEventListener("compositionstart", (ev) => {
    if (ev.target && ev.target.id === "q") {
      isComposingSearch = true;
    }
  });

  appEl.addEventListener("compositionend", (ev) => {
    if (ev.target && ev.target.id === "q") {
      isComposingSearch = false;
      state.q = ev.target.value.trim();
      state.showAll = false;
      syncUrlFromState(state);
      refreshListOnly();
    }
  });

  appEl.addEventListener("input", (ev) => {
    if (ev.target && ev.target.id === "q") {
      if (isComposingSearch) return;
      state.q = ev.target.value.trim();
      state.showAll = false;
      syncUrlFromState(state);
      refreshListOnly();
    }
  });

  appEl.addEventListener("change", (ev) => {
    const id = ev.target && ev.target.id;
    if (id === "band") state.band = ev.target.value;
    else if (id === "channel") state.channel = ev.target.value;
    else if (id === "rel") state.rel = ev.target.value;
    else if (id === "listing-tier") state.listingTier = ev.target.value;
    else if (id === "sort") state.sort = ev.target.value;
    else return;
    state.showAll = false;
    syncUrlFromState(state);
    refreshListOnly();
  });

  if (compareRoot) {
    compareRoot.addEventListener("click", (ev) => {
      const removeBtn = ev.target.closest("[data-compare-remove]");
      if (removeBtn) {
        const pid = removeBtn.getAttribute("data-compare-remove");
        const item = itemMap.get(pid);
        if (item) {
          toggleCompareItem(state, item, catLabels);
          syncUrlFromState(state);
          refreshCompareOnly();
        }
        return;
      }

      if (ev.target.closest("#compare-clear")) {
        clearCompare(state);
        syncUrlFromState(state);
        refreshCompareOnly();
        return;
      }

      if (ev.target.closest("#compare-open")) {
        if (state.compareIds.length >= MIN_COMPARE) {
          state.compareOpen = true;
          refreshCompareOnly();
        }
        return;
      }

      if (ev.target.closest("[data-compare-close]")) {
        state.compareOpen = false;
        refreshCompareOnly();
        return;
      }

      const replaceBtn = ev.target.closest("[data-compare-replace]");
      if (replaceBtn) {
        const pid = replaceBtn.getAttribute("data-compare-replace");
        const item = itemMap.get(pid);
        if (item) {
          replaceCompareWithItem(state, item);
          syncUrlFromState(state);
          refreshCompareOnly();
        }
        return;
      }

      if (ev.target.closest("[data-compare-dismiss]")) {
        state.compareNotice = null;
        refreshCompareOnly();
      }
    });
  }

  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && state.compareOpen) {
      state.compareOpen = false;
      refreshCompareOnly();
    }
  });

  window.addEventListener("popstate", () => {
    if (!catalog) return;
    readStateFromUrl(state, catalog, itemMap);
    refreshAll();
  });
}

async function init() {
  if (!appEl) return;
  try {
    const response = await fetch("data/catalog-index.json", { cache: "no-cache" });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const data = await response.json();
    if (!data || !Array.isArray(data.items) || !data.items.length) {
      throw new Error("选购目录暂为空");
    }

    catalog = data;
    items = data.items;
    itemMap = new Map(items.map((item) => [item.id, item]));
    catLabels = new Map(
      ((data.facets && data.facets.cats) || []).map((c) => [c.id, c.label])
    );

    readStateFromUrl(state, catalog, itemMap);
    syncUrlFromState(state);
    refreshAll();
    bindEvents();
  } catch (err) {
    appEl.innerHTML = `<p class="empty">选购目录没能加载出来（${esc(
      err.message
    )}）。如果是在本地查看，请用静态服务器打开：python3 -m http.server -d dist 8000</p>`;
  }
}

init();
