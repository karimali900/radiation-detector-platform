import React, { useState, useEffect } from "react";
import axios from "axios";

export default function Devices({ token }) {
  const [devices, setDevices] = useState([]);
  const [name, setName] = useState("");
  const [model, setModel] = useState("");
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");

  const fetchDevices = async () => {
    try {
      const res = await axios.get("/api/v1/devices", { headers: { Authorization: `Bearer ${token}` } });
      setDevices(res.data || []);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => { fetchDevices(); }, [token]);

  const register = async (e) => {
    e.preventDefault();
    try {
      await axios.post("/api/v1/devices/register", { name, model, lat: +lat, lon: +lon }, { headers: { Authorization: `Bearer ${token}` } });
      setName(""); setModel(""); setLat(""); setLon("");
      fetchDevices();
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div>
      <h1 style={{ color: "#1a3a5c" }}>Devices</h1>
      <form onSubmit={register} style={{ display: "flex", gap: "0.5rem", marginBottom: "1.5rem", flexWrap: "wrap" }}>
        <input placeholder="Device name" value={name} onChange={(e) => setName(e.target.value)} required style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid #ccc" }} />
        <input placeholder="Model" value={model} onChange={(e) => setModel(e.target.value)} style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid #ccc" }} />
        <input placeholder="Lat" value={lat} onChange={(e) => setLat(e.target.value)} style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid #ccc", width: "80px" }} />
        <input placeholder="Lon" value={lon} onChange={(e) => setLon(e.target.value)} style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid #ccc", width: "80px" }} />
        <button type="submit" style={{ padding: "0.5rem 1rem", background: "#1a3a5c", color: "#fff", border: "none", borderRadius: "6px", cursor: "pointer" }}>Register</button>
      </form>

      <table style={{ width: "100%", borderCollapse: "collapse", background: "#fff", borderRadius: "10px", overflow: "hidden", boxShadow: "0 1px 4px rgba(0,0,0,.08)" }}>
        <thead style={{ background: "#1a3a5c", color: "#fff" }}>
          <tr><th style={{ padding: "0.5rem" }}>ID</th><th>Name</th><th>Model</th><th>Location</th><th>Last Seen</th></tr>
        </thead>
        <tbody>
          {devices.map((d) => (
            <tr key={d.id} style={{ borderBottom: "1px solid #eee" }}>
              <td style={{ padding: "0.5rem" }}>{d.id}</td>
              <td>{d.name}</td>
              <td>{d.model || "—"}</td>
              <td>{d.lat ? `${d.lat.toFixed(3)}, ${d.lon.toFixed(3)}` : "—"}</td>
              <td>{d.last_seen ? new Date(d.last_seen).toLocaleString() : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}