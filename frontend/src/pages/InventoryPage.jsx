import { useEffect, useState } from "react";
import { getInventory, getScanLogs } from "../services/api";

export default function InventoryPage() {
  const [items, setItems]   = useState([]);
  const [logs, setLogs]     = useState([]);
  const [filter, setFilter] = useState("");
  const [tab, setTab]       = useState("stock");

  useEffect(() => {
    getInventory().then(setItems);
    getScanLogs(20).then(setLogs);
  }, []);

  const filtered = items.filter(i =>
    i.sku.toLowerCase().includes(filter.toLowerCase()) ||
    i.name.toLowerCase().includes(filter.toLowerCase())
  );

  return (
    <div style={{ maxWidth: 760, margin: "32px auto", padding: "0 16px", fontFamily: "sans-serif" }}>
      <h2>Inventory</h2>

      <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
        <button onClick={() => setTab("stock")}
          style={{ fontWeight: tab === "stock" ? 600 : 400 }}>Stock</button>
        <button onClick={() => setTab("logs")}
          style={{ fontWeight: tab === "logs" ? 600 : 400 }}>Scan logs</button>
      </div>

      {tab === "stock" && (
        <>
          <input value={filter} onChange={e => setFilter(e.target.value)}
            placeholder="Filter by SKU or name…" style={{ marginBottom: 12, width: "100%" }} />
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
            <thead>
              <tr style={{ background: "#f5f5f5" }}>
                {["SKU","Name","Category","Location","Qty","Updated"].map(h =>
                  <th key={h} style={{ padding: "8px 10px", textAlign: "left",
                    borderBottom: "1px solid #ddd" }}>{h}</th>
                )}
              </tr>
            </thead>
            <tbody>
              {filtered.map((item, i) => (
                <tr key={i} style={{ borderBottom: "1px solid #eee" }}>
                  <td style={{ padding: "7px 10px", fontFamily: "monospace" }}>{item.sku}</td>
                  <td style={{ padding: "7px 10px" }}>{item.name}</td>
                  <td style={{ padding: "7px 10px", color: "#666" }}>{item.category}</td>
                  <td style={{ padding: "7px 10px" }}>{item.location_id}</td>
                  <td style={{ padding: "7px 10px", fontWeight: 500,
                    color: item.quantity <= 5 ? "#c00" : "inherit" }}>{item.quantity}</td>
                  <td style={{ padding: "7px 10px", color: "#888", fontSize: 11 }}>
                    {item.last_updated?.slice(0, 16)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}

      {tab === "logs" && (
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
          <thead>
            <tr style={{ background: "#f5f5f5" }}>
              {["SKU","Confidence","Count","Barcode","Hash","Time"].map(h =>
                <th key={h} style={{ padding: "8px 10px", textAlign: "left",
                  borderBottom: "1px solid #ddd" }}>{h}</th>
              )}
            </tr>
          </thead>
          <tbody>
            {logs.map(log => (
              <tr key={log.id} style={{ borderBottom: "1px solid #eee" }}>
                <td style={{ padding: "7px 10px", fontFamily: "monospace" }}>
                  {log.recognized_sku || "—"}
                </td>
                <td style={{ padding: "7px 10px" }}>{log.confidence}</td>
                <td style={{ padding: "7px 10px" }}>{log.scanned_count}</td>
                <td style={{ padding: "7px 10px" }}>{log.barcode_detected ? "yes" : "no"}</td>
                <td style={{ padding: "7px 10px", fontFamily: "monospace",
                  fontSize: 10 }}>{log.image_hash?.slice(0, 8)}</td>
                <td style={{ padding: "7px 10px", color: "#888",
                  fontSize: 11 }}>{log.created_at?.slice(0, 16)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}