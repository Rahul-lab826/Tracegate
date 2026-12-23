
import { useState } from "react";
import IncidentForm from "../components/IncidentForm.jsx";
import RcaReport from "../components/RcaReport.jsx";
import Agentic3DScene from "../components/Agentic3DScene.jsx";
import { analyzeIncident } from "../services/api.js";

export default function Dashboard() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleAnalyze(payload) {
    setLoading(true);
    setError("");
    setReport(null);

    try {
      const result = await analyzeIncident(payload);
      setReport(result);
    } catch (err) {
      setError(err.message || "Failed to analyze incident.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="dashboard" id="overview">
      <section className="welcome-section hero-3d-section">
        <div className="hero-copy">
          <div className="eyebrow">
            <span className="eyebrow-dot" />
            TRACEGATE · AGENTIC INCIDENT INTELLIGENCE
          </div>
          <h2>Incident Operations</h2>
          <p>
            Observe abnormal signals, trace evidence across logs and schemas,
            and deliver evidence-backed root cause diagnoses behind a strict
            human approval gate.
          </p>
          <div className="hero-badges">
            <span>Read-Only Verified</span>
            <span>Hybrid LLM + Playbooks</span>
            <span>Human Gate Enforced</span>
          </div>
        </div>

        <Agentic3DScene loading={loading} report={report} />

        <div className="level-tag">
          <span>LEVEL</span>
          <strong>01</strong>
          <small>OBSERVE · DETECT · DIAGNOSE</small>
        </div>
      </section>

      <section className="overview-grid">
        <div className="overview-card">
          <div className="overview-icon blue">◎</div>
          <div>
            <span>Analysis engine</span>
            <strong>LangGraph</strong>
            <small>Workflow orchestration</small>
          </div>
        </div>

        <div className="overview-card">
          <div className="overview-icon violet">✳</div>
          <div>
            <span>RCA intelligence</span>
            <strong>LLM-powered</strong>
            <small>Evidence-based diagnosis</small>
          </div>
        </div>

        <div className="overview-card">
          <div className="overview-icon green">⌕</div>
          <div>
            <span>Execution mode</span>
            <strong>Read-only</strong>
            <small>No infrastructure changes</small>
          </div>
        </div>

        <div className="overview-card">
          <div className="overview-icon amber">◷</div>
          <div>
            <span>Current analysis</span>
            <strong>{loading ? "Running..." : report ? "Completed" : "Ready"}</strong>
            <small>
              {report ? report.incident_id : "Awaiting incident input"}
            </small>
          </div>
        </div>
      </section>

      {error && (
        <div className="error-banner">
          <strong>Analysis failed</strong>
          <span>{error}</span>
        </div>
      )}

      <div className="section-heading" id="incident-input">
        <div>
          <span className="section-kicker">01 / INPUT</span>
          <h3>Incident investigation</h3>
          <p>Provide an incident bundle to start the analysis workflow.</p>
        </div>
        <span className="readonly-tag">READ-ONLY MODE</span>
      </div>

      <section className="workspace-grid">
        <IncidentForm onAnalyze={handleAnalyze} loading={loading} />
        <RcaReport report={report} loading={loading} />
      </section>

      <footer className="dashboard-footer">
        <span>TraceGate © 2026</span>
        <span>Built for evidence-backed incident diagnosis</span>
        <span>Human oversight required</span>
      </footer>
    </div>
  );
}
