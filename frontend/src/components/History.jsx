import React, { useState, useEffect } from "react";
import axios from "axios";

export default function History({ token }) {
  const [data, setData] = useState([]);
  const [deviceId, setDeviceId] = useState("");
  const [hours, setHours] = useState(24);
  const [area, setArea] = useState("");
  const [loading, setLoading] = useState(false);

  const fetchData = async () => {
    setLoading(true);
    try {
      const params = { limit: 500, start: new Date(Date.now() - hours * 3600000).toISOString() };
      if (deviceId) params.device_id = deviceId;
      if (area) params.area = area;
      const res = await axios.get("/api/v1/readings", { headers: { Authorization: `Bearer ${token}` }, params });
      setData(res.data || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchData(); }, []);

  const csvUrl = `/api/v1/reports/export.csv?limit=10000${area ? `&area=${area}` : ""}`;

  return (
    <div>
      <h1 style={{ color: "#1a3a5c" }}>History</h1>
      <div style={{ display: "flex", gap: "1rem", marginBottom: "1rem", flexWrap: "wrap" }}>
        <input placeholder="Device ID" value={deviceId} onChange={(e) => setDeviceId(e.target.value)} style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid #ccc" }} />
        <select value={hours} onChange={(e) => setHours(+e.target.value)} style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid #ccc" }}>
          <option value={1}>Last 1 hour</option>
          <option value={6}>Last 6 hours</option>
          <option value={24}>Last 24 hours</option>
          <option value={168}>Last 7 days</option>
        </select>
        <select value={area} onChange={(e) => setArea(e.target.value)} style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid #ccc" }}>
          <option value="">All areas</option>
          <option value="egypt">Egypt</option>
        </select>
        <button onClick={fetchData} style={{ padding: "0.5rem 1rem", background: "#1a3a5c", color: "#fff", border: "none", borderRadius: "6px", cursor: "pointer" }}>Search</button>
        <a href={csvUrl} style={{ padding: "0.5rem 1rem", background: "#27ae60", color: "#fff", borderRadius: "6px", textDecoration: "none" }}>Export CSV</a>
      </div>
      {loading && <p>Loading…</p>}
      <table style={{ width: "100%", borderCollapse: "collapse", background: "#fff", borderRadius: "10px", overflow: "hidden", boxShadow: "0 1px 4px rgba(0,0,0,.08)" }}>
        <thead style={{ background: "#1a3a5c", color: "#fff" }}>
          <tr>
            <th style={{ padding: "0.5rem" }}>Time</th>
            <th style={{ padding: "0.5rem" }}>Device</th>
            <th style={{ padding: "0.5rem" }}>CPM</th>
            <th style={{ padding: "0.5rem" }}>µSv/h</th>
            <th style={{ padding: "0.5rem" }}>Severity</th>
          </tr>
        </thead>
        <tbody>
          {data.map((r, i) => (
            <tr key={i} style={{ borderBottom: "1px solid #eee" }}>
              <td style={{ padding: "0.5rem" }}>{new Date(r.timestamp).toLocaleString()}</td>
              <td style={{ padding: "0.5rem" }}>{r.device_id}</td>
              <td style={{ padding: "0.5rem" }}>{r.cpm}</td>
              <td style={{ padding: "0.5rem" }}>{(r.usv_per_hour || 0).toFixed(3)}</td>
              <td style={{ padding: "0.5rem", color: (r.usv_per_hour || 0) < 0.5 ? "#27ae60" : (r.usv_per_hour || 0) < 1 ? "#f39c12" : (r.usv_per_hour || 0) < 100 ? "#e67e22" : "#8e0000", fontWeight: 600 }}>
                {(r.usv_per_hour || 0) < 0.5 ? "safe" : (r.usv_per_hour || 0) < 1 ? "elevated" : (r.usv_per_hour || 0) < 100 ? "high" : "extreme"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}