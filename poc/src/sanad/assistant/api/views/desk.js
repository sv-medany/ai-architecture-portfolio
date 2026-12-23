"use strict";
const $ = (id) => document.getElementById(id);
const STEPS = ["Read and check", "Split into clauses", "Embed", "Build a new index", "Ask the test questions", "Switch"];
let shown = "", mine = new Set();

async function call(path, method = "GET", body) {
  const answer = await fetch(path, { method, headers: { "content-type": "application/json" }, body: body && JSON.stringify(body) });
  if (answer.status === 401 && path !== "/desk/login") show(false);
  const data = answer.headers.get("content-type")?.includes("json") ? await answer.json() : null;
  if (!answer.ok) throw new Error(typeof data?.detail === "string" ? data.detail : "That didn't work. Please try again");
  return data;
}

function show(signedIn) { $("login").hidden = signedIn; $("app").hidden = !signedIn; }

function line(name, number, step) {
  const item = document.createElement("li"), mark = document.createElement("i"), title = document.createElement("b"), time = document.createElement("span"), detail = document.createElement("small");
  item.className = !step ? "" : step.ok ? "ok" : "bad";
  mark.textContent = !step ? number : step.ok ? "\u2713" : "\u2715";
  title.textContent = name;
  time.textContent = step ? `${Math.round(step.seconds * 1000)} ms` : "";
  detail.textContent = step ? step.detail : "waiting";
  item.append(mark, title, time, detail);
  return item;
}

async function drawRun() {
  const run = (await call("/policies")).runs[0], now = JSON.stringify(run ?? null);
  if (now === shown) return;
  const first = shown === "";
  shown = now;
  if (!run) return;
  $("state").hidden = true; $("note").textContent = "";
  for (let done = first ? run.steps.length : 0; done <= run.steps.length; done++) {          // one step at a time, so people can follow
    $("steps").replaceChildren(...STEPS.map((name, i) => line(name, i + 1, i < done ? run.steps[i] : null)));
    if (!first) await new Promise((next) => setTimeout(next, 350));
  }
  $("state").hidden = false; $("state").textContent = run.status; $("state").className = `pill ${run.status}`;
  $("note").textContent = run.status === "live" ? `Live after ${run.seconds} s. Customers never waited.` : "Stopped here. Customers still get the old index. Withdraw the document to continue.";
}

async function drawDesk() {
  const desk = await call("/desk/policies");
  $("files").replaceChildren(...desk.documents.map((name) => {
    const button = document.createElement("button");
    button.textContent = mine.has(name) ? `${name}  \u2715` : name; button.className = mine.has(name) ? "new" : ""; button.title = `Withdraw ${name}`;
    button.onclick = async () => { if (confirm(`Withdraw ${name}?`)) { await call(`/desk/policies/${name}`, "DELETE"); mine.delete(name); drawDesk(); } };
    return button;
  }));
  const last = desk.changes[0];
  $("last").textContent = last ? `Last change: ${last.editor} ${last.action} ${last.document}` : "No changes yet";
}

async function start() {
  try { $("who").textContent = (await call("/desk/me")).full_name + ", policy team"; } catch { return; }
  show(true); await drawDesk(); await drawRun();
}

$("login").querySelector("form").onsubmit = async (event) => {
  event.preventDefault(); $("login-error").textContent = "";
  try { await call("/desk/login", "POST", { username: $("username").value, password: $("password").value }); $("password").value = ""; start(); } catch (error) { $("login-error").textContent = error.message; }
};
$("logout").onclick = async () => { await call("/desk/logout", "POST"); show(false); };
$("file").onchange = async () => { const file = $("file").files[0]; if (file) $("text").value = await file.text(); };
$("publish").onclick = async () => {
  $("message").textContent = "";
  try { const { document } = await call("/desk/policies", "POST", { text: $("text").value }); mine.add(document); $("text").value = ""; $("file").value = ""; drawDesk(); } catch (error) { $("message").textContent = error.message; }
};
setInterval(() => { if (!$("app").hidden) drawRun().catch(() => {}); }, 800);
start();
