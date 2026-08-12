import React, { useState, useEffect, useRef } from "react";

export default function LiveFeed({ token }) {
  const [readings, setReadings] = useState([]);
  const wsRef = useRef(null);

  const wsUrl = () => {
    const proto = location.protocol === "https:" ? "wss" : "ws";
    return `${proto}://${location.host}/api/v1/readings/live`;
  };

  const connect = () => {
    const ws = new WebSocket(wsUrl());
    wsRef.current = ws;
    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.type === "reading") {
          setReadings((prev) => [msg.data, ...prev].slice(0, 50));
        }
      } catch (e) {
        // ignore parse errors
      }
    };
    ws.onclose = () => {
      setTimeout(connect, 3000);
    };
  };

  useEffect(() => {
    connect();
    return () => { wsRef.current && wsRef.current.close(); };
  }, [token]);

  return (
    <div>
      <h1 style={{ color: "#1a3a5c" }}>Live Feed</h1>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "1rem" }}>
        {readings.map((r, i) => (
          <div key={i} style={{ background: "#fff", borderRadius: "10px", padding: "1rem", boxShadow: "0 1px 4px rgba(0,0,0,.08)" }}>
            <div style={{ fontSize: ".75rem", color: "#888" }}>{new Date(r.timestamp).toLocaleTimeString()}</div>
            <div style={{ fontWeight: 700, color: "#1a3a5c" }}>{r.device_id}</div>
            <div>CPM: <strong>{r.cpm}</strong></div>
            <div>µSv/h: <strong style={{ color: (r.usv_per_hour || 0) < 0.3 ? "#27ae60" : (r.usv_per_hour || 0) < 1 ? "#f39c12" : "#e74c3c" }}>{(r.usv_per_hour || 0).toFixed(3)}</strong></div>
            {r.lat && <div>📍 {r.lat.toFixed(4)}, {r.lon.toFixed(4)}</div>}
          </div>
        ))}
      </div>
      {readings.length === 0 && <p style={{ textAlign: "center", color: "#888", marginTop: "3rem" }}>Waiting for live readings…</p>}
    </div>
  );
}