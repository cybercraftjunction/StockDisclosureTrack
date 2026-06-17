# Historical Coverage and Continuous Sync Audit Plan

## Objective
Ensure the Congressional Exposure Inference Engine achieves:
1. Complete historical disclosure coverage
2. Automatic ongoing disclosure ingestion
3. Accurate position recalculation
4. Monitoring and gap detection
5. Full rebuild capability

---

## Part 1 — Historical Coverage Audit

### Current State
| Source | Status | Available | Stored | Coverage % |
|--------|--------|-----------|--------|------------|
| CapitolTrades API | Active (default) | TBD | TBD | TBD |
| House Stock Watcher | Defunct (403) | 0 | 0 | N/A |
| Senate Stock Watcher | Defunct (403) | 0 | 0 | N/A |
| SEC EDGAR | Limited (2 insiders) | TBD | TBD | TBD |
| House Disclosure | Active (PDF scraper) | TBD | TBD | TBD |

### Plan
1. Create `scripts/coverage_audit.py` to:
   - Query each source API for available disclosures
   - Compare with stored records in database
   - Calculate coverage % per source
   - Identify missing date ranges
   - Generate coverage report

2. Output: `coverage_report.json` with per-source metrics

---

## Part 2 — Sync Pipeline Audit

### Current State
- **Trigger mechanisms**: Manual only (CLI, API endpoint)
- **Scheduling**: None (one-time at Docker startup)
- **Error handling**: Partial-failure isolation missing in "all" mode
- **Retry logic**: CapitolTrades only (tenacity, 3 attempts)

### Critical Gaps
1. No automatic ongoing sync
2. No partial-failure isolation in multi-source orchestration
3. No idempotency guard for concurrent syncs
4. No sync history/audit table

### Plan
1. Create `sync_runs` table for audit trail
2. Add try/except isolation around each source
3. Create `scripts/sync_audit.py` to validate pipeline
4. Document retry behavior per source

---

## Part 3 — Position Accuracy Audit

### Current State
- Position inference is **disclosure-based only** ✓
- 5-component confidence scoring (v1.0) ✓
- Full recalculation strategy ✓
- Evidence records link to source disclosures ✓

### Verified
- No manual position updates (test: `test_no_seed_data_positions`)
- Recalculation after BUY, SELL, EXCHANGE disclosures
- Algorithm version stored on every position

### Plan
1. Create `scripts/position_accuracy_audit.py` to:
   - Verify all positions derive from disclosures → evidence → inference
   - Check for manual updates
   - Validate recalculation behavior per disclosure type
2. Run existing test suite

---

## Part 4 — Monitoring Audit

### Current State
- **Basic**: Health check (DB connectivity), structured logging
- **Missing**: Error tracking, metrics, alerting, freshness checks

### Monitoring Gaps
- No sync failure alerts
- No data staleness detection
- No source outage monitoring
- No coverage degradation alerts
- No recalculation failure tracking

### Plan
1. Create `scripts/monitoring_audit.py` to document gaps
2. Propose monitoring architecture
3. Add data freshness check endpoint

---

## Part 5 — Rebuild Capability

### Current State
- Full rebuild workflow **EXISTS** ✓
- `scripts/rebuild_positions.py` ✓
- `scripts/rebuild_analytics_metrics.py` ✓
- API endpoint `POST /{slug}/positions/rebuild` ✓

### Verified
- Disclosures → Evidence → Inferred Positions → Analytics chain functional
- Can be triggered at any time

### Plan
1. Verify rebuild scripts work correctly
2. Document rebuild workflow
3. Test full rebuild from clean state

---

## Deliverables

| Deliverable | Script | Output |
|-------------|--------|--------|
| Historical Coverage Report | `coverage_audit.py` | Per-source coverage metrics |
| Missing Disclosure Report | `coverage_audit.py` | Identified gaps |
| Sync Architecture Review | `sync_audit.py` | Pipeline analysis |
| Position Accuracy Review | `position_accuracy_audit.py` | Inference validation |
| Monitoring Recommendations | `monitoring_audit.py` | Gap remediation plan |
| Rebuild Capability Assessment | Manual verification | Workflow confirmation |
| Final Coverage Score | Computed from Part 1 | Overall rating |
| Final Readiness Verdict | Computed from all parts | Go/no-go recommendation |

---

## Files to Create

| File | Purpose |
|------|---------|
| `backend/scripts/coverage_audit.py` | Historical coverage analysis |
| `backend/scripts/sync_audit.py` | Sync pipeline validation |
| `backend/scripts/position_accuracy_audit.py` | Position inference verification |
| `backend/scripts/monitoring_audit.py` | Monitoring gap documentation |
| `backend/scripts/run_full_audit.py` | Orchestrate all audits |
| `AUDIT_REPORT.md` | Final audit report with all deliverables |

---

## Execution Order

1. **Phase 1**: Database queries for coverage metrics (Part 1)
2. **Phase 2**: Sync pipeline code analysis (Part 2)
3. **Phase 3**: Position inference validation (Part 3)
4. **Phase 4**: Monitoring gap analysis (Part 4)
5. **Phase 5**: Rebuild capability verification (Part 5)
6. **Phase 6**: Generate final report with all deliverables

---

## Questions for User

1. Should I create audit scripts that can be re-run periodically?
2. Do you want the audit report in markdown or JSON format?
3. Should I focus on creating working scripts or just documentation?
