export const $ = (id) => document.getElementById(id);

export const el = (tag, props = {}, ...children) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((child) => child !== null && child !== undefined));
  return node;
};

export const money = (amount) => `SAR ${Number.isInteger(amount) ? amount.toLocaleString("en") : amount.toFixed(2)}`;

let timer;
export function notify(text) {
  $("note").textContent = text;
  $("note").hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => { $("note").hidden = true; }, 2600);
}
