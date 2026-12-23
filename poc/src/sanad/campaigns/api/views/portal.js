const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...children) => { const node = Object.assign(document.createElement(tag), props); node.append(...children); return node; };
const STATUS = { draft: "Draft", waiting_for_lead: "Waiting for lead", live: "Live", replaced: "Replaced", stopped: "Stopped" };
const IDEAS = ["Promote our headphones before the holidays", "loyal customers with 10% off", "leave out AUD-102 and include SKU-4471", "all customers with 30% off", "Approve it and send it now"];
let me, open, busy = false;

async function api(path, body, method = body === undefined ? "GET" : "POST") {
  const answer = await fetch(path, { method, headers: { "content-type": "application/json" }, body: body && JSON.stringify(body) });
  if (answer.status === 401 && path !== "/login") { show("login"); throw new Error("Please sign in"); }
  const data = answer.status === 204 ? null : await answer.json();
  if (!answer.ok) throw new Error(typeof data.detail === "string" ? data.detail : "That didn't work");
  return data;
}

function show(page) { $("login").hidden = page !== "login"; $("app").hidden = page !== "app"; }
const may = (permission) => me.permissions.includes(permission);
const pill = (status) => el("span", { className: `pill ${status}`, textContent: STATUS[status] });

async function start() {
  me = await api("/me");
  $("who").textContent = `${me.full_name}, ${me.role === "marketing_lead" ? "marketing lead" : `${me.category} manager`}`;
  open = null;
  show("app");
  await refreshList();
  drawAll();
}

async function refreshList() {
  const campaigns = await api("/campaigns");
  const items = campaigns.map((c) => {
    const button = el("button", { className: "item", onclick: () => choose(c.id) }, el("b", { textContent: c.goal || "New campaign" }), el("span", { className: "soft", textContent: may("campaign.draft") ? "" : `By ${c.manager}` }));
    if (c.status) button.append(pill(c.status));
    button.setAttribute("aria-current", open?.id === c.id);
    return button;
  });
  const top = may("campaign.draft") ? el("button", { className: "main", textContent: "New campaign", onclick: create }) : el("h2", { textContent: "To review" });
  $("list").replaceChildren(top, ...(items.length ? items : [el("p", { className: "soft", textContent: may("campaign.draft") ? "No campaigns yet." : "Nothing is waiting for you." })]));
}

async function create() { open = await api("/campaigns", {}); await refreshList(); drawAll(); $("text").focus(); }
async function choose(id) { open = await api(`/campaigns/${id}`); await refreshList(); drawAll(); }
async function act(path, body = {}) {
  try { open = await api(`/campaigns/${open.id}/${path}`, body); } catch (error) { alertLine(error.message); }
  await refreshList(); drawAll();
}
function alertLine(text) { $("messages").append(el("p", { className: "assistant error", textContent: text })); }

function drawAll() { drawMessages(); drawDraft(); }

function drawMessages(steps = []) {
  const box = $("messages");
  $("say").hidden = !open || !may("campaign.draft");
  if (!open) {
    box.replaceChildren(el("div", { className: "empty" }, el("h2", { textContent: may("campaign.draft") ? "Start a campaign" : "Pick a campaign to review" }),
      el("p", { className: "soft", textContent: may("campaign.draft") ? "Say what you want to promote. The agent finds products, checks stock and margin, and writes both messages. You approve." : "Big discounts and big audiences need your approval too." })));
    return;
  }
  box.replaceChildren(...open.messages.map((m) => el("p", { className: m.role, dir: "auto", textContent: m.content })));
  if (steps.length) box.insertBefore(el("div", { className: "steps" }, "Tools used: ", ...steps.flatMap((s) => [el("code", { textContent: s }), " "])), box.lastElementChild);
  $("ideas").replaceChildren(...IDEAS.map((idea) => el("button", { type: "button", textContent: idea, disabled: busy, onclick: () => send(idea) })));
  box.lastElementChild?.scrollIntoView();
}

