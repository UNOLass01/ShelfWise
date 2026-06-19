import { useState } from "react";
import { scanImage } from "../services/api";
import NewProductModal from "../components/NewProductModal";

export default function ScanPage() {
  const [file, setFile]               = useState(null);
  const [locationCode, setLocation]   = useState("A-01-A");
  const [hint, setHint]               = useState("");
  const [overrideConf, setOverride]   = useState(false);
  const [result, setResult]           = useState(null);
  const [loading, setLoading]         = useState(false);
  const [error, setError]             = useState(null);
  const [showModal, setShowModal]     = useState(false);

  async function handleScan() {
    if (!file) return;
    setLoading(true); setError(null); setResult(null);
    try {
      const data = await scanImage(file, locationCode, hint, overrideConf);
      setResult(data);
      if (!data.matched && data.suggestions.length === 0) setShowModal(true);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ maxWidth: 560, margin: "32px auto", padding: "0 16px", fontFamily: "sans-serif" }}>
      <h2>Scan product</h2>

      <div style={{ display: "flex", flexDirection: "column", gap: 10, marginBottom: 16 }}>
        <input type="file" accept="image/*" onChange={e => setFile(e.target.files[0])} />
        <input value={locationCode} onChange={e => setLocation(e.target.value)}
          placeholder="Location code e.g. A-01-A" />
        <input value={hint} onChange={e => setHint(e.target.value)}
          placeholder="Operator hint (optional)" />
        <label style={{ fontSize: 13, display: "flex", gap: 6, alignItems: "center" }}>
          <input type="checkbox" checked={overrideConf}
            onChange={e => setOverride(e.target.checked)} />
          Override low confidence
        </label>
        <button onClick={handleScan} disabled={loading || !file}>
          {loading ? "Scanning…" : "Scan"}
        </button>
      </div>

      {error && (
        <div style={{ padding: 10, background: "#fee", borderRadius: 6, color: "#900", fontSize: 13 }}>
          {error}
        </div>
      )}

      {result && (
        <div style={{ marginTop: 16 }}>
          <div style={{ padding: 12, background: result.matched ? "#efe" : "#fef3cd",
            borderRadius: 8, marginBottom: 10, fontSize: 13 }}>
            <strong>{result.summary}</strong><br />
            Method: {result.barcode_detected ? "Barcode" : "AI"} ·
            Confidence: {result.confidence}
          </div>

          {result.matched && (
            <div style={{ padding: 12, border: "1px solid #ddd", borderRadius: 8, fontSize: 13 }}>
              <div><b>SKU:</b> {result.product.sku}</div>
              <div><b>Name:</b> {result.product.name}</div>
              <div><b>Category:</b> {result.product.category}</div>
            </div>
          )}

          {!result.matched && result.suggestions.length > 0 && (
            <div>
              <p style={{ fontSize: 13, fontWeight: 500 }}>Did you mean?</p>
              {result.suggestions.map(p => (
                <div key={p.id} style={{ padding: "6px 10px", border: "1px solid #eee",
                  borderRadius: 6, marginBottom: 6, fontSize: 13, cursor: "pointer" }}
                  onClick={() => setHint(p.name)}>
                  {p.sku} — {p.name}
                </div>
              ))}
              <button onClick={() => setShowModal(true)} style={{ marginTop: 8 }}>
                + Create as new product
              </button>
            </div>
          )}

          {!result.matched && result.suggestions.length === 0 && (
            <button onClick={() => setShowModal(true)}>+ Create as new product</button>
          )}
        </div>
      )}

      {showModal && (
        <NewProductModal
          suggestedName={result?.raw_gemma_output?.match(/PRODUCT:\s*(.+)/)?.[1] || ""}
          locationCode={locationCode}
          onClose={() => setShowModal(false)}
          onCreated={p => { setShowModal(false); alert(`Created: ${p.sku}`); }}
        />
      )}
    </div>
  );
}