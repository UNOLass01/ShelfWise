import { useState } from "react";
import { createProduct, getInventory } from "../services/api";

const CATEGORIES = ["Food", "Fasteners", "Plumbing", "Electronics", "Clothing", "Other"];

export default function NewProductModal({ suggestedName, locationCode, onClose, onCreated }) {
  const [name, setName]         = useState(suggestedName || "");
  const [category, setCategory] = useState("Other");
  const [desc, setDesc]         = useState("");
  const [sku, setSku]           = useState("");
  const [saving, setSaving]     = useState(false);
  const [error, setError]       = useState(null);

  async function handleCreate() {
    if (!name.trim()) return setError("Product name is required");
    setSaving(true); setError(null);
    try {
      const product = await createProduct({
        name: name.trim(),
        category,
        description: desc,
        suggested_sku: sku.trim().toUpperCase() || undefined,
      });
      onCreated(product);
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.4)",
      display: "flex", alignItems: "center", justifyContent: "center", zIndex: 100 }}>
      <div style={{ background: "#fff", borderRadius: 10, padding: 24,
        width: 420, boxShadow: "0 4px 24px rgba(0,0,0,0.15)" }}>
        <h3 style={{ margin: "0 0 16px" }}>Create new product</h3>

        {error && <div style={{ color: "#c00", fontSize: 13, marginBottom: 8 }}>{error}</div>}

        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <input value={name} onChange={e => setName(e.target.value)}
            placeholder="Product name (required)" />
          <select value={category} onChange={e => setCategory(e.target.value)}>
            {CATEGORIES.map(c => <option key={c}>{c}</option>)}
          </select>
          <input value={desc} onChange={e => setDesc(e.target.value)}
            placeholder="Description (optional)" />
          <input value={sku} onChange={e => setSku(e.target.value)}
            placeholder="Custom SKU (leave blank to auto-generate)" />
          <div style={{ fontSize: 12, color: "#888" }}>
            Auto-generated SKU preview: <b>{category.toUpperCase().slice(0,4)}-{name.toUpperCase().replace(/[^A-Z0-9]/g," ").trim().split(" ").slice(0,3).join("-")}</b>
          </div>
        </div>

        <div style={{ display: "flex", gap: 8, marginTop: 16, justifyContent: "flex-end" }}>
          <button onClick={onClose} disabled={saving}>Cancel</button>
          <button onClick={handleCreate} disabled={saving}>
            {saving ? "Creating…" : "Create product"}
          </button>
        </div>
      </div>
    </div>
  );
}