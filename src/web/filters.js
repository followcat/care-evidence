/**
 * Consumer filtering, multi-token keyword search, category counts, and sorting.
 * Strictly keeps daily browsing isolated from rx items.
 */

export const SORT_OPTIONS = [
  { id: "default", label: "默认：有参考渠道且证据扎实优先" },
  { id: "reliability", label: "证据可靠度从高到低" },
  { id: "price_asc", label: "参考预算从低到高" },
  { id: "price_desc", label: "参考预算从高到低" },
  { id: "name", label: "按品名排序" },
];

function buildSearchBlob(rec) {
  const channelLabels = (rec.channels || []).map((c) => c.label).join(" ");
  return [
    rec.product,
    rec.id,
    rec.catLabel,
    rec.bandLabel,
    rec.price,
    rec.role,
    rec.suit,
    rec.drawback,
    rec.caution,
    rec.actives,
    rec.channelNote,
    rec.reliabilityLabel,
    channelLabels,
  ]
    .join(" ")
    .toLowerCase();
}

export function matchesNonCatFilters(rec, state) {
  if (rec.board !== state.board) return false;
  if (state.board === "daily" && state.scene) {
    if (!Array.isArray(rec.scenes) || !rec.scenes.includes(state.scene)) {
      return false;
    }
  }
  if (state.band && rec.band !== state.band) return false;

  if (state.channel === "has_link") {
    if (!rec.hasLink) return false;
  } else if (state.channel) {
    if (!Array.isArray(rec.channelGroups) || !rec.channelGroups.includes(state.channel)) {
      return false;
    }
  }

  if (state.rel && rec.reliability !== state.rel) return false;

  // v32 independent listing-tier filter (default "" keeps every tier).
  if (state.listingTier === "listing_pending" && !rec.listingTier) return false;

  if (state.q) {
    const tokens = state.q.toLowerCase().split(/\s+/).filter(Boolean);
    if (tokens.length) {
      const hay = rec._searchBlob || (rec._searchBlob = buildSearchBlob(rec));
      for (const token of tokens) {
        if (!hay.includes(token)) return false;
      }
    }
  }

  return true;
}

export function matchesItem(rec, state) {
  if (!matchesNonCatFilters(rec, state)) return false;
  if (state.cat && state.cat !== "__all__" && rec.cat !== state.cat) {
    return false;
  }
  return true;
}

export function compareItems(a, b, sortMode) {
  // Admission-tier isolation applies to every explicit sort mode too, so L1
  // listing-pending records never interleave with qualified records.
  const tierA = a.tierRank ?? 0;
  const tierB = b.tierRank ?? 0;
  if (tierA !== tierB) {
    return tierA - tierB;
  }
  if (sortMode === "reliability") {
    if (a.reliabilityRank !== b.reliabilityRank) {
      return b.reliabilityRank - a.reliabilityRank;
    }
    if (a.evidenceWeight !== b.evidenceWeight) {
      return b.evidenceWeight - a.evidenceWeight;
    }
  } else if (sortMode === "price_asc") {
    if (a.priceSort !== b.priceSort) {
      return a.priceSort - b.priceSort;
    }
  } else if (sortMode === "price_desc") {
    if (a.priceSort !== b.priceSort) {
      return b.priceSort - a.priceSort;
    }
  } else if (sortMode === "name") {
    const cmp = String(a.product).localeCompare(String(b.product), "zh-Hans-CN");
    if (cmp !== 0) return cmp;
  } else {
    // Default ordering keeps the admission tiers visually isolated inside
    // every board/cat group: qualified records first, L1 listing-pending
    // records after all qualified ones, records without a purchase link last
    // (AD-63 9-5). Ties fall back to the existing reliability/evidence order.
    const tierA = a.tierRank ?? 0;
    const tierB = b.tierRank ?? 0;
    if (tierA !== tierB) {
      return tierA - tierB;
    }
    if (a.hasLink !== b.hasLink) return a.hasLink ? -1 : 1;
    if (a.reliabilityRank !== b.reliabilityRank) {
      return b.reliabilityRank - a.reliabilityRank;
    }
    if (a.practicalRank !== b.practicalRank) {
      return b.practicalRank - a.practicalRank;
    }
    if (a.evidenceWeight !== b.evidenceWeight) {
      return b.evidenceWeight - a.evidenceWeight;
    }
  }
  return String(a.id).localeCompare(String(b.id));
}

export function filterAndSortItems(items, state) {
  return items
    .filter((rec) => matchesItem(rec, state))
    .sort((a, b) => compareItems(a, b, state.sort));
}

export function computeContextualCatCounts(items, state) {
  const counts = new Map();
  let total = 0;
  for (const rec of items) {
    if (!matchesNonCatFilters(rec, state)) continue;
    total += 1;
    counts.set(rec.cat, (counts.get(rec.cat) || 0) + 1);
  }
  return { total, counts };
}
