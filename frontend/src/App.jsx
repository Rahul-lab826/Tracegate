import { useEffect, useState } from "react";
import Dashboard from "./pages/Dashboard.jsx";
import { checkHealth } from "./services/api.js";

export default function App() {
  const [backendStatus, setBackendStatus] = useState("checking");

  useEffect(() => {
    let active = true;
    checkHealth()
      .then((data) => {
        if (active) setBackendStatus(data?.status === "online" ? "online" : "offline");
      })
      .catch(() => {
        if (active) setBackendStatus("offline");
      });
    return () => { active = false; };
  }, []);

  return (
    <div className="tg-shell">
      <header className="tg-topbar">
        <div className="tg-brand">
          <div className="tg-logo">TG</div>
          <span className="tg-brand-name">TraceGate</span>
          <span className="tg-slash">/</span>
          <span className="tg-brand-sub">Incident Investigation</span>
        </div>

        <div className="tg-topbar-right">
          <span className="tg-pill">Read-only mode</span>
          <span className="tg-pill">
            <span className={`tg-dot ${backendStatus}`} />
            API {backendStatus}
          </span>
        </div>
      </header>

      <main className="tg-main">
        <Dashboard />
      </main>
    </div>
  );
}
