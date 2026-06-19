const BASE = "http://localhost:8000/api/v1";

export async function scanImage(imageFile, locationCode, hint = "", overrideConf = false) {
  const form = new FormData();
  form.append("image", imageFile);
  form.append("location_code", locationCode);
  form.append("hint", hint);
  form.append("override_confidence", overrideConf);
  const res = await fetch(`${BASE}/scans`, { method: "POST", body: form });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Scan failed");
  }
  return res.json();
}

export async function getInventory(filters = {}) {
  const params = new URLSearchParams(filters).toString();
  const res = await fetch(`${BASE}/inventory${params ? "?" + params : ""}`);
  return res.json();
}

export async function getScanLogs(limit = 20) {
  const res = await fetch(`${BASE}/inventory/logs?limit=${limit}`);
  return res.json();
}

export async function getProducts() {
  const res = await fetch(`${BASE}/products`);
  return res.json();
}

export async function createProduct(data) {
  const res = await fetch(`${BASE}/products`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to create product");
  return res.json();
}