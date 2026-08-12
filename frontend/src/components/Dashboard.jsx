import React, { useState, useEffect } from "react";
import axios from "axios";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine } from "recharts";

export default function Dashboard({ token }) {
  const [readings, setReadings] = useState([]);
  const [device, setDevice] = useState("");
  const [loading, setLoading] = useState(true);

  const fetchData = async () => {
    try {
      const res = await axios.get("/api/v1/readings", {
        headers: { Authorization: `Bearer ${token}` },
        params: { limit: 100 },
      });
      setReadings(res.data || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchData(); const iv = setInterval(fetchData, 30000); return () => clearInterval(iv); }, [token]);

  const chartData = readings.slice(0, 50).reverse().map((r) => ({
    time: new Date(r.timestamp).toLocaleTimeString(),
    cpm: r.cpm,
    usv: r.usv_per_hour,
  }));

  const latest = readings[0] || {};
  const severity = latest.usv_per_hour
    ? (latest.usv_per_hour < 0.5 ? "safe" : latest.usv_per_hour < 1 ? "elevated" : latest.usv_per_hour < 100 ? "high" : "extreme")
    : "unknown";

  const severityColors = { safe: "#27ae60", elevated: "#f39c12", high: "#e74c3c", extreme: "#8e0000", unknown: "#888" };

  return (
    <div>
      <h1 style={{ color: "#1a3a5c" }}>Dashboard</h1>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "1rem", marginBottom: "1.5rem" }}>
        <div className="card" style={{ background: "#fff", borderRadius: "10px", padding: "1.2rem", boxShadow: "0 1px 4px rgba(0,0,0,.08)", textAlign: "center" }}>
          <div style={{ fontSize: ".85rem", color: "#888" }}>Current CPM</div>
          <div style={{ fontSize: "2rem", fontWeight: 700, color: "#1a3a5c" }}>{latest.cpm ?? "—"}</div>
        </div>
        <div className="card" style={{ background: "#fff", borderRadius: "10px", padding: "1.2rem", boxShadow: "0 1px 4px rgba(0,0,0,.08)", textAlign: "center" }}>
          <div style={{ fontSize: ".85rem", color: "#888" }}>Dose Rate (µSv/h)</div>
          <div style={{ fontSize: "2rem", fontWeight: 700, color: severityColors[severity] }}>{latest.usv_per_hour?.toFixed(3) ?? "—"}</div>
        </div>
        <div className="card" style={{ background: "#fff", borderRadius: "10px", padding: "1.2rem", boxShadow: "0 1px 4px rgba(0,0,0,.08)", textAlign: "center" }}>
          <div style={{ fontSize: ".85rem", color: "#888" }}>Severity</div>
          <div style={{ fontSize: "1.3rem", fontWeight: 700, color: severityColors[severity], textTransform: "uppercase" }}>{severity}</div>
        </div>
        <div className="card" style={{ background: "#fff", borderRadius: "10px", padding: "1.2rem", boxShadow: "0 1px 4px rgba(0,0,0,.08)", textAlign: "center" }}>
          <div style={{ fontSize: ".85rem", color: "#888" }}>Device</div>
          <div style={{ fontSize: "1.1rem", fontWeight: 600, color: "#1a3a5c" }}>{latest.device_id || "—"}</div>
        </div>
      </div>

      <div className="card" style={{ background: "#fff", borderRadius: "10px", padding: "1.2rem", boxShadow: "0 1px 4px rgba(0,0,0,.08)" }}>
        <h3 style={{ marginTop: 0 }}>Live CPM (last 50 readings)</h3>
        <ResponsiveContainer width="100%" height={250}>
          <LineChart data={chartData}>
            <XAxis dataKey="time" tick={{ fontSize: 10 }} />
            <YAxis />
            <Tooltip />
            <ReferenceLine y={0} stroke="#e74c3c" strokeDasharray="3 3" label="Alert" />
            <Line type="monotone" dataKey="cpm" stroke="#1a3a5c" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="card" style={{ background: "#fff", borderRadius: "10px", padding: "1.2rem", boxShadow: "0 1px 4px rgba(0,0,0,.08)", marginTop: "1rem" }}>
        <h3 style={{ marginTop: 0 }}>Dose Rate (µSv/h) — last 50</h3>
        <ResponsiveContainer width="100%" height={200}>
          <LineChart data={chartData}>
            <XAxis dataKey="time" tick={{ fontSize: 10 }} />
            <YAxis />
            <Tooltip />
            <ReferenceLine y={0.5} stroke="#f39c12" strokeDasharray="3 3" label="Elevated" />
            <ReferenceLine y={1} stroke="#e74c3c" strokeDasharray="3 3" label="High" />
            <Line type="monotone" dataKey="usv" stroke="#27ae60" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}