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

let reviewsShown = "";
async function drawReviews() {
  const { waiting, causes } = await call("/desk/reviews"), now = JSON.stringify(waiting);
  if (now === reviewsShown) return;                                                     // don't wipe what someone is typing
  reviewsShown = now;
  $("waiting").textContent = waiting.length ? `${waiting.length} waiting` : "all done";
  $("review-list").replaceChildren(...waiting.map((review) => reviewCard(review, causes)));
}

function reviewCard(review, causes) {
  const make = (tag, text = "", kind = "") => Object.assign(document.createElement(tag), { textContent: text, className: kind });
  const card = make("div", "", "review"), question = make("p"), row = make("div", "", "row"), cause = make("select"), proof = make("details");
  question.append(make("b", review.question)); question.dir = "auto";
  const answer = make("p", review.answer); answer.dir = "auto";
  proof.append(make("summary", "What the answer was based on"), make("p", review.evidence || "Nothing"));
  cause.append(...causes.map((name) => make("option", name))); cause.setAttribute("aria-label", "Cause");
  const source = Object.assign(make("input"), { placeholder: "right clause, such as returns-en-v2#3", value: review.evidence.match(/\[([a-z-]+-v\d+#\d+)\]/)?.[1] ?? "" });
  const words = Object.assign(make("input"), { placeholder: "the answer must mention" });
  const save = make("button", "Save review", "main"), error = make("span", "", "error");
  source.setAttribute("aria-label", "Right clause"); words.setAttribute("aria-label", "The answer must mention");
  save.onclick = async () => {
    try {
      const { became_a_test } = await call(`/desk/reviews/${review.turn}`, "POST", { cause: cause.value, source: source.value, must_say: words.value });
      $("reviewed").textContent = became_a_test ? "Saved. This question is now a test: the next version must get it right." : "Saved.";
      await drawReviews();
    } catch (reason) { error.textContent = reason.message; }
  };
  row.append(cause, source, words, save, error);
  card.append(make("span", `Found by the ${review.found_by}: ${review.detail}`, "from"), question, answer, proof, row);
  return card;
}

async function start() {
  try { $("who").textContent = (await call("/desk/me")).full_name + ", policy team"; } catch { return; }
  show(true); await drawDesk(); await drawRun(); await drawReviews();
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
setInterval(() => { if (!$("app").hidden) { drawRun().catch(() => {}); drawReviews().catch(() => {}); } }, 800);
start();
