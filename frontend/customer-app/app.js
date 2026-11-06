// Talk ONLY to the API (see docs/API.md), never to the database.
const API = "/api";

// Helper: api("/products") or api("/chat", { method: "POST", body: JSON.stringify({...}) })
async function api(path, options = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

// TODO: build the app
