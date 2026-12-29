# TraceGate — Incident Analysis Report

## 1. Incident Summary

- **Incident ID:** DEMO-001
- **Title:** Daily customer analytics pipeline failed
- **Incident detected:** True
- **Severity:** high
- **Failure class:** schema_or_data_contract_failure
- **Affected component:** build_customer_summary

## 2. Root Cause Analysis

**Diagnosis:** evidence_supported

**RCA engine:** llm_with_deterministic_check

**Observed symptom:** SQL execution failed during transformation build_customer_summary because column customer_id was not found (E001, E002).

**Likely root cause:** The source schema was updated to rename column customer_id to client_id (E003, E004), while the SQL transformation still referenced the removed customer_id column (E001).

**Confidence score:** 0.85

## 3. Causal Chain

1. Source schema was updated, renaming column customer_id to client_id (E003, E004).
2. Transformation build_customer_summary executed a query referencing the old column customer_id (E001, E002, E005).
3. SQL execution failed because column customer_id was not found, causing the pipeline transformation to fail (E001, E002).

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

## 8. Validation

- **Status:** passed
- **Evidence items checked:** 6
- **Validation issues:** []

## 9. Proposed Remediation (Not Applied)

- **Status:** proposed_not_applied (Applied: False)
- **Fix type:** code_change
- **Title:** Align downstream transformation with updated source schema
- **Target repository:** customer-analytics-pipeline
- **Target file/config:** build_customer_summary
- **Impacted components:** build_customer_summary
- **Proposed change:** Update references in 'build_customer_summary' from removed column(s) ['customer_id'] to current schema column(s) ['client_id'] (proposed only — not applied).
- **Risks:**
- Downstream tables or BI dashboards may experience temporary column-name drift if contracts are not versioned.
- Backfilling historical partitions may be required if partial rows were dropped.
- **Validation plan:**
- Run schema-contract and SQL dry-run tests in staging against the latest source schema.
- Verify row counts and non-null key checks on the affected target table.
- **Rollback considerations:** Revert the transformation commit or re-enable the previous schema view alias if downstream consumers break.

## 10. Human Approval

**Approval required:** Yes

**Status:** Pending human review.

This report contains analysis only.
No production data, infrastructure, permissions or pipelines
have been modified.
Human approval is required before any proposed action.
