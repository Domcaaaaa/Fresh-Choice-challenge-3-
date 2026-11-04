// Customer mobile app (PWA) — starter. Talks ONLY to the API.
const API = "/api";
const DEMO_CUSTOMER_ID = 2; // Anna from seed.py — replace once login exists

async function api(path, options = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

function card(p) {
  return `<div class="card">
      <strong>${p.name}</strong>
      <span>€ ${p.price.toFixed(2)}</span>
      <small>Aisle ${p.aisle ?? "?"} · Shelf ${p.shelf ?? "?"}</small>
    </div>`;
}

async function refresh() {
  const loc = document.getElementById("location").value;
  const recs = await api(`/recommendations?customer=${DEMO_CUSTOMER_ID}&location=${loc}`);
  document.getElementById("recommendations").innerHTML = recs.map(card).join("") || "No suggestions yet.";
}

async function init() {
  const locations = await api("/locations");
  const select = document.getElementById("location");
  select.innerHTML = locations.map((l) => `<option value="${l.id}">${l.town}</option>`).join("");
  select.addEventListener("change", refresh);

  const products = await api("/products");
  document.getElementById("products").innerHTML = products.map(card).join("");

  await refresh();
}

init().catch((e) => alert(e.message));
