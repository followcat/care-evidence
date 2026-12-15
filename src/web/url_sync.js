/**
 * Bidirectional URLSearchParams sync and detail-page return context persistence.
 * Uses strictly relative links so both "/" and "/care-evidence/" work cleanly.
 */

import { SORT_OPTIONS } from "./filters.js";
import { validateCompareAgainstCatalog } from "./state.js";

const STORAGE_CTX_KEY = "care_evidence_last_query";
const STORAGE_VISITED_KEY = "care_evidence_visited_index";
const ALLOWED_KEYS = ["board", "cat", "scene", "band", "channel", "rel", "tier", "sort", "q", "compare"];
const VALID_SORT_IDS = new Set(SORT_OPTIONS.map((opt) => opt.id));

function safeStorageGet(key) {
  try {
    return window.sessionStorage.getItem(key);
  } catch {
    return null;
  }
}

function safeStorageSet(key, value) {
  try {
    window.sessionStorage.setItem(key, value);
  } catch {
    // Ignore storage unavailability in restricted browsing modes.
  }
}

export function readStateFromUrl(state, catalog, itemMap) {
  const params = new URLSearchParams(window.location.search);
  const facets = catalog.facets || {};

  const board = params.get("board");
  state.board = board === "rx" ? "rx" : "daily";

  const catIds = new Set((facets.cats || []).map((c) => c.id));
  const rawCat = params.get("cat") || "__all__";
  state.cat = rawCat === "__all__" || catIds.has(rawCat) ? rawCat : "__all__";

  const sceneIds = new Set((facets.scenes || []).map((s) => s.id));
  const rawScene = params.get("scene") || "";
  state.scene = state.board === "daily" && sceneIds.has(rawScene) ? rawScene : "";

  const bandIds = new Set((facets.bands || []).map((b) => b.id));
  const rawBand = params.get("band") || "";
  state.band = bandIds.has(rawBand) ? rawBand : "";

  const channelIds = new Set((facets.channels || []).map((c) => c.id));
  const rawChannel = params.get("channel") || "";
  state.channel = channelIds.has(rawChannel) ? rawChannel : "";

  const relIds = new Set((facets.reliabilities || []).map((r) => r.id));
  const rawRel = params.get("rel") || "";
  state.rel = relIds.has(rawRel) ? rawRel : "";

  const rawTier = params.get("tier") || "";
  state.listingTier = rawTier === "listing_pending" ? "listing_pending" : "";

  const rawSort = params.get("sort") || "default";
  state.sort = VALID_SORT_IDS.has(rawSort) ? rawSort : "default";

  state.q = (params.get("q") || "").trim();

  const rawCompare = params.get("compare") || "";
  state.compareIds = rawCompare
    ? rawCompare.split(",").map((s) => s.trim()).filter(Boolean)
    : [];
  validateCompareAgainstCatalog(state, itemMap);
  state.expandedCats = {};
  state.showAll = false;
  state.compareNotice = null;
}

export function buildQueryString(state) {
  const params = new URLSearchParams();
  if (state.board !== "daily") params.set("board", state.board);
  if (state.cat && state.cat !== "__all__") params.set("cat", state.cat);
  if (state.board === "daily" && state.scene) params.set("scene", state.scene);
  if (state.band) params.set("band", state.band);
  if (state.channel) params.set("channel", state.channel);
  if (state.rel) params.set("rel", state.rel);
  if (state.listingTier) params.set("tier", state.listingTier);
  if (state.sort && state.sort !== "default") params.set("sort", state.sort);
  if (state.q) params.set("q", state.q);
  if (Array.isArray(state.compareIds) && state.compareIds.length) {
    params.set("compare", state.compareIds.join(","));
  }
  return params.toString();
}

export function syncUrlFromState(state) {
  const qs = buildQueryString(state);
  const target = window.location.pathname + (qs ? `?${qs}` : "");
  window.history.replaceState(null, "", target);
  safeStorageSet(STORAGE_VISITED_KEY, "1");
  safeStorageSet(STORAGE_CTX_KEY, qs);
}

export function buildDetailHref(productId, state) {
  const base = `p/${encodeURIComponent(productId)}/index.html`;
  const qs = buildQueryString(state);
  return qs ? `${base}?ctx=${encodeURIComponent(qs)}` : base;
}

function sanitizeQueryString(rawQuery) {
  if (!rawQuery) return "";
  const input = new URLSearchParams(rawQuery);
  const clean = new URLSearchParams();
  for (const key of ALLOWED_KEYS) {
    const val = input.get(key);
    if (val) clean.set(key, val);
  }
  return clean.toString();
}

function hasExtraContext(qs) {
  if (!qs) return false;
  const params = new URLSearchParams(qs);
  return Boolean(
    params.get("scene") ||
      params.get("band") ||
      params.get("channel") ||
      params.get("rel") ||
      params.get("tier") ||
      params.get("sort") ||
      params.get("q") ||
      params.get("compare")
  );
}

export function restoreDetailBackLinks() {
  const currentParams = new URLSearchParams(window.location.search);
  const ctxParam = currentParams.get("ctx");
  const visitedIndex = safeStorageGet(STORAGE_VISITED_KEY) === "1";
  const storedQuery = safeStorageGet(STORAGE_CTX_KEY);

  let cleanQs = "";
  let hasSavedContext = false;

  if (ctxParam !== null) {
    cleanQs = sanitizeQueryString(ctxParam);
    hasSavedContext = true;
    safeStorageSet(STORAGE_VISITED_KEY, "1");
    safeStorageSet(STORAGE_CTX_KEY, cleanQs);
  } else if (visitedIndex && storedQuery !== null) {
    cleanQs = sanitizeQueryString(storedQuery);
    hasSavedContext = true;
  }

  if (!hasSavedContext) return;

  const targetHref = `../../index.html${cleanQs ? `?${cleanQs}` : ""}`;
  const topBackLink = document.getElementById("back-to-list");
  if (topBackLink) {
    topBackLink.setAttribute("href", targetHref);
  }

  const bottomBackBtn = document.getElementById("back-to-list-btn");
  if (bottomBackBtn && hasExtraContext(cleanQs)) {
    bottomBackBtn.setAttribute("href", targetHref);
    bottomBackBtn.textContent = "返回刚才的筛选列表";
  }
}
