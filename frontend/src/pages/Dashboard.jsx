import { useState } from "react";
import IncidentForm from "../components/IncidentForm.jsx";
import RcaReport from "../components/RcaReport.jsx";
import { analyzeIncident, submitHumanDecision } from "../services/api.js";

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

  async function handleDecision(decision, comment) {
    if (!report?.incident_id) return;
    setError("");
    try {
      const updated = await submitHumanDecision(report.incident_id, decision, comment);
      setReport((prev) => ({
        ...prev,
        approval_status: updated.approval_status,
        human_decision: updated.human_decision,
      }));
    } catch (err) {
      setError(err.message || "Failed to record decision.");
    }
  }

  return (
    <>
      <div className="tg-page-header">
        <div>
          <h1>Incidents</h1>
          <p>Investigate abnormal signals, review evidence-backed root causes, and approve or reject proposed fixes.</p>
        </div>
        <span className="tg-pill">Human gate enforced</span>
      </div>

      {error && (
        <div className="tg-error">
          <span>{error}</span>
          <button type="button" className="tg-btn-ghost" onClick={() => setError("")}>Dismiss</button>
        </div>
      )}

      <div className="tg-grid">
        <IncidentForm onAnalyze={handleAnalyze} loading={loading} />
        <RcaReport report={report} loading={loading} onDecision={handleDecision} />
      </div>
    </>
  );
}