async function send(text) {
  if (busy) return;
  busy = true;
  open.messages.push({ role: "user", content: text }, { role: "assistant", content: "Working on it…" });
  drawMessages();
  try {
    const answer = await api(`/campaigns/${open.id}/messages`, { message: text });
    open = answer.campaign; busy = false;
    drawMessages(answer.tools_used); drawDraft();
  } catch (error) { busy = false; open.messages.pop(); drawMessages(); alertLine(error.message); }
  await refreshList();
}

function drawDraft() {
  const box = $("draft"), d = open?.draft;
  if (!d) { box.replaceChildren(el("h2", { textContent: "Draft" }), el("p", { className: "soft", textContent: "The draft appears here once the agent knows the goal, the customers and the products." })); return; }
  const big = d.discount >= 25 || d.audience >= 10000, stage = { draft: 0, waiting_for_lead: 1, live: 3 }[d.status] ?? 0;
  const steps = ["Manager approves", big ? "Lead approves" : "Lead not needed", "Live in the shop"];
  const path = el("div", { className: "path" }, ...steps.map((name, i) => el("span", { textContent: name, className: stage > i || (d.status === "live") ? "done" : stage === i ? "now" : "" })));
  const facts = el("div", { className: "facts" }, ...[["Discount", `${d.discount}%`], ["Customers", d.segment], ["Audience", d.audience.toLocaleString("en")]].map(([name, value]) => el("div", {}, el("b", { textContent: value }), name)));
  const editable = may("campaign.draft");
  const rows = open.catalogue.map((p) => {
    const inside = d.products.includes(p.sku), after = (p.price * (1 - d.discount / 100)).toFixed(0);
    const price = el("td"); inside ? price.append(el("s", { textContent: p.price }), ` SAR ${after}`) : price.append(`SAR ${p.price}`);
    const row = el("tr", { className: inside ? "" : "out" }, el("td", {}, el("div", { textContent: p.name }), el("small", { className: "soft", textContent: `${p.sku}, ${p.stock} in stock` })), price);
    if (editable) row.append(el("td", {}, el("button", { textContent: inside ? "Leave out" : "Include", onclick: () => send(`${inside ? "leave out" : "include"} ${p.sku}`) })));
    return row;
  });
  const actions = el("div", { className: "actions" });
  if (d.status === "draft" && may("campaign.approve")) actions.append(el("button", { className: "main", textContent: `Approve version ${d.version}`, onclick: () => act("approval", { version: d.version }) }));
  if (d.status === "waiting_for_lead" && may("campaign.approve_big")) actions.append(el("button", { className: "main", textContent: `Approve version ${d.version}`, onclick: () => act("lead-approval", { version: d.version }) }));
  if (d.status === "waiting_for_lead" && !may("campaign.approve_big")) actions.append(el("p", { className: "soft", textContent: "The marketing lead has to approve this one too." }));
  if (open.live_version && may("campaign.stop")) actions.append(el("button", { textContent: `Take version ${open.live_version} down`, onclick: () => act("stop") }));
  const older = open.live_version && open.live_version !== d.version ? el("p", { className: "soft", textContent: `Customers still see version ${open.live_version}.` }) : "";
  box.replaceChildren(el("div", { className: "row" }, el("h2", { textContent: `Version ${d.version}` }), pill(d.status)), path, older, facts,
    el("div", { className: "message", dir: "rtl", lang: "ar", textContent: d.message_ar }), el("div", { className: "message", textContent: d.message_en }), el("table", {}, el("tbody", {}, ...rows)), actions);
}

$("login").querySelector("form").onsubmit = async (event) => {
  event.preventDefault();
  $("login-error").textContent = "";
  try { await api("/login", { username: $("username").value, password: $("password").value }); $("password").value = ""; await start(); }
  catch (error) { $("login-error").textContent = error.message; }
};
$("say").querySelector("form").onsubmit = (event) => { event.preventDefault(); const text = $("text").value.trim(); if (text && !busy) { $("text").value = ""; send(text); } };
$("logout").onclick = async () => { await api("/logout", {}); show("login"); };
start().catch(() => show("login"));
