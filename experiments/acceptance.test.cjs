const test = require("node:test");
const assert = require("node:assert/strict");
const baseline = require("./token-baseline/extension/logic.js");
const optimized = require("./token-optimized/extension/core.js");

const variants = [
  {
    name: "baseline",
    supports: (url) => Boolean(baseline.identifyStore(url)),
    parse: baseline.parseSelectedPrice,
    total: baseline.fullPrice,
    sameGroup: baseline.sameGroup,
    minimum: baseline.minimumFor
  },
  {
    name: "skills-context7",
    supports: optimized.supportedStore,
    parse: optimized.selectedPrice,
    total: optimized.landedPrice,
    sameGroup: optimized.sameGroup,
    minimum: (offer, offers) => optimized.minimum(offers, offer)
  }
];

const storeUrls = [
  "https://www.ozon.ru/product/example",
  "https://www.wildberries.ru/catalog/123",
  "https://market.yandex.ru/product/example",
  "https://www.aliexpress.ru/item/example",
  "https://www.aliexpress.com/item/example"
];

for (const variant of variants) {
  test(`${variant.name}: supports all requested marketplace domains`, () => {
    for (const url of storeUrls) assert.equal(variant.supports(url), true, url);
    assert.equal(variant.supports("https://ozon.ru.attacker.example/item"), false);
  });

  test(`${variant.name}: parses a single Russian price with grouped thousands`, () => {
    assert.equal(variant.parse("1 234,50 ₽"), 1234.5);
    assert.equal(variant.parse("1.234,50 ₽"), 1234.5);
  });

  test(`${variant.name}: refuses to guess between old and current prices`, () => {
    assert.equal(variant.parse("Старая цена 1 999 ₽, новая цена 1 499 ₽"), null);
  });

  test(`${variant.name}: compares landed price only within exact product group`, () => {
    const current = {
      title: "Телефон",
      variant: "128 GB",
      condition: "Новый",
      region: "RU",
      currency: "RUB",
      price: 1000,
      shipping: 100,
      delivery: 100,
      fees: 10,
      landed: 1110
    };
    const cheaper = { ...current, price: 950, fees: 5, landed: 1055 };
    const differentVariant = { ...current, variant: "256 GB", price: 100, landed: 100 };
    const offers = [current, cheaper, differentVariant];

    assert.equal(variant.total(current), 1110);
    assert.equal(variant.sameGroup(current, cheaper), true);
    assert.equal(variant.sameGroup(current, differentVariant), false);
    assert.equal(variant.minimum(current, offers), 1055);
  });
}
