import { BrowserRouter, Routes, Route, Link } from "react-router-dom";
import ScanPage from "./pages/ScanPage";
import InventoryPage from "./pages/InventoryPage";

export default function App() {
  return (
    <BrowserRouter>
      <nav style={{ padding: "12px 24px", borderBottom: "1px solid #eee",
        display: "flex", gap: 20, fontFamily: "sans-serif", fontSize: 14 }}>
        <Link to="/">Scan</Link>
        <Link to="/inventory">Inventory</Link>
      </nav>
      <Routes>
        <Route path="/"         element={<ScanPage />} />
        <Route path="/inventory" element={<InventoryPage />} />
      </Routes>
    </BrowserRouter>
  );
}