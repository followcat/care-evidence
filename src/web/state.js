/**
 * Consumer view state management for daily catalog browsing,
 * isolated rx partition, and strict same-category comparison.
 */

export const MAX_COMPARE = 4;
export const MIN_COMPARE = 2;
export const INITIAL_GROUP_LIMIT = 6;
export const FLAT_PAGE_LIMIT = 24;

export function createInitialState() {
  return {
    board: "daily",
    cat: "__all__",
    scene: "",
    band: "",
    channel: "",
    rel: "",
    // v32 independent listing-tier filter: "" (all) or "listing_pending" (L1 only).
    listingTier: "",
    sort: "default",
    q: "",
    compareIds: [],
    compareCat: "",
    compareOpen: false,
    compareNotice: null,
    expandedCats: {},
    showAll: false,
  };
}

export function hasActiveFilter(state) {
  return Boolean(
    state.scene ||
      state.band ||
      state.channel ||
      state.rel ||
      state.listingTier ||
      state.q ||
      state.sort !== "default"
  );
}

export function clearFilters(state) {
  state.cat = "__all__";
  state.scene = "";
  state.band = "";
  state.channel = "";
  state.rel = "";
  state.listingTier = "";
  state.sort = "default";
  state.q = "";
  state.expandedCats = {};
  state.showAll = false;
}

export function validateCompareAgainstCatalog(state, itemMap) {
  const validIds = [];
  let lockedCat = "";
  const seen = new Set();

  for (const id of state.compareIds) {
    if (seen.has(id)) continue;
    const item = itemMap.get(id);
    if (!item || item.board !== state.board) continue;
    // AD-63 9-7: L1 listing-pending records never enter the comparison
    // drawer, including through crafted ?compare= deep links. The card-level
    // toggle guard alone is not enough because readStateFromUrl() feeds URL
    // ids straight into this validator, so the tier check is structural here.
    if (item.listingTier) continue;
    if (!lockedCat) {
      lockedCat = item.cat;
    }
    if (item.cat !== lockedCat) continue;
    seen.add(id);
    validIds.push(id);
    if (validIds.length >= MAX_COMPARE) break;
  }

  state.compareIds = validIds;
  state.compareCat = lockedCat;
  if (validIds.length < MIN_COMPARE) {
    state.compareOpen = false;
  }
}

export function toggleCompareItem(state, item, catLabels) {
  if (!item || item.board !== state.board) {
    return;
  }

  // AD-63 9-7: L1 listing-pending records never enter the comparison drawer,
  // whose side-by-side layout carries an implicit recommendation framing.
  if (item.listingTier) {
    state.compareNotice = {
      type: "listing-excluded",
      targetId: item.id,
      targetProduct: item.product,
    };
    return;
  }

  const idx = state.compareIds.indexOf(item.id);
  if (idx !== -1) {
    state.compareIds.splice(idx, 1);
    state.compareNotice = null;
    if (state.compareIds.length === 0) {
      state.compareCat = "";
    }
    if (state.compareIds.length < MIN_COMPARE) {
      state.compareOpen = false;
    }
    return;
  }

  if (state.compareIds.length > 0 && state.compareCat && state.compareCat !== item.cat) {
    state.compareNotice = {
      type: "cat-mismatch",
      currentCatLabel: catLabels.get(state.compareCat) || state.compareCat,
      targetId: item.id,
      targetProduct: item.product,
      targetCatLabel: item.catLabel,
    };
    return;
  }

  if (state.compareIds.length >= MAX_COMPARE) {
    state.compareNotice = {
      type: "max-limit",
      limit: MAX_COMPARE,
    };
    return;
  }

  state.compareIds.push(item.id);
  state.compareCat = item.cat;
  state.compareNotice = null;
}

export function replaceCompareWithItem(state, item) {
  if (!item || item.board !== state.board) return;
  // AD-63 9-7: keep the L1 compare exclusion structural on every entry path.
  if (item.listingTier) return;
  state.compareIds = [item.id];
  state.compareCat = item.cat;
  state.compareOpen = false;
  state.compareNotice = null;
}

export function clearCompare(state) {
  state.compareIds = [];
  state.compareCat = "";
  state.compareOpen = false;
  state.compareNotice = null;
}
