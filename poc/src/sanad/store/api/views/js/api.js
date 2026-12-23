import { $ } from "./dom.js";

export const customer = () => $("customer").value;

export async function readHome() {
  return (await fetch(`/api/home?customer=${customer()}`)).json();
}

export async function readSettings() {
  return (await fetch("/api/settings")).json();
}

/** Tells the shop what this customer did. Kinds: view, cart, purchase. */
export async function record(kind, sku) {
  const answer = await fetch("/api/events", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ customer: customer(), kind, sku }) });
  return answer.ok;
}
