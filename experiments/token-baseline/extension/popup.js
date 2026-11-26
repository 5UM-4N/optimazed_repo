"use strict";

const $ = selector => document.querySelector(selector);
const form = $("#offer-form");
const status = $("#status");
let offers = [];
let checks = [];

async function load() {
  const data = await chrome.storage.local.get(["offers", "checks"]);
  offers = data.offers || [];
  checks = data.checks || [];
  render();
}

function render() {
  $("#offers").replaceChildren(...offers.map(offer => {
    const li = document.createElement("li");
    li.textContent = `${offer.title}: ${fullPrice(offer).toFixed(2)} ${offer.currency} (товар + доставка + сборы)`;
    return li;
  }));
  const current = offers.at(-1);
  const min = current ? minimumFor(current, offers) : Infinity;
  $("#minimum").textContent = Number.isFinite(min) ? `Минимум сравнимой группы: ${min.toFixed(2)} ${current.currency}` : "Нет сравнимых предложений.";
  $("#checks").replaceChildren(...checks.map(check => {
    const li = document.createElement("li");
    li.textContent = `${check.time}: checkout ${check.total.toFixed(2)} ${check.currency}; разница ${check.difference.toFixed(2)}`;
    return li;
  }));
}

$("#inspect").addEventListener("click", async () => {
  status.textContent = "";
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    const shop = identifyStore(tab.url);
    if (!shop) throw new Error("Активная вкладка не относится к поддерживаемому магазину.");
    const [result] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: () => ({ title: document.title, url: location.href, selected: getSelection()?.toString() || "" })
    });
    const data = result.result;
    form.elements.shop.value = shop;
    form.elements.title.value = data.title;
    form.elements.url.value = data.url;
    const suggested = parseSelectedPrice(data.selected);
    if (suggested !== null) {
      form.elements.price.value = suggested;
      status.textContent = `Выделенная цена: ${suggested}. Проверьте и подтвердите её вручную.`;
    } else {
      status.textContent = "Страница заполнена. Выделите одну цену и нажмите кнопку снова или введите её вручную.";
    }
  } catch (error) {
    status.textContent = error.message || "Не удалось прочитать вкладку.";
  }
});

form.addEventListener("submit", async event => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form));
  const offer = {
    ...data, price: Number(data.price), delivery: Number(data.delivery || 0),
    fees: Number(data.fees || 0), createdAt: new Date().toISOString()
  };
  offers.push(offer);
  await chrome.storage.local.set({ offers });
  status.textContent = `Сохранено. Полная цена: ${fullPrice(offer).toFixed(2)} ${offer.currency}.`;
  render();
});

$("#checkout-form").addEventListener("submit", async event => {
  event.preventDefault();
  const offer = offers.at(-1);
  if (!offer) { status.textContent = "Сначала сохраните предложение."; return; }
  const total = Number(new FormData(event.currentTarget).get("total"));
  checks.push({ total, currency: offer.currency, difference: total - fullPrice(offer), time: new Date().toISOString() });
  await chrome.storage.local.set({ checks });
  status.textContent = "Ручная checkout-сверка сохранена.";
  render();
});

load().catch(error => { status.textContent = error.message; });
