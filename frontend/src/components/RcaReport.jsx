import { useState } from "react";

function severityTone(sev) {
  if (sev === "critical" || sev === "high") return "red";
  if (sev === "medium") return "amber";
  return "green";
}

function approvalTone(status) {
  if (status === "approved") return "green";
  if (status === "rejected") return "red";
  if (status === "more_investigation") return "blue";
  return "amber";
}

export default function RcaReport({ report, loading, onDecision }) {
  const [tab, setTab] = useState("summary");
  const [comment, setComment] = useState("");
  const [deciding, setDeciding] = useState(false);
  const [gateFeedback, setGateFeedback] = useState(null);

  if (loading) {
    return (
      <section className="tg-panel">
        <div className="tg-empty">
          <div className="tg-spinner" style={{ width: 22, height: 22, borderTopColor: "var(--accent)", borderColor: "var(--border-strong)", margin: "0 auto" }} />
          <h3>Investigating incident</h3>
          <p>Running detection, read-only evidence collection, hybrid RCA, validation, and remediation proposal.</p>
          <div className="tg-progress-list">
            <div>1. Filtering signals &amp; classifying failure</div>
            <div>2. Collecting logs, schemas &amp; dependencies</div>
            <div>3. Evaluating hypotheses &amp; running hybrid RCA</div>
            <div>4. Validating citations &amp; preparing proposal</div>
          </div>
        </div>
      </section>
    );
  }

  if (!report) {
    return (
      <section className="tg-panel">
        <div className="tg-empty">
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#52525b" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" style={{ margin: "0 auto" }}>
            <circle cx="11" cy="11" r="8" />
            <line x1="21" y1="21" x2="16.65" y2="16.65" />
          </svg>
          <h3>No active investigation</h3>
          <p>Select a sample incident or upload a custom JSON bundle on the left, then click Run Analysis.</p>
        </div>
      </section>
    );
  }

  const confidencePct = Math.round((report.confidence ?? 0) * 100);
  const evidence = report.evidence || [];
  const diagnosisSupported = report.diagnosis_type === "evidence_supported";
  const validationPassed = report.validation?.is_valid;
  const rem = report.remediation;

  async function handleGate(decision) {
    if (!onDecision) return;
    setDeciding(true);
    setGateFeedback(null);
    try {
      await onDecision(decision, comment);
      const labels = {
        approved: `Approved and saved to ${report.incident_id}_approval_package.json (no automated changes applied).`,
        rejected: `Rejected and recorded in ${report.incident_id}_approval_package.json.`,
        more_investigation: `Flagged for more investigation. Add extra logs/metrics on the left and click Run Analysis.`,
      };
      setGateFeedback({ tone: approvalTone(decision), text: labels[decision] || `Recorded: ${decision}` });
      setComment("");
    } catch {
      setGateFeedback({ tone: "red", text: "Failed to save decision. Check that the backend API is running." });
    } finally {
      setDeciding(false);
    }
  }

  return (
    <section className="tg-panel">
      {/* Header */}
      <div className="tg-report-hero">
        <div className="tg-report-top">
          <div>
            <div className="tg-badges">
              <span className="tg-id">{report.incident_id}</span>
              <span className={`tg-badge ${severityTone(report.severity)}`}>
                {report.severity || "unknown"} severity
              </span>
              <span className={`tg-badge ${diagnosisSupported ? "green" : "amber"}`}>
                {diagnosisSupported ? "Evidence supported" : "Insufficient evidence"}
              </span>
              <span className={`tg-badge ${validationPassed ? "green" : "amber"}`}>
                {validationPassed ? "Validation passed" : "Needs review"}
              </span>
            </div>
            <h2 className="tg-report-title">{report.summary}</h2>
          </div>
          <span className={`tg-badge ${approvalTone(report.approval_status)}`}>
            {report.approval_status || "pending"}
          </span>
        </div>
      </div>

      {/* Key Metrics Strip */}
      <div className="tg-meta-strip">
        <div className="tg-meta-cell">
          <span>Failure class</span>
          <strong title={report.failure_class}>{report.failure_class || "unknown"}</strong>
        </div>
        <div className="tg-meta-cell">
          <span>Affected component</span>
          <strong title={report.first_affected_component}>{report.first_affected_component || "unknown"}</strong>
        </div>
        <div className="tg-meta-cell">
          <span>Confidence estimate</span>
          <strong>{confidencePct}%</strong>
        </div>
        <div className="tg-meta-cell">
          <span>Evidence collected</span>
          <strong>{evidence.length} items</strong>
        </div>
      </div>

      {/* Tabs */}
      <div className="tg-tabs">
        <button type="button" className={`tg-tab ${tab === "summary" ? "active" : ""}`} onClick={() => setTab("summary")}>
          Summary
        </button>
        <button type="button" className={`tg-tab ${tab === "evidence" ? "active" : ""}`} onClick={() => setTab("evidence")}>
          Evidence &amp; Timeline ({evidence.length})
        </button>
        <button type="button" className={`tg-tab ${tab === "remediation" ? "active" : ""}`} onClick={() => setTab("remediation")}>
          Remediation
        </button>
        <button type="button" className={`tg-tab ${tab === "artifacts" ? "active" : ""}`} onClick={() => setTab("artifacts")}>
          Audit &amp; Files
        </button>
      </div>

      {/* Tab Body */}
      <div className="tg-tab-body">
        {tab === "summary" && (
          <>
            <div>
              <h3 className="tg-section-title">Likely root cause</h3>
              <div className="tg-callout">{report.likely_root_cause}</div>
            </div>

            {report.symptom && (
              <div>
                <h3 className="tg-section-title">Observed symptom</h3>
                <p style={{ margin: 0, fontSize: 13, color: "var(--text-2)" }}>{report.symptom}</p>
              </div>
            )}

            {report.causal_chain?.length > 0 && (
              <div>
                <h3 className="tg-section-title">Causal chain</h3>
                <div className="tg-steps">
                  {report.causal_chain.map((step, i) => (
                    <div className="tg-step" key={i}>{step}</div>
                  ))}
                </div>
              </div>
            )}

            {(report.llm_assessment || report.deterministic_assessment) && (
              <div>
                <h3 className="tg-section-title">Hybrid RCA reconciliation</h3>
                <div className="tg-kv-grid">
                  <div className="tg-kv">
                    <span>Decision</span>
                    <strong>{report.rca_decision || "unknown"}</strong>
                  </div>
                  <div className="tg-kv">
                    <span>Selected playbook</span>
                    <strong>{report.selected_playbook || "None"}</strong>
                  </div>
                </div>
              </div>
            )}

            {report.security_flags?.length > 0 && (
              <div className="tg-error" style={{ marginBottom: 0 }}>
                <div>
                  <strong style={{ display: "block", marginBottom: 2 }}>Untrusted data flagged</strong>
                  <span>{report.security_flags.map((f) => `${f.location}: ${f.note}`).join(" · ")}</span>
                </div>
              </div>
            )}

            {report.alert_groups?.length > 0 && (
              <div>
                <h3 className="tg-section-title">
                  Alert grouping ({report.grouped_alerts_count || 0} alerts → {report.alert_groups.length} group{report.alert_groups.length === 1 ? "" : "s"})
                </h3>
                <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                  {report.alert_groups.map((g, i) => (
                    <div className="tg-kv" key={i}>
                      <span>{g.service} / {g.component}</span>
                      <strong>{(g.alert_ids || []).join(", ")}</strong>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {report.missing_evidence?.length > 0 && (
              <div>
                <h3 className="tg-section-title">Missing evidence</h3>
                <ul className="tg-list">
                  {report.missing_evidence.map((m, i) => <li key={i}>{m}</li>)}
                </ul>
              </div>
            )}
          </>
        )}

        {tab === "evidence" && (
          <>
            <div>
              <h3 className="tg-section-title">Collected evidence</h3>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {evidence.map((item) => (
                  <div className="tg-evidence-row" key={item.evidence_id}>
                    <span className="tg-id" style={{ alignSelf: "start" }}>{item.evidence_id}</span>
                    <div>
                      <div className="tg-evidence-source">{item.source}</div>
                      <p className="tg-evidence-detail">{item.detail}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {report.timeline?.length > 0 && (
              <div>
                <h3 className="tg-section-title">Incident timeline</h3>
                <div className="tg-steps">
                  {report.timeline.map((item, i) => (
                    <div className="tg-step" key={i}>
                      <span style={{ fontFamily: "var(--mono)", fontSize: 11, color: "var(--text-3)", marginRight: 8 }}>
                        {item.timestamp}
                      </span>
                      <span style={{ color: "var(--text)" }}>{item.event}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {report.hypotheses?.length > 0 && (
              <div>
                <h3 className="tg-section-title">Hypotheses evaluated</h3>
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {report.hypotheses.map((h, i) => (
                    <div className="tg-kv" key={h.hypothesis_id || i}>
                      <span>{h.hypothesis_id || `H${i + 1}`} · {h.status}</span>
                      <p style={{ margin: "4px 0 0", fontSize: 12.5, color: "var(--text-2)" }}>{h.hypothesis}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </>
        )}

        {tab === "remediation" && (
          <>
            {rem ? (
              <>
                <div className="tg-kv-grid">
                  <div className="tg-kv">
                    <span>Status</span>
                    <strong style={{ color: "#fbbf24" }}>Proposed (Not Applied)</strong>
                  </div>
                  <div className="tg-kv">
                    <span>Fix type</span>
                    <strong>{rem.fix_type}</strong>
                  </div>
                  <div className="tg-kv">
                    <span>Target repository</span>
                    <strong>{rem.target_repository}</strong>
                  </div>
                  <div className="tg-kv">
                    <span>Target file / config</span>
                    <strong>{rem.target_file_or_config}</strong>
                  </div>
                </div>

                <div>
                  <h3 className="tg-section-title">{rem.title}</h3>
                  <div className="tg-callout">{rem.proposed_change}</div>
                </div>

                {rem.impacted_components?.length > 0 && (
                  <div>
                    <h3 className="tg-section-title">Impacted components</h3>
                    <div className="tg-badges">
                      {rem.impacted_components.map((c) => <span className="tg-id" key={c}>{c}</span>)}
                    </div>
                  </div>
                )}

                {rem.risks?.length > 0 && (
                  <div>
                    <h3 className="tg-section-title">Risks</h3>
                    <ul className="tg-list">
                      {rem.risks.map((r, i) => <li key={i}>{r}</li>)}
                    </ul>
                  </div>
                )}

                {rem.validation_plan?.length > 0 && (
                  <div>
                    <h3 className="tg-section-title">Validation plan</h3>
                    <ul className="tg-list">
                      {rem.validation_plan.map((v, i) => <li key={i}>{v}</li>)}
                    </ul>
                  </div>
                )}

                <div>
                  <h3 className="tg-section-title">Rollback considerations</h3>
                  <p style={{ margin: 0, fontSize: 13, color: "var(--text-2)" }}>{rem.rollback_considerations}</p>
                </div>
              </>
            ) : (
              <p style={{ margin: 0, color: "var(--text-3)" }}>No remediation data available.</p>
            )}
          </>
        )}

        {tab === "artifacts" && (
          <>
            {report.usage_summary && (
              <div>
                <h3 className="tg-section-title">Usage &amp; latency</h3>
                <div className="tg-kv-grid">
                  <div className="tg-kv">
                    <span>Input tokens</span>
                    <strong>{report.usage_summary.input_tokens ?? 0}</strong>
                  </div>
                  <div className="tg-kv">
                    <span>Output tokens</span>
                    <strong>{report.usage_summary.output_tokens ?? 0}</strong>
                  </div>
                  <div className="tg-kv">
                    <span>Tool calls</span>
                    <strong>{report.usage_summary.tool_calls ?? 0}</strong>
                  </div>
                  <div className="tg-kv">
                    <span>LLM duration</span>
                    <strong>{report.usage_summary.duration_seconds ?? 0}s</strong>
                  </div>
                </div>
              </div>
            )}

            {report.generated_files && (
              <div>
                <h3 className="tg-section-title">Generated outputs</h3>
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {Object.entries(report.generated_files).map(([k, path]) => (
                    <div className="tg-kv" key={k}>
                      <span>{k.replaceAll("_", " ")}</span>
                      <strong>{path}</strong>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {report.loops?.length > 0 && (
              <div>
                <h3 className="tg-section-title">Recorded investigation loops ({report.loops.length})</h3>
                <ul className="tg-list">
                  {report.loops.map((l, i) => (
                    <li key={i}>
                      Loop {l.loop_number}: {l.from_stage} → {l.to_stage} ({l.reason})
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}
      </div>

      {/* Persistent Human Approval Gate */}
      <div className="tg-gate-box">
        <div className="tg-gate-head">
          <div>
            <strong>Human approval gate</strong>
            <p>
              {report.human_decision
                ? `Decision recorded: '${report.human_decision.decision}' by ${report.human_decision.reviewer}. No automated changes were applied.`
                : "Review the diagnosis and proposed fix before approving, rejecting, or requesting more investigation."}
            </p>
          </div>
          <span className={`tg-badge ${approvalTone(report.approval_status)}`}>
            {report.approval_status || "pending"}
          </span>
        </div>

        {onDecision && (
          <>
            <input
              type="text"
              className="tg-input"
              placeholder="Add an optional reviewer comment..."
              value={comment}
              onChange={(e) => setComment(e.target.value)}
            />
            <div className="tg-gate-actions">
              <button
                type="button"
                className={`tg-btn-decision approve ${report.approval_status === "approved" ? "is-selected" : ""}`}
                disabled={deciding}
                onClick={() => handleGate("approved")}
              >
                {deciding ? "Saving..." : report.approval_status === "approved" ? "✓ Approved" : "Approve"}
              </button>
              <button
                type="button"
                className={`tg-btn-decision investigate ${report.approval_status === "more_investigation" ? "is-selected" : ""}`}
                disabled={deciding}
                onClick={() => handleGate("more_investigation")}
              >
                {report.approval_status === "more_investigation" ? "✓ Investigation requested" : "Request more investigation"}
              </button>
              <button
                type="button"
                className={`tg-btn-decision reject ${report.approval_status === "rejected" ? "is-selected" : ""}`}
                disabled={deciding}
                onClick={() => handleGate("rejected")}
              >
                {report.approval_status === "rejected" ? "✓ Rejected" : "Reject"}
              </button>
            </div>

            {(gateFeedback || report.human_decision) && (
              <div className={`tg-gate-feedback ${gateFeedback?.tone || approvalTone(report.approval_status)}`}>
                <strong>{gateFeedback ? gateFeedback.text : `Saved '${report.human_decision.decision}' by ${report.human_decision.reviewer}`}</strong>
                {report.human_decision?.comment && (
                  <span>Note: "{report.human_decision.comment}"</span>
                )}
                {report.human_decision?.decided_at && (
                  <small>{new Date(report.human_decision.decided_at).toLocaleString()}</small>
                )}
              </div>
            )}
          </>
        )}
      </div>

      <div className="tg-footer-note">
        <span>{report.read_only_notice || "Analysis only. No changes have been applied."}</span>
        <span>Structural validation only</span>
      </div>
    </section>
  );
}
