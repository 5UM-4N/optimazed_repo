"use strict";
const $ = (selector) => document.querySelector(selector);
const entryForm = $("#entry-form");
const status = $("#status");

function values(form) { return Object.fromEntries(new FormData(form).entries()); }
async function records() { return (await chrome.storage.local.get({ offers: [], checks: [] })).offers; }
function displayMoney(value, currency) {
  try { return new Intl.NumberFormat("ru-RU", { style: "currency", currency }).format(value); }
  catch { return `${value} ${currency}`; }
}
function refreshTotal() {
  const data = values(entryForm);
  $("#landed").textContent = `Полная цена: ${displayMoney(OfferCore.landedPrice(data), data.currency || "RUB")}`;
}

["price", "shipping", "fees", "currency"].forEach((name) =>
  entryForm.elements[name].addEventListener("input", refreshTotal));

$("#capture").addEventListener("click", async () => {
  status.textContent = "";
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab?.id || !tab.url || !OfferCore.supportedStore(tab.url)) {
      throw new Error("Откройте страницу товара на Ozon, Wildberries, Яндекс Маркете или AliExpress.");
    }
    const [{ result }] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: () => ({ selection: window.getSelection()?.toString() || "", title: document.title, url: location.href })
    });
    const price = OfferCore.selectedPrice(result.selection);
    entryForm.elements.title.value = result.title;
    entryForm.elements.url.value = result.url;
    $("#page").textContent = `${result.title} — ${result.url}`;
    if (price !== null) {
      entryForm.elements.price.value = price;
      status.textContent = "Найдена одна цена в выделении. Проверьте её и подтвердите вручную.";
    } else {
      status.textContent = "Выделите ровно одну цену, затем нажмите кнопку ещё раз.";
    }
    refreshTotal();
  } catch (error) { status.textContent = error.message || "Не удалось прочитать активную вкладку."; }
});

entryForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const entry = values(entryForm);
  const saved = await records();
  entry.id = crypto.randomUUID();
  entry.createdAt = new Date().toISOString();
  entry.price = Number(entry.price);
  entry.shipping = Number(entry.shipping || 0);
  entry.fees = Number(entry.fees || 0);
  entry.landed = OfferCore.landedPrice(entry);
  entry.currency = entry.currency || "RUB";
  await chrome.storage.local.set({ offers: [...saved, entry] });
  entryForm.elements.id?.removeAttribute("required");
  status.textContent = "Предложение сохранено локально.";
  await render();
});

$("#checkout-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = values(event.currentTarget);
  const stored = await chrome.storage.local.get({ offers: [], checks: [] });
  const offer = stored.offers.find((item) => item.id === data.id);
  if (!offer) { status.textContent = "Предложение с таким ID не найдено."; return; }
  const total = Number(data.total);
  const check = { offerId: offer.id, checkoutTotal: total, difference: total - offer.landed, checkedAt: new Date().toISOString() };
  await chrome.storage.local.set({ checks: [...stored.checks, check] });
  status.textContent = `Сверка сохранена. Разница: ${displayMoney(check.difference, offer.currency)}.`;
  await render();
});

async function render() {
  const stored = await chrome.storage.local.get({ offers: [], checks: [] });
  const list = $("#records");
  list.replaceChildren();
  stored.offers.forEach((item) => {
    const min = OfferCore.minimum(stored.offers, item);
    const row = document.createElement("li");
    row.textContent = `${item.title} — ${displayMoney(item.landed, item.currency)}; минимум группы: ${displayMoney(min, item.currency)}; ID: ${item.id}`;
    list.append(row);
  });
  $("#summary").textContent = `Предложений: ${stored.offers.length}; checkout-сверок: ${stored.checks.length}.`;
}
render().catch((error) => { status.textContent = error.message; });
