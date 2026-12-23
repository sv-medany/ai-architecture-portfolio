import { el, money } from "./dom.js";

const FEW = 30;                       // from here on, show how many are left

export function photo(item) {
  const image = el("img", { className: "photo", alt: item.name, loading: "lazy", src: `pictures/${item.sku}.jpg` });
  image.onerror = () => image.replaceWith(el("span", { className: "photo", textContent: item.picture }));
  return image;
}

export function price({ item, price: now, discount }) {
  return el("div", { className: "price" }, discount ? el("s", { textContent: money(item.price) }) : null, money(now));
}

export function stock(item) {
  return item.stock <= FEW ? el("p", { className: "meta low", textContent: `Only ${item.stock} left` }) : el("p", { className: "meta", textContent: item.price >= 200 ? "Free delivery" : "In stock" });
}

export function card(row, { open, add }) {
  const button = el("button", { className: "open", onclick: () => open(row) }, photo(row.item), el("h3", { textContent: row.item.name }));
  return el("article", { className: "card" }, button, row.discount ? el("span", { className: "off", textContent: `-${row.discount}%` }) : null, price(row), stock(row.item),
    el("button", { className: "add", textContent: "Add to cart", onclick: () => add(row) }));
}
