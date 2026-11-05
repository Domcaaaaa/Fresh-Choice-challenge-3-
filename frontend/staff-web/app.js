// Staff web app — starter. Talks ONLY to the API, never to the database.
const API = "/api";

async function api(path, options = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

async function loadLocations() {
  const locations = await api("/locations");
  const select = document.getElementById("location");
  select.innerHTML = locations
    .map((l) => `<option value="${l.id}">${l.name} (${l.town})</option>`)
    .join("");
  select.addEventListener("change", refresh);
}

async function refresh() {
  const loc = document.getElementById("location").value;

  const stock = await api(`/stock?location=${loc}`);
  document.getElementById("stock").innerHTML = stock
    .map((s) => `<tr class="${s.on_hand <= s.min_level ? "low" : ""}">
        <td>${s.product_name}</td><td>${s.on_hand}</td><td>${s.min_level}</td>
        <td>${s.expiry_date ?? "–"}</td></tr>`)
    .join("");

  const alerts = await api(`/stock/alerts?location=${loc}`);
  const items = [
    ...alerts.low_stock.map((s) => `<li>Low stock: ${s.product_name} (${s.on_hand} left)</li>`),
    ...alerts.expiring_soon.map((s) => `<li>Expires ${s.expiry_date}: ${s.product_name}</li>`),
  ];
  document.getElementById("alerts").innerHTML = items.length ? `<ul>${items.join("")}</ul>` : "No alerts.";

  const tickets = await api("/tickets?status=open");
  document.getElementById("tickets").innerHTML = tickets.length
    ? `<ul>${tickets.map((t) => `<li>#${t.id}: ${t.message}</li>`).join("")}</ul>`
    : "No open tickets.";
}

loadLocations().then(refresh).catch((e) => alert(e.message));
