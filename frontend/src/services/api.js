const BASE = "http://localhost:8000/api/v1";

export async function scanImage(imageFile, locationId) {
  const form = new FormData();
  form.append("image", imageFile);
  form.append("location_id", locationId);
  const res = await fetch(`${BASE}/scans`, { method: "POST", body: form });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getProducts() {
  const res = await fetch(`${BASE}/products`);
  return res.json();
}