import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

export default function Layout({ token, onLogout, children }) {
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();

  const links = [
    { to: "/dashboard", label: "Dashboard" },
    { to: "/live", label: "Live Feed" },
    { to: "/history", label: "History" },
    { to: "/alerts", label: "Alerts" },
    { to: "/devices", label: "Devices" },
  ];

  return (
    <div style={{ display: "flex", minHeight: "100vh", fontFamily: "sans-serif" }}>
      <aside
        style={{
          width: open ? 220 : 60,
          background: "#1a3a5c",
          color: "#fff",
          transition: "width 0.2s",
          padding: "1rem",
          flexShrink: 0,
        }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1.5rem" }}>
          <span style={{ fontSize: "1.1rem", whiteSpace: "nowrap" }}>☢ RAD</span>
          <button onClick={() => setOpen(!open)} style={{ background: "none", border: "none", color: "#fff", cursor: "pointer", fontSize: "1.2rem" }}>
            {open ? "✕" : "☰"}
          </button>
        </div>
        <nav style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
          {links.map((l) => (
            <Link
              key={l.to}
              to={l.to}
              style={{ color: "#fff", textDecoration: "none", padding: "0.5rem", borderRadius: "6px", whiteSpace: "nowrap", opacity: open ? 1 : 0, fontSize: open ? "0.9rem" : 0 }}
            >
              {l.label}
            </Link>
          ))}
        </nav>
        <button onClick={onLogout} style={{ marginTop: "auto", background: "#e74c3c", color: "#fff", border: "none", padding: "0.5rem 1rem", borderRadius: "6px", cursor: "pointer", width: "100%", opacity: open ? 1 : 0 }}>
          Logout
        </button>
      </aside>
      <main style={{ flex: 1, padding: "1.5rem", background: "#f0f4f8", overflowY: "auto" }}>
        {children}
      </main>
    </div>
  );
}