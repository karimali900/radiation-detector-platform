import React, { useState } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Dashboard from "./components/Dashboard";
import LiveFeed from "./components/LiveFeed";
import History from "./components/History";
import Alerts from "./components/Alerts";
import Devices from "./components/Devices";
import Login from "./components/Login";
import Layout from "./components/Layout";

function App() {
  const [token, setToken] = useState(localStorage.getItem("token") || "");

  const login = (t) => {
    localStorage.setItem("token", t);
    setToken(t);
  };

  const logout = () => {
    localStorage.removeItem("token");
    setToken("");
  };

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login onLogin={login} />} />
        <Route
          path="/*"
          element={
            token ? (
              <Layout token={token} onLogout={logout}>
                <Routes>
                  <Route index element={<Navigate to="/dashboard" />} />
                  <Route path="dashboard" element={<Dashboard token={token} />} />
                  <Route path="live" element={<LiveFeed token={token} />} />
                  <Route path="history" element={<History token={token} />} />
                  <Route path="alerts" element={<Alerts token={token} />} />
                  <Route path="devices" element={<Devices token={token} />} />
                </Routes>
              </Layout>
            ) : (
              <Navigate to="/login" />
            )
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;