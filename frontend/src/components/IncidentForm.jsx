import { useState } from "react";

const PRESETS = {
  schema_mismatch: {
    id: "DEMO-001",
    label: "Schema mismatch",
    sub: "Column rename breaks SQL transform",
    payload: {
      incident_id: "DEMO-001",
      source: "simulated_pipeline",
      title: "Daily customer analytics pipeline failed",
      service: "customer-analytics-pipeline",
      observed_at: "2026-12-21T09:15:00+05:30",
      severity_hint: "high",
      logs: [
        "2026-12-21 09:14:58 ERROR SQL execution failed: column customer_id not found",
        "2026-12-21 09:14:58 FAILED transformation build_customer_summary"
      ],
      metrics: {},
      metadata: {
        component: "build_customer_summary",
        pipeline: "daily_customer_analytics"
      },
      schema_before: ["customer_id", "name", "email", "created_at"],
      schema_after: ["client_id", "name", "email", "created_at"],
      recent_changes: [
        "Source schema updated: customer_id renamed to client_id"
      ]
    }
  },
  pipeline_failure: {
    id: "TEST-002",
    label: "Pipeline failure",
    sub: "Insufficient evidence / uncertainty check",
    payload: {
      incident_id: "TEST-002",
      source: "simulated_pipeline",
      title: "Daily inventory processing pipeline failed",
      service: "inventory-processing",
      observed_at: "2026-12-21T10:30:00+05:30",
      severity_hint: "medium",
      logs: [
        "2026-12-21 10:29:55 INFO Pipeline execution started",
        "2026-12-21 10:30:00 ERROR Pipeline failed during task execution",
        "2026-12-21 10:30:01 FAILED task inventory_aggregation"
      ],
      metrics: {},
      metadata: {
        component: "inventory_aggregation",
        pipeline: "daily_inventory_processing"
      },
      schema_before: [],
      schema_after: [],
      recent_changes: []
    }
  },
  api_rate_limit: {
    id: "TEST-003",
    label: "API rate limit",
    sub: "HTTP 429 dependency failure",
    payload: {
      incident_id: "TEST-003",
      source: "simulated_pipeline",
      title: "External inventory API requests are failing",
      service: "inventory-sync-service",
      observed_at: "2026-12-22T10:15:00+05:30",
      severity_hint: "high",
      logs: [
        "2026-12-22 10:14:55 INFO Starting inventory synchronization",
        "2026-12-22 10:15:00 ERROR HTTP 429 Too Many Requests from external inventory API",
        "2026-12-22 10:15:01 ERROR Inventory synchronization request rejected due to rate limit",
        "2026-12-22 10:15:02 FAILED inventory_sync task"
      ],
      metadata: {
        component: "inventory_sync",
        pipeline: "daily_inventory_sync"
      },
      metrics: {
        http_status_code: 429,
        failed_requests: 18
      },
      recent_changes: [
        "No recent deployment information was supplied"
      ]
    }
  }
};

export default function IncidentForm({ onAnalyze, loading }) {
  const [selectedPreset, setSelectedPreset] = useState("schema_mismatch");
  const [uploadedFileName, setUploadedFileName] = useState("");
  const [isDragging, setIsDragging] = useState(false);
  const [rawJson, setRawJson] = useState(
    JSON.stringify(PRESETS.schema_mismatch.payload, null, 2)
  );
  const [parseError, setParseError] = useState("");

  function loadPreset(key) {
    setSelectedPreset(key);
    setUploadedFileName("");
    setParseError("");
    setRawJson(JSON.stringify(PRESETS[key].payload, null, 2));
  }

  function loadJsonFile(file) {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const content = String(reader.result || "");
      setSelectedPreset("custom");
      setUploadedFileName(file.name);
      setRawJson(content);
      try {
        JSON.parse(content);
        setParseError("");
      } catch (err) {
        setParseError(`Invalid JSON in ${file.name}: ${err.message}`);
      }
    };
    reader.readAsText(file);
  }

  function handleSubmit(event) {
    event.preventDefault();
    setParseError("");
    try {
      const parsed = JSON.parse(rawJson);
      onAnalyze(parsed);
    } catch (err) {
      setParseError(`Invalid JSON: ${err.message}`);
    }
  }

  return (
    <section className="tg-panel">
      <div className="tg-panel-head">
        <span className="tg-panel-title">Incident Input</span>
        <span className="tg-id">POST /analyze</span>
      </div>

      <div className="tg-panel-body">
        <span className="tg-label">Sample Incidents</span>
        <div className="tg-queue">
          {Object.entries(PRESETS).map(([key, item]) => (
            <button
              key={key}
              type="button"
              className={`tg-queue-item ${selectedPreset === key ? "active" : ""}`}
              onClick={() => loadPreset(key)}
            >
              <div className="tg-queue-left">
                <span className="tg-queue-title">{item.label}</span>
                <span className="tg-queue-sub">{item.sub}</span>
              </div>
              <span className="tg-id">{item.id}</span>
            </button>
          ))}
        </div>

        <span className="tg-label">Upload Custom Bundle</span>
        <label
          className={`tg-dropzone ${isDragging ? "dragging" : ""} ${uploadedFileName ? "loaded" : ""}`}
          onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setIsDragging(false);
            loadJsonFile(e.dataTransfer.files?.[0]);
          }}
        >
          <input
            type="file"
            accept=".json,application/json"
            onChange={(e) => {
              loadJsonFile(e.target.files?.[0]);
              e.target.value = "";
            }}
            style={{ display: "none" }}
          />
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
            <polyline points="17 8 12 3 7 8" />
            <line x1="12" y1="3" x2="12" y2="15" />
          </svg>
          <span className="tg-dropzone-text">
            {uploadedFileName ? `Loaded ${uploadedFileName}` : "Drop a .json file or click to browse"}
          </span>
          {uploadedFileName && (
            <button
              type="button"
              className="tg-btn-ghost"
              onClick={(e) => {
                e.preventDefault();
                loadPreset("schema_mismatch");
              }}
            >
              Reset
            </button>
          )}
        </label>

        <form onSubmit={handleSubmit}>
          <div className="tg-editor-head">
            <span className="tg-label" style={{ marginBottom: 0 }}>JSON Payload</span>
            <span style={{ fontSize: 11, color: "var(--text-3)", fontFamily: "var(--mono)" }}>
              {uploadedFileName || "incident.json"}
            </span>
          </div>
          <textarea
            className="tg-editor"
            value={rawJson}
            onChange={(e) => {
              setSelectedPreset("custom");
              setRawJson(e.target.value);
            }}
            spellCheck={false}
            aria-label="Incident JSON payload"
          />

          {parseError && (
            <div className="tg-error" style={{ marginTop: 10, marginBottom: 0 }}>
              <span>{parseError}</span>
            </div>
          )}

          <button type="submit" className="tg-btn-primary" disabled={loading}>
            {loading ? (
              <>
                <span className="tg-spinner" />
                Running Investigation...
              </>
            ) : (
              "Run Analysis"
            )}
          </button>
        </form>
      </div>
    </section>
  );
}
