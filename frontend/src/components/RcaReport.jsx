
function DetailList({ items }) {
  if (!items?.length) return null;

  return (
    <ul className="detail-list">
      {items.map((item, index) => (
        <li key={index}>{item}</li>
      ))}
    </ul>
  );
}

export default function RcaReport({ report, loading }) {
  if (loading) {
    return (
      <section className="panel report-panel loading-panel">
        <div className="panel-overline">AI INVESTIGATION ENGINE</div>
        <div className="loading-animation">
          <div className="loading-orbit">
            <span />
          </div>
        </div>
        <h3>Investigating incident</h3>
        <p>Collecting evidence and evaluating possible root causes...</p>

        <div className="analysis-steps">
          <div className="analysis-step complete">
            <span>✓</span> Incident submitted
          </div>
          <div className="analysis-step active">
            <span>◌</span> Running detection and investigation
          </div>
          <div className="analysis-step">
            <span>03</span> Root cause analysis
          </div>
          <div className="analysis-step">
            <span>04</span> Evidence validation
          </div>
        </div>
      </section>
    );
  }

  if (!report) {
    return (
      <section className="panel report-panel empty-report" id="rca-report">
        <div className="panel-header">
          <div>
            <div className="panel-overline">AI DIAGNOSTICS</div>
            <h3>Root cause analysis</h3>
            <p>Investigation results will appear here.</p>
          </div>
          <span className="step-number">02</span>
        </div>

        <div className="empty-illustration">
          <div className="empty-circle">
            <span>⌕</span>
          </div>
          <div className="empty-orbit orbit-one" />
          <div className="empty-orbit orbit-two" />
        </div>

        <h4>Awaiting incident data</h4>
        <p className="empty-description">
          Select an incident bundle and run the analysis. NEXUS AI will
          investigate the supplied evidence and generate a structured
          diagnosis.
        </p>

        <div className="empty-features">
          <span>01 · Detection</span>
          <span>02 · Investigation</span>
          <span>03 · RCA</span>
        </div>
      </section>
    );
  }

  const confidencePct = Math.round((report.confidence ?? 0) * 100);
  const evidence = report.evidence || [];
  const diagnosisSupported = report.diagnosis_type === "evidence_supported";
  const validationPassed = report.validation?.is_valid;

  return (
    <section className="panel report-panel result-panel" id="rca-report">
      <div className="panel-header">
        <div>
          <div className="panel-overline">AI DIAGNOSTICS · COMPLETED</div>
          <h3>Root cause analysis</h3>
          <p>{report.incident_id} · {report.summary}</p>
        </div>
        <span className="result-check">✓</span>
      </div>

      <div className="result-status-row">
        <span className={`diagnosis-status ${diagnosisSupported ? "supported" : "uncertain"}`}>
          <span className="status-dot" />
          {diagnosisSupported ? "Evidence supported" : "Insufficient evidence"}
        </span>
        <span className="validation-status">
          {validationPassed ? "✓ Validation passed" : "⚠ Needs review"}
        </span>
      </div>

      <div className="result-metrics">
        <div>
          <span>SEVERITY</span>
          <strong className={`severity-value ${report.severity}`}>
            {report.severity || "Unknown"}
          </strong>
        </div>
        <div>
          <span>CONFIDENCE ESTIMATE</span>
          <strong>{confidencePct}%</strong>
        </div>
        <div>
          <span>EVIDENCE ITEMS</span>
          <strong>{evidence.length}</strong>
        </div>
      </div>

      <div className="confidence-track">
        <div style={{ width: `${Math.min(100, Math.max(0, confidencePct))}%` }} />
      </div>
      <p className="confidence-disclaimer">
        Model-reported confidence estimate; not a calibrated probability.
      </p>

      <div className="report-divider" />

      <div className="report-section">
        <div className="report-section-heading">
          <span className="section-icon">◎</span>
          <h4>Incident overview</h4>
        </div>
        <div className="info-grid">
          <div>
            <span>Failure class</span>
            <strong>{report.failure_class || "Unknown"}</strong>
          </div>
          <div>
            <span>Affected component</span>
            <strong>{report.first_affected_component || "Unknown"}</strong>
          </div>
        </div>
        <p className="report-copy">{report.symptom}</p>
      </div>

      <div className="report-section root-cause-section">
        <div className="report-section-heading">
          <span className="section-icon violet-icon">✳</span>
          <h4>Likely root cause</h4>
        </div>
        <p className="root-cause-text">{report.likely_root_cause}</p>
      </div>

      {report.causal_chain?.length > 0 && (
        <div className="report-section">
          <div className="report-section-heading">
            <span className="section-icon">⌁</span>
            <h4>Causal chain</h4>
          </div>
          <div className="causal-timeline">
            {report.causal_chain.map((step, index) => (
              <div className="causal-step" key={index}>
                <div className="timeline-marker">{String(index + 1).padStart(2, "0")}</div>
                <p>{step}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {report.correlations?.length > 0 && (
        <div className="report-section">
          <div className="report-section-heading">
            <span className="section-icon green-icon">⌘</span>
            <h4>Evidence correlations</h4>
          </div>
          {report.correlations.map((correlation, index) => (
            <div className="correlation-card" key={index}>
              <p>{correlation.relationship}</p>
              <div className="reference-list">
                {correlation.evidence_refs?.map((ref) => (
                  <span key={ref}>{ref}</span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="report-section">
        <div className="report-section-heading">
          <span className="section-icon">▤</span>
          <h4>Collected evidence</h4>
          <span className="count-tag">{evidence.length}</span>
        </div>
        <div className="evidence-list">
          {evidence.map((item) => (
            <div className="evidence-item" key={item.evidence_id}>
              <span className="evidence-id">{item.evidence_id}</span>
              <div>
                <span className="evidence-source">{item.source}</span>
                <p>{item.detail}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {report.hypotheses?.length > 0 && (
        <div className="report-section">
          <div className="report-section-heading">
            <span className="section-icon">❖</span>
            <h4>Hypothesis evaluation</h4>
            <span className="count-tag">{report.hypotheses.length}</span>
          </div>
          {report.hypotheses.map((hyp, index) => (
            <div className="correlation-card" key={hyp.hypothesis_id || index}>
              <p>
                <strong>{hyp.hypothesis_id || `H${index + 1}`}</strong> ({hyp.status || "unverified"}): {hyp.hypothesis}
              </p>
              {hyp.verification_note && (
                <p className="confidence-disclaimer">{hyp.verification_note}</p>
              )}
              {hyp.supporting_evidence_refs?.length > 0 && (
                <div className="reference-list">
                  {hyp.supporting_evidence_refs.map((ref) => (
                    <span key={ref}>{ref}</span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {(report.llm_assessment || report.deterministic_assessment) && (
        <div className="report-section">
          <div className="report-section-heading">
            <span className="section-icon violet-icon">⇄</span>
            <h4>Hybrid RCA comparison</h4>
          </div>
          <div className="info-grid">
            <div>
              <span>RCA decision</span>
              <strong>{report.rca_decision || "unknown"}</strong>
            </div>
            <div>
              <span>Selected playbook</span>
              <strong>{report.selected_playbook || "None"}</strong>
            </div>
          </div>
          {report.llm_assessment && (
            <div className="correlation-card">
              <p><strong>LLM assessment ({report.llm_assessment.diagnosis_type || "n/a"}):</strong> {report.llm_assessment.likely_root_cause || "Not available"}</p>
            </div>
          )}
          {report.deterministic_assessment && (
            <div className="correlation-card">
              <p><strong>Deterministic playbook ({report.deterministic_assessment.playbook || report.deterministic_assessment.status || "n/a"}):</strong> {report.deterministic_assessment.diagnosis?.likely_root_cause || report.deterministic_assessment.likely_root_cause || "No deterministic diagnosis"}</p>
            </div>
          )}
        </div>
      )}

      {report.timeline?.length > 0 && (
        <div className="report-section">
          <div className="report-section-heading">
            <span className="section-icon">◷</span>
            <h4>Incident timeline</h4>
            <span className="count-tag">{report.timeline.length}</span>
          </div>
          <div className="causal-timeline">
            {report.timeline.map((item, index) => (
              <div className="causal-step" key={index}>
                <div className="timeline-marker">{String(index + 1).padStart(2, "0")}</div>
                <p><strong>{item.timestamp}</strong> [{item.source}] — {item.event}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {report.security_flags?.length > 0 && (
        <div className="report-section missing-section">
          <div className="report-section-heading">
            <span className="section-icon amber-icon">!</span>
            <h4>Untrusted data flags</h4>
          </div>
          <DetailList items={report.security_flags.map((f) => `${f.location}: ${f.note}`)} />
        </div>
      )}

      {report.missing_evidence?.length > 0 && (
        <div className="report-section missing-section">
          <div className="report-section-heading">
            <span className="section-icon amber-icon">!</span>
            <h4>Missing evidence</h4>
          </div>
          <DetailList items={report.missing_evidence} />
        </div>
      )}

      <div className="approval-card">
        <div>
          <span className="approval-icon">◇</span>
          <div>
            <strong>Human review required</strong>
            <p>No remediation has been executed.</p>
          </div>
        </div>
        <span className="pending-tag">{report.approval_status || "pending"}</span>
      </div>

      {report.generated_files && (
        <div className="generated-files">
          <h4>Generated reports</h4>
          {Object.entries(report.generated_files).map(([key, path]) => (
            <div className="file-row" key={key}>
              <span>▤</span>
              <div>
                <strong>{key.replaceAll("_", " ")}</strong>
                <p>{path}</p>
              </div>
            </div>
          ))}
        </div>
      )}

      {report.validation?.validation_scope && (
        <p className="validation-disclaimer">
          Validation scope: {report.validation.validation_scope}
        </p>
      )}

      {report.read_only_notice && (
        <div className="readonly-notice">
          ◈ {report.read_only_notice}
        </div>
      )}
    </section>
  );
}
