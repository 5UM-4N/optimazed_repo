(function (root) {
  "use strict";
  const STORES = ["ozon.ru", "wildberries.ru", "market.yandex.ru", "aliexpress.com", "aliexpress.ru"];

  function supportedStore(url) {
    try {
      const host = new URL(url).hostname.toLowerCase().replace(/^www\./, "");
      return STORES.some((domain) => host === domain || host.endsWith("." + domain));
    } catch { return false; }
  }

  function selectedPrice(text) {
    const matches = [...String(text || "").matchAll(/(?:₽|руб\.?|RUB)?\s*(\d{1,3}(?:[ .\u00a0]\d{3})+(?:,\d{1,2})?|\d+(?:[.,]\d{1,2})?)\s*(?:₽|руб\.?|RUB)/giu)];
    if (matches.length !== 1) return null;
    let normalized = matches[0][1].replace(/[\s\u00a0]/g, "");
    if (normalized.includes(",")) normalized = normalized.replace(/\./g, "").replace(",", ".");
    else if (/^\d{1,3}(?:\.\d{3})+$/.test(normalized)) normalized = normalized.replace(/\./g, "");
    const value = Number(normalized);
    return Number.isFinite(value) && value > 0 ? value : null;
  }

  function landedPrice(entry) {
    return Number(entry.price) + Number(entry.shipping || 0) + Number(entry.fees || 0);
  }

  function sameGroup(a, b) {
    return ["title", "variant", "condition", "region", "currency"]
      .every((key) => String(a[key] || "").trim().toLocaleLowerCase("ru") ===
        String(b[key] || "").trim().toLocaleLowerCase("ru"));
  }

  function minimum(entries, entry) {
    return entries.filter((item) => sameGroup(item, entry))
      .reduce((min, item) => Math.min(min, Number(item.landed)), Infinity);
  }

  const api = { supportedStore, selectedPrice, landedPrice, sameGroup, minimum };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.OfferCore = api;
})(globalThis);
