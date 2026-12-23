const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...children) => { const node = Object.assign(document.createElement(tag), props); node.append(...children); return node; };
const row = (...cells) => el("tr", {}, ...cells.map((c) => el("td", {}, c)));
const pill = (text, kind) => el("span", { className: `pill ${kind}`, textContent: text });

async function refresh() {
  const states = await (await fetch("/api/system")).json();
  const by = Object.fromEntries(states.map((s) => [s.name, s.detail]));
  $("services").replaceChildren(...states.map((s) => pill(`${s.name}: ${s.is_up ? "up" : "down"}`, s.is_up ? "live" : "down")));
  const policies = by["Customer assistant"], offers = by["Campaign service"]?.items ?? [];
  $("policies").replaceChildren(...Object.entries(policies?.live ?? {}).map(([name, clauses]) => pill(`${name}, ${clauses} clauses`, "")));
  $("runs").replaceChildren(...(policies?.runs ?? []).map((r) => row(pill(r.status, r.status), String(r.clauses), String(r.embedded), `${r.seconds} s`, r.note)));
  $("live").replaceChildren(...(offers.length ? offers.map((o) => row(o.segment, `${o.discount}%`, o.products.join(", "))) : [row("None yet", "", "")]));
}

(async () => {
  const settings = await (await fetch("/api/settings")).json();
  $("portal").href = settings.portal_page; $("assistant").href = settings.assistant_page;
  await refresh(); setInterval(() => refresh().catch(() => {}), 2000);
})();
