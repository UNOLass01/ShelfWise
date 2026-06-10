import { useState } from "react";
import { scanImage } from "./services/api";

export default function App() {
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  async function handleScan() {
    if (!file) return;
    setLoading(true);
    try {
      const data = await scanImage(file, "LOC-001");
      setResult(data);
    } catch (e) {
      alert(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ maxWidth: 480, margin: "40px auto", fontFamily: "sans-serif" }}>
      <h1>Warehouse Scanner</h1>
      <input type="file" accept="image/*" onChange={e => setFile(e.target.files[0])} />
      <button onClick={handleScan} disabled={loading || !file}>
        {loading ? "Scanning..." : "Scan"}
      </button>
      {result && (
        <pre style={{ marginTop: 20, background: "#f5f5f5", padding: 12 }}>
          {JSON.stringify(result, null, 2)}
        </pre>
      )}
    </div>
  );
}