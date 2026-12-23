
import { useEffect, useState } from "react";
import Dashboard from "./pages/Dashboard.jsx";
import { checkHealth } from "./services/api.js";

export default function App() {
  const [backendStatus, setBackendStatus] = useState("checking");

  useEffect(() => {
    let active = true;

    checkHealth()
      .then((data) => {
        if (active) {
          setBackendStatus(data?.status === "online" ? "online" : "offline");
        }
      })
      .catch(() => {
        if (active) setBackendStatus("offline");
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">TG</div>
          <div>
            <h1>TRACE<span>GATE</span></h1>
            <p>INCIDENT INTELLIGENCE</p>
          </div>
        </div>

        <div className="sidebar-label">WORKSPACE</div>
        <nav className="side-nav">
          <a className="nav-item active" href="#overview">
            <span className="nav-icon">◫</span> Overview
          </a>
          <a className="nav-item" href="#incident-input">
            <span className="nav-icon">＋</span> New investigation
          </a>
          <a className="nav-item" href="#rca-report">
            <span className="nav-icon">⌁</span> RCA reports
          </a>
        </nav>

        <div className="sidebar-label system-label">SYSTEM</div>
        <div className="system-card">
          <span className={`status-dot ${backendStatus}`} />
          <div>
            <strong>Backend service</strong>
            <p>{backendStatus === "checking" ? "Connecting..." : backendStatus}</p>
          </div>
        </div>

        <div className="sidebar-footer">
          <div className="footer-line" />
          <p>TRACEGATE · LEVEL 01</p>
          <span>Read-only intelligence</span>
        </div>
      </aside>

      <div className="main-shell">
        <header className="topbar">
          <div>
            <span className="breadcrumb">Workspace</span>
            <span className="breadcrumb-separator">/</span>
            <strong>Incident Operations</strong>
          </div>

          <div className="topbar-right">
            <span className="environment-tag">DEVELOPMENT</span>
            <div className="topbar-status">
              <span className={`status-dot ${backendStatus}`} />
              API {backendStatus}
            </div>
          </div>
        </header>

        <main className="main-content">
          <Dashboard />
        </main>
      </div>
    </div>
  );
}
