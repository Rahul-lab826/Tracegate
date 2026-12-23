# NEXUS AI — Incident Analysis Report

## 1. Incident Summary

- **Incident ID:** DEMO-001
- **Title:** Daily customer analytics pipeline failed
- **Incident detected:** True
- **Severity:** high
- **Failure class:** schema_or_data_contract_failure
- **Affected component:** build_customer_summary

## 2. Root Cause Analysis

**Diagnosis:** evidence_supported_schema_failure

**RCA engine:** deterministic_fallback

**Fallback reason:** {'error_type': 'TooManyRequestsResponseError', 'error_category': 'provider_rate_limit', 'message': 'The LLM provider rate limit was exceeded.'}

**Observed symptom:** 2026-12-21 09:14:58 ERROR SQL execution failed: column customer_id not found

**Likely root cause:** The available evidence indicates that a schema change removed or renamed a column still referenced by the failing transformation.

**Confidence score:** 0.85

## 3. Causal Chain

1. The schema comparison confirms that a column was removed.
2. A failure log references the removed column.
3. The affected transformation failed.

## 4. Supporting Evidence

- **E001 | logs**: 2026-12-21 09:14:58 ERROR SQL execution failed: column customer_id not found
- **E002 | logs**: 2026-12-21 09:14:58 FAILED transformation build_customer_summary
- **E003 | schema_comparison**: {'schema_changed': True, 'removed_columns': ['customer_id'], 'added_columns': ['client_id'], 'unchanged_columns': ['created_at', 'email', 'name'], 'summary': {'removed_count': 1, 'added_count': 1, 'unchanged_count': 3}}
- **E004 | recent_changes**: Source schema updated: customer_id renamed to client_id
- **E005 | metadata**: component: build_customer_summary
- **E006 | metadata**: pipeline: daily_customer_analytics

## 5. Evidence Correlations

- **Type:** corroborates
  - **Relationship:** Removed schema column 'customer_id' is referenced in a failure log and confirmed by schema comparison.
  - **Evidence references:** E001, E003
- **Type:** corroborates
  - **Relationship:** Removed schema column 'customer_id' appears in failure logs and reported recent changes.
  - **Evidence references:** E001, E004

## 6. Hypothesis Analysis

### H001
- **Explanation:** Removed schema column 'customer_id' is referenced in a failure log and confirmed by schema comparison.
- **Status:** supported
- **Supporting evidence:** E001, E003
- **Contradicting evidence:** None
- **Missing information:** Additional execution or source-code evidence is needed to establish the causal relationship.
- **Verification note:** Independent evidence sources contain shared technical terms. This supports the reported relationship but does not establish causation.

### H002
- **Explanation:** Removed schema column 'customer_id' appears in failure logs and reported recent changes.
- **Status:** supported
- **Supporting evidence:** E001, E004
- **Contradicting evidence:** None
- **Missing information:** Additional execution or source-code evidence is needed to establish the causal relationship.
- **Verification note:** Independent evidence sources contain shared technical terms. This supports the reported relationship but does not establish causation.

## 7. Missing Evidence

- Dependency information was not supplied.
- No incident metrics were supplied.
- Transformation SQL or source code to verify the outdated reference
- Pipeline execution history to confirm the failure sequence

## 8. Validation

- **Status:** passed
- **Evidence items checked:** 6
- **Validation issues:** []

## 9. Human Approval

**Approval required:** Yes

**Status:** Pending human review.

This report contains analysis only.
No production data, infrastructure, permissions or pipelines
have been modified.
Human approval is required before any proposed action.
