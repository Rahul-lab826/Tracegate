import { useState } from "react";

const PRESETS = {
  schema_mismatch: {
    label: "Schema Mismatch",
    subtitle: "DEMO-001 · Renamed column breaks SQL transform",
    symbol: "⇄",
    tone: "blue",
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
    label: "Pipeline Failure",
    subtitle: "TEST-002 · Insufficient evidence / honest uncertainty",
    symbol: "⚠",
    tone: "amber",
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
    label: "API Rate Limit",
    subtitle: "TEST-003 · Corroborated HTTP 429 dependency failure",
    symbol: "⚡",
    tone: "violet",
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

  function handleFileUpload(event) {
    loadJsonFile(event.target.files?.[0]);
    event.target.value = "";
  }

  function handleDrop(event) {
    event.preventDefault();
    setIsDragging(false);
    loadJsonFile(event.dataTransfer.files?.[0]);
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
    <section className="panel">
      <div className="panel-header">
        <div>
          <div className="panel-overline">INCIDENT BUNDLE</div>
          <h3>Submit incident</h3>
          <p>Select a scenario preset, upload a JSON file, or edit directly.</p>
        </div>
        <span className="step-number">01</span>
      </div>

      <div className="preset-label">SCENARIO PRESETS</div>
      <div className="preset-grid">
        {Object.entries(PRESETS).map(([key, item]) => (
          <button
            key={key}
            type="button"
            className={`preset-card ${selectedPreset === key ? "selected" : ""}`}
            onClick={() => loadPreset(key)}
          >
            <span className={`preset-symbol ${item.tone}`}>{item.symbol}</span>
            <span className="preset-info">
              <strong>{item.label}</strong>
              <small>{item.subtitle}</small>
            </span>
            <span className="preset-arrow">→</span>
          </button>
        ))}
      </div>

      <div className="preset-label">CUSTOM INCIDENT FILE</div>
      <label
        className={`file-dropzone ${isDragging ? "dragging" : ""} ${uploadedFileName ? "loaded" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
      >
        <input
          type="file"
          accept=".json,application/json"
          onChange={handleFileUpload}
          style={{ display: "none" }}
        />
        <span className="dropzone-icon">⇪</span>
        <div className="dropzone-text">
          <strong>
            {uploadedFileName
              ? `Loaded: ${uploadedFileName}`
              : "Drop a custom .json incident bundle here, or click to browse"}
          </strong>
          <small>
            {uploadedFileName
              ? "Ready to run analysis — or drop another file to replace"
              : "Test the agent with any evaluation or custom incident JSON"}
          </small>
        </div>
        {uploadedFileName && (
          <button
            type="button"
            className="dropzone-clear"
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
        <div className="editor-heading">
          <div>
            <span className="editor-label">PAYLOAD EDITOR</span>
            <span className="editor-hint">JSON incident bundle</span>
          </div>
          <span className="editor-language">
            {uploadedFileName ? uploadedFileName : "JSON"}
          </span>
        </div>

        <textarea
          className="json-input"
          value={rawJson}
          onChange={(e) => {
            setSelectedPreset("custom");
            setRawJson(e.target.value);
          }}
          spellCheck={false}
          aria-label="Incident JSON payload"
        />

        <div className="input-footer">
          <span>Read-only inspection · No mutations</span>
          <span>POST /api/analyze</span>
        </div>

        {parseError && (
          <div className="error-banner" style={{ marginBottom: 14 }}>
            <strong>Validation error</strong>
            <span>{parseError}</span>
          </div>
        )}

        <button type="submit" className="primary analyze-button" disabled={loading}>
          {loading ? (
            <>
              <span className="spinner" />
              <span>Analyzing Incident...</span>
            </>
          ) : (
            <>
              <span>Run Read-Only Analysis</span>
              <span>→</span>
            </>
          )}
        </button>
      </form>
    </section>
  );
}
