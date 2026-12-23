const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...children) => { const node = Object.assign(document.createElement(tag), props); node.append(...children); return node; };
const row = (...cells) => el("tr", {}, ...cells.map((c) => el("td", {}, c)));
const COLOR = { new: "#3b7dd8", regular: "#8a7a2e", loyal: "#0b6e55", "at risk": "#c4552d" };
const NAMES = { c1: "Sara", c2: "Khalid", c3: "Reem", c4: "Huda" };
const LADDER = [["popular", "Popular", "First visit. Show what sells best."], ["segment", "Segment", "3 or more actions. Show what similar customers like."], ["personal", "Personal", "10 or more actions and an order. The two-tower model chooses."]];
const percent = (x) => (x === null ? "-" : `${Math.round(x * 100)}%`);

function svg(tag, attributes, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  if (text) node.textContent = text;
  return node;
}

function drawMap(customers) {
  const x = (days) => 60 + (Math.min(days, 125) / 125) * 950, y = (orders) => 290 - (Math.min(orders, 8) / 8) * 260;
  const parts = [svg("path", { d: "M60 20V290H1020", fill: "none", stroke: "#a9b8b1" }), svg("text", { x: 540, y: 330, "text-anchor": "middle" }, "Days since the last order"), svg("text", { x: 14, y: 14 }, "Orders")];
  for (const days of [0, 45, 90]) parts.push(svg("text", { x: x(days), y: 308, "text-anchor": "middle" }, days));
  for (const orders of [1, 3, 5, 7]) parts.push(svg("text", { x: 48, y: y(orders) + 4, "text-anchor": "end" }, orders));
  parts.push(svg("path", { d: `M${x(90)} 20V290M${x(45)} 20V${y(2.5)}M60 ${y(2.5)}H${x(45)}`, stroke: "#5c6b65", "stroke-dasharray": "6 5", fill: "none" }));
  customers.filter((c) => c.orders).forEach((c, n) => {
    const shift = ((n * 7919) % 17) / 17 - 0.5, known = NAMES[c.customer_id];
    parts.push(svg("circle", { cx: x(c.days_since_order), cy: y(c.orders + shift * 0.7), r: known ? 8 : 4.5, fill: COLOR[c.segment], "fill-opacity": known ? 1 : 0.55, stroke: known ? "#14231e" : "none", "stroke-width": 2 }));
    if (known) parts.push(svg("text", { x: x(c.days_since_order) + 13, y: y(c.orders + shift * 0.7) + 5, style: "font-weight:700;fill:#14231e;font-size:14px" }, known));
  });
  $("map").replaceChildren(...parts);
}

async function refresh() {
  const answer = await fetch("/api/customers");
  if (!answer.ok) { $("groups").textContent = "The recommendation service is not answering."; return; }
  const data = await answer.json();
  $("groups").replaceChildren(...data.segments.map((s) => { const card = el("div", { className: "group" }, el("strong", { textContent: s.name[0].toUpperCase() + s.name.slice(1) }), el("b", { textContent: s.customers }), el("span", { className: "soft", textContent: s.rule })); card.style.setProperty("--c", COLOR[s.name]); return card; }));
  drawMap(data.customers);
  $("ladder").replaceChildren(...LADDER.map(([key, name, text]) => el("div", {}, el("b", { textContent: name }), el("span", { textContent: text }), el("span", { textContent: `${data.rungs[key] ?? 0} customers` }))));
  const people = Object.fromEntries(data.customers.map((c) => [c.customer_id, c]));
  $("cast").replaceChildren(...Object.entries(NAMES).map(([id, name]) => { const c = people[id]; return c ? row(name, c.segment, String(c.orders), c.orders ? `${c.days_since_order} days ago` : "-", `SAR ${c.spend.toFixed(0)}`, c.favourite ?? "-") : row(name, "not seen by the nightly job yet", "-", "-", "-", "-"); }));
  $("runs").replaceChildren(...data.runs.map((r) => row(r.name, percent(r.recall), percent(r.popular_recall), percent(r.previous_recall), el("span", { className: `pill ${r.is_live ? "live" : ""}`, textContent: r.is_live ? "Live" : "Not used" }))));
}
refresh(); setInterval(() => refresh().catch(() => {}), 4000);
