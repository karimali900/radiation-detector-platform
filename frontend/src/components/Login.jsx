import React, { useState } from "react";
import axios from "axios";
import { useNavigate } from "react-router-dom";

export default function Login({ onLogin }) {
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  const handleLogin = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await axios.post(
        "/api/v1/auth/login",
        new URLSearchParams({ username: email, password }),
        { headers: { "Content-Type": "application/x-www-form-urlencoded" } }
      );
      onLogin(res.data.access_token);
      navigate("/dashboard");
    } catch (err) {
      setError(err.response?.status === 401 ? "Incorrect email or password" : "Login failed. Is the backend running?");
    } finally {
      setBusy(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    if (password.length < 8) {
      setError("Password must be at least 8 characters");
      setBusy(false);
      return;
    }
    if (password !== confirm) {
      setError("Passwords do not match");
      setBusy(false);
      return;
    }
    try {
      await axios.post("/api/v1/auth/register", { email, password, name: name || email.split("@")[0] });
      const res = await axios.post(
        "/api/v1/auth/login",
        new URLSearchParams({ username: email, password }),
        { headers: { "Content-Type": "application/x-www-form-urlencoded" } }
      );
      onLogin(res.data.access_token);
      navigate("/dashboard");
    } catch (err) {
      setError(err.response?.status === 409 ? "Email already registered" : "Registration failed");
    } finally {
      setBusy(false);
    }
  };

  const inputStyle = { width: "100%", padding: "0.6rem", borderRadius: "8px", border: "1px solid #ccc", boxSizing: "border-box" };
  const labelStyle = { display: "block", marginBottom: "0.3rem", fontWeight: 600 };

  return (
    <div style={{ display: "flex", alignItems: "center", justifyContent: "center", minHeight: "100vh", background: "linear-gradient(135deg, #0c1628, #1a3a5c)" }}>
      <div style={{ background: "#fff", borderRadius: "12px", padding: "2rem", width: "400px", maxWidth: "90vw", boxShadow: "0 8px 30px rgba(0,0,0,.2)" }}>
        <h2 style={{ textAlign: "center", marginBottom: "1.5rem", color: "#1a3a5c" }}>☢ Radiation Platform</h2>

        <div style={{ display: "flex", marginBottom: "1.5rem", background: "#eef2f7", borderRadius: "8px", overflow: "hidden" }}>
          <button type="button" onClick={() => { setMode("login"); setError(""); }}
            style={{ flex: 1, padding: "0.5rem", border: "none", cursor: "pointer", fontWeight: 600, background: mode === "login" ? "#1a3a5c" : "transparent", color: mode === "login" ? "#fff" : "#555" }}>
            Login
          </button>
          <button type="button" onClick={() => { setMode("register"); setError(""); }}
            style={{ flex: 1, padding: "0.5rem", border: "none", cursor: "pointer", fontWeight: 600, background: mode === "register" ? "#1a3a5c" : "transparent", color: mode === "register" ? "#fff" : "#555" }}>
            Register
          </button>
        </div>

        <form onSubmit={mode === "login" ? handleLogin : handleRegister}>
          {mode === "register" && (
            <div style={{ marginBottom: "1rem" }}>
              <label style={labelStyle}>Name</label>
              <input type="text" value={name} onChange={(e) => setName(e.target.value)} style={inputStyle} placeholder="Optional" />
            </div>
          )}
          <div style={{ marginBottom: "1rem" }}>
            <label style={labelStyle}>Email</label>
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required style={inputStyle} placeholder="you@example.com" />
          </div>
          <div style={{ marginBottom: "1rem" }}>
            <label style={labelStyle}>Password</label>
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required style={inputStyle} placeholder={mode === "register" ? "At least 8 characters" : "Password"} />
          </div>
          {mode === "register" && (
            <div style={{ marginBottom: "1rem" }}>
              <label style={labelStyle}>Confirm Password</label>
              <input type="password" value={confirm} onChange={(e) => setConfirm(e.target.value)} required style={inputStyle} placeholder="Repeat password" />
            </div>
          )}
          {error && <p style={{ color: "#e74c3c", textAlign: "center", fontSize: ".85rem" }}>{error}</p>}
          <button type="submit" disabled={busy} style={{ width: "100%", padding: "0.7rem", background: "#1a3a5c", color: "#fff", border: "none", borderRadius: "8px", cursor: "pointer", fontWeight: 600, opacity: busy ? 0.6 : 1 }}>
            {busy ? "Please wait…" : mode === "login" ? "Login" : "Create Account"}
          </button>
        </form>

        {mode === "login" && <p style={{ marginTop: "1rem", fontSize: ".8rem", textAlign: "center", color: "#888" }}>Default: admin@test.com / admin123</p>}
      </div>
    </div>
  );
}