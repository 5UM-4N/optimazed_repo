"use strict";

const STORES = {
  "ozon.ru": "Ozon",
  "wildberries.ru": "Wildberries",
  "market.yandex.ru": "Яндекс Маркет",
  "aliexpress.ru": "AliExpress",
  "aliexpress.com": "AliExpress"
};

function identifyStore(url) {
  let host;
  try { host = new URL(url).hostname.toLowerCase(); } catch { return null; }
  return Object.entries(STORES).find(([domain]) => host === domain || host.endsWith("." + domain))?.[1] || null;
}

function parseSelectedPrice(text) {
  const pattern = /(?<![\d])(?:\d{1,3}(?:[ \u00a0.,]\d{3})+(?:[,.]\d{1,2})?|\d+(?:[,.]\d{1,2})?)(?![\d])/g;
  const matches = String(text || "").match(pattern);
  if (!matches || matches.length !== 1) return null;

  const value = matches[0].replace(/[ \u00a0]/g, "");
  const lastComma = value.lastIndexOf(",");
  const lastDot = value.lastIndexOf(".");
  const decimalAt = Math.max(lastComma, lastDot);
  if (lastComma !== -1 && lastDot !== -1) {
    const integer = value.slice(0, decimalAt).replace(/[.,]/g, "");
    return Number(`${integer}.${value.slice(decimalAt + 1)}`);
  }
  const separator = lastComma !== -1 ? "," : lastDot !== -1 ? "." : null;
  if (!separator) return Number(value);
  const parts = value.split(separator);
  if (parts.length > 2) return Number(value.replaceAll(separator, ""));
  if (parts[1].length === 3) return Number(parts.join(""));
  return Number(`${parts[0]}.${parts[1]}`);
}

function fullPrice(offer) {
  return Number(offer.price) + Number(offer.delivery || 0) + Number(offer.fees || 0);
}

function sameGroup(a, b) {
  return ["title", "variant", "condition", "region", "currency"]
    .every(key => String(a[key] || "").trim().toLowerCase() === String(b[key] || "").trim().toLowerCase());
}

function minimumFor(offer, offers) {
  return offers.filter(item => sameGroup(item, offer))
    .reduce((min, item) => Math.min(min, fullPrice(item)), Infinity);
}

if (typeof module !== "undefined") module.exports = { identifyStore, parseSelectedPrice, fullPrice, sameGroup, minimumFor };
