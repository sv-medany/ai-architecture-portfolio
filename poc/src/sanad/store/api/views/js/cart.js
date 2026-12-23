import { $, el, money, notify } from "./dom.js";
import { photo } from "./cards.js";
import { record } from "./api.js";

const FREE_ABOVE = 200, DELIVERY = 20;
const lines = new Map();              // sku: { row, quantity }

export async function addToCart(row) {
  const line = lines.get(row.item.sku) ?? { row, quantity: 0 };
  lines.set(row.item.sku, { row, quantity: line.quantity + 1 });
  count();
  notify(`${row.item.name} is in your cart`);
  await record("cart", row.item.sku);
}

/** Keeps prices right when an offer starts or ends. */
export function refreshPrices(rows) {
  for (const row of rows) if (lines.has(row.item.sku)) lines.get(row.item.sku).row = row;
}

export function emptyCart() { lines.clear(); count(); }

export function showCart() {
  const box = $("cart"), items = [...lines.values()], sum = items.reduce((total, { row, quantity }) => total + row.price * quantity, 0), delivery = !items.length || sum >= FREE_ABOVE ? 0 : DELIVERY;
  box.replaceChildren(el("div", { className: "words" }, el("h2", { id: "cart-title", textContent: "Your cart" }),
    items.length ? el("ul", {}, ...items.map(({ row, quantity }) => el("li", {}, photo(row.item), el("div", {}, row.item.name, el("p", { className: "meta", textContent: `Quantity ${quantity}` })), el("b", { textContent: money(row.price * quantity) })))) : el("p", { textContent: "Your cart is empty. Add something you like." }),
    el("div", { className: "total" }, el("p", {}, "Products", el("span", { textContent: money(sum) })), el("p", {}, "Delivery", el("span", { textContent: delivery ? money(delivery) : "Free" })), el("p", {}, "Total", el("span", { textContent: money(sum + delivery) })),
      el("button", { className: "primary", textContent: "Place order", disabled: !items.length, onclick: placeOrder }))),
    el("button", { className: "close", ariaLabel: "Close", textContent: "\u2715", onclick: () => box.close() }));
  if (!box.open) box.showModal();
}

async function placeOrder() {
  const results = await Promise.all([...lines.keys()].map((sku) => record("purchase", sku)));
  if (!results.every(Boolean)) { notify("The order was not placed. Please try again"); return; }
  emptyCart();
  $("cart").close();
  notify("Order placed. Thank you");
}

function count() { $("cart-count").textContent = [...lines.values()].reduce((total, line) => total + line.quantity, 0); }
