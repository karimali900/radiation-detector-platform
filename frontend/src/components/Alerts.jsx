import React, { useState, useEffect } from "react";
import axios from "axios";

export default function Alerts({ token }) {
  const [rules, setRules] = useState([]);
  const [events, setEvents] = useState([]);

  const fetchAll = async () => {
    try {
      const [r, e] = await Promise.all([
        axios.get("/api/v1/alerts/rules", { headers: { Authorization: `Bearer ${token}` } }),
        axios.get("/api/v1/alerts/events", { headers: { Authorization: `Bearer ${token}` } }),
      ]);
      setRules(r.data || []);
      setEvents(e.data || []);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => { fetchAll(); }, [token]);

  const acknowledge = async (id) => {
    try {
      await axios.post(`/api/v1/alerts/events/${id}/ack`, {}, { headers: { Authorization: `Bearer ${token}` } });
      fetchAll();
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div>
      <h1 style={{ color: "#1a3a5c" }}>Alerts</h1>
      <h3>Rules</h3>
      <table style={{ width: "100%", borderCollapse: "collapse", background: "#fff", borderRadius: "10px", overflow: "hidden", boxShadow: "0 1px 4px rgba(0,0,0,.08)", marginBottom: "1.5rem" }}>
        <thead style={{ background: "#1a3a5c", color: "#fff" }}>
          <tr><th style={{ padding: "0.5rem" }}>Name</th><th>Metric</th><th>Operator</th><th>Threshold</th><th>Severity</th></tr>
        </thead>
        <tbody>
          {rules.map((r, i) => (
            <tr key={i} style={{ borderBottom: "1px solid #eee" }}>
              <td style={{ padding: "0.5rem" }}>{r.name}</td>
              <td>{r.metric}</td>
              <td>{r.operator}</td>
              <td>{r.threshold}</td>
              <td style={{ fontWeight: 600 }}>{r.severity}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>Events</h3>
      <table style={{ width: "100%", borderCollapse: "collapse", background: "#fff", borderRadius: "10px", overflow: "hidden", boxShadow: "0 1px 4px rgba(0,0,0,.08)" }}>
        <thead style={{ background: "#1a3a5c", color: "#fff" }}>
          <tr><th style={{ padding: "0.5rem" }}>Time</th><th>Device</th><th>Rule</th><th>Value</th><th>Severity</th><th>Status</th><th></th></tr>
        </thead>
        <tbody>
          {events.map((ev, i) => (
            <tr key={i} style={{ borderBottom: "1px solid #eee" }}>
              <td style={{ padding: "0.5rem" }}>{new Date(ev.timestamp).toLocaleString()}</td>
              <td>{ev.device_id}</td>
              <td>{ev.rule_name}</td>
              <td>{ev.trigger_value}</td>
              <td style={{ fontWeight: 600 }}>{ev.severity}</td>
              <td>{ev.acknowledged ? "✅ ack" : "🔴 active"}</td>
              <td>{!ev.acknowledged && <button onClick={() => acknowledge(ev.id)} style={{ padding: "0.3rem 0.6rem", background: "#27ae60", color: "#fff", border: "none", borderRadius: "6px", cursor: "pointer" }}>Ack</button>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}