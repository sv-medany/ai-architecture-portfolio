import { $, el } from "./dom.js";
import { photo, price, stock } from "./cards.js";

const RULES = { electronics: "Return within 7 days if the seal is unbroken. 24-month warranty", grocery: "Unopened food only", home: "Return in the original packaging", sports: "Return in the original packaging" };

export function showProduct(row, { add, ask }) {
  const { item } = row, box = $("product");
  box.replaceChildren(
    el("div", { className: "split" }, photo(item), el("div", { className: "words" },
      el("h2", { id: "product-name", textContent: item.name }), price(row), stock(item),
      el("ul", {}, el("li", { textContent: item.price >= 200 ? "Free delivery" : "Delivery SAR 20, free above SAR 200" }), el("li", { textContent: "Riyadh, Jeddah and Dammam: 2 working days" }), el("li", { textContent: RULES[item.category] })),
      el("div", { className: "row" }, el("button", { className: "primary", textContent: "Add to cart", onclick: () => { box.close(); add(row); } }), el("button", { className: "add", textContent: "Ask about returns", onclick: () => { box.close(); ask(); } })))),
    el("button", { className: "close", ariaLabel: "Close", textContent: "\u2715", onclick: () => box.close() }));
  box.showModal();
}
