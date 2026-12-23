import { $, el } from "./dom.js";
import { customer, readHome, readSettings, record } from "./api.js";
import { card, photo } from "./cards.js";
import { addToCart, emptyCart, refreshPrices, showCart } from "./cart.js";
import { showProduct } from "./product.js";

const NAMES = { electronics: "Electronics", grocery: "Coffee and grocery", home: "Home", sports: "Sports" }, FACES = { electronics: "AUD-101", grocery: "COF-201", home: "LMP-301", sports: "SHO-402" };
const HERO = ["SHO-402", "COF-201", "AUD-101"], PICKS = 5;
let home, shown = "", category = "", settings;

const actions = { open: (row) => { record("view", row.item.sku); showProduct(row, { add: addToCart, ask: () => chat(true) }); }, add: addToCart };
const cards = (rows) => rows.map((row) => card(row, actions));
const find = (sku) => home.items.find((row) => row.item.sku === sku);

function drawHero() {
  const offer = home.offers.find((o) => o.discount) ?? home.offers[0], hero = $("hero");
  const rows = (offer ? offer.products : HERO).map(find).filter(Boolean).slice(0, 3);
  hero.className = offer ? "offer" : "";
  const words = offer
    ? [offer.discount ? el("div", { className: "big", textContent: `${offer.discount}%` }) : null, el("h1", { textContent: offer.message_en }), el("p", { lang: "ar", dir: "rtl", textContent: offer.message_ar }), el("button", { className: "primary", textContent: "See the offers", onclick: () => $("deals").scrollIntoView({ behavior: "smooth" }) })]
    : [el("h1", { textContent: "Good things for home, coffee and the long run" }), el("p", { textContent: "Delivered in two working days to Riyadh, Jeddah and Dammam." }), el("button", { className: "primary", textContent: "Shop all products", onclick: () => $("all").scrollIntoView({ behavior: "smooth" }) })];
  hero.replaceChildren(el("div", { className: "words" }, ...words), el("div", { className: `photos ${["", "one", "two", ""][rows.length]}` }, ...rows.map((row) => photo(row.item))));
}

function drawShelves() {
  const deals = home.items.filter((row) => row.discount);
  $("deals").hidden = !deals.length;
  $("deals-note").textContent = home.offers.some((o) => o.segment !== "all") ? "Chosen for customers like you" : "For every customer";
  $("deal-items").replaceChildren(...cards(deals));
  $("hello").textContent = home.advice.rung === "popular" || home.advice.rung === "none" ? `Welcome, ${home.greeting}. Our best sellers` : `Picked for you, ${home.greeting}`;
  $("why").textContent = `${home.advice.reason}.${home.advice.segment ? ` Segment: ${home.advice.segment}.` : ""}`;
  $("pick-items").replaceChildren(...cards(home.items.slice(0, PICKS)));
}

function drawAll() {
  const words = $("search").value.trim().toLowerCase(), rows = home.items.filter(({ item }) => (!category || item.category === category) && `${item.name} ${NAMES[item.category]} ${item.sku}`.toLowerCase().includes(words));
  $("all-title").textContent = category ? NAMES[category] : "All products";
  $("count").textContent = `${rows.length} ${rows.length === 1 ? "product" : "products"}`;
  $("empty").hidden = rows.length > 0;
  $("items").replaceChildren(...cards(rows));
  for (const id of ["hero", "picks", "tiles"]) $(id).hidden = Boolean(category || words);
  $("deals").hidden = Boolean(category || words) || !home.items.some((row) => row.discount);
}

function choose(name) {
  category = name;
  for (const button of $("categories").children) button.setAttribute("aria-pressed", button.dataset.name === name);
  drawAll();
  scrollTo({ top: 0 });
}

async function refresh() {
  if (document.querySelector("dialog[open]") || document.querySelector(".card:hover")) return;      // never move things under the pointer
  const fresh = await readHome(), now = JSON.stringify(fresh);
  if (now === shown) return;
  shown = now; home = fresh;
  refreshPrices(home.items); drawHero(); drawShelves(); drawAll();
}

function chat(open) {
  $("chat").hidden = !open;
  $("ask").setAttribute("aria-expanded", open);
  $("ask").textContent = open ? "Close" : "Ask Sanad";
  if (open) $("chat").src = `${settings.assistant_page}/?compact=1&customer=${customer()}`;
}

$("categories").append(...[["", "All"], ...Object.entries(NAMES)].map(([name, label]) => { const button = el("button", { textContent: label, onclick: () => choose(name) }); button.dataset.name = name; button.setAttribute("aria-pressed", name === ""); return button; }));
$("search").oninput = drawAll;
$("customer").onchange = () => { emptyCart(); refresh(); if (!$("chat").hidden) chat(true); };
$("cart-button").onclick = showCart;
$("ask").onclick = () => chat($("chat").hidden);
$("ask-returns").onclick = () => chat(true);
settings = await readSettings();
$("assistant").href = settings.assistant_page; $("portal").href = settings.portal_page;
await refresh();
$("tile-items").append(...Object.entries(NAMES).map(([name, label]) => el("button", { onclick: () => choose(name) }, photo(find(FACES[name]).item), el("span", { textContent: label }))));
setInterval(() => refresh().catch(() => {}), 2000);
