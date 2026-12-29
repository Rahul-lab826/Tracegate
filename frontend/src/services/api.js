const API_BASE = "/api";

export async function checkHealth() {
  const response = await fetch(`${API_BASE}/`);
  if (!response.ok) {
    throw new Error(`Health check failed (${response.status})`);
  }
  return response.json();
}

export async function analyzeIncident(payload) {
  const response = await fetch(`${API_BASE}/analyze`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const err = await response.json();
      if (err?.detail) {
        detail = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
      }
    } catch {
      // Ignore JSON parse errors on error responses
    }
    throw new Error(detail);
  }

  return response.json();
}

export async function submitHumanDecision(incidentId, decision, comment = "", reviewer = "oncall_engineer") {
  const response = await fetch(`${API_BASE}/incidents/${encodeURIComponent(incidentId)}/decision`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ decision, comment, reviewer })
  });

  if (!response.ok) {
    let detail = `Decision request failed (${response.status})`;
    try {
      const err = await response.json();
      if (err?.detail) {
        detail = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
      }
    } catch {
      // Ignore JSON parse errors
    }
    throw new Error(detail);
  }

  return response.json();
}
