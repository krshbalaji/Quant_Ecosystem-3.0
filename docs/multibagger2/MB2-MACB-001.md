# MB2-MACB-001 — MultiBagger 2.0 Master Architecture & Existing Engine Consolidation Blueprint

**Document ID:** MB2-MACB-001  
**Version:** 1.0  
**Status:** Foundation blueprint — architecture baseline for review and staged implementation  
**Date:** 2026-12-09  
**Repository:** `krshbalaji/Quant_Ecosystem-3.0`  
**Target product:** MultiBagger Engine 2.0 (MB2)  
**Related engine:** GOW (developed independently and in parallel)

---

## 1. Executive intent

MultiBagger 2.0 is the QE3 opportunity-discovery and long-horizon business-research engine. Its primary job is to discover, investigate, rank and continuously monitor companies with the potential for exceptional, sustainable growth.

MB2 is not intended to become another market-timing engine, a renamed collection of existing screeners, or a broker-execution system. It must consolidate the useful capabilities of the existing MultiBagger engines, add structural-growth and catalyst intelligence, and produce explainable, evidence-backed opportunity records.

**Core separation of responsibilities:**

- **MB2 discovers and understands the business opportunity.**
- **GOW independently evaluates market conditions, timing, liquidity, volatility and actionability.**
- Each engine remains independently operable. An unavailable GOW service must not prevent MB2 research, and an unavailable MB2 service must not disable GOW.

The engines exchange versioned intelligence through an explicit contract rather than sharing internal implementation state.

## 2. Product objectives

1. Preserve valuable existing NSE universe, financial/fundamental, momentum, DMA and alerting capabilities where source inspection confirms they are useful.
2. Consolidate overlapping screeners and ranking logic instead of creating parallel copies.
3. Maintain two independent discovery paths:
   - **Conventional discovery:** financial quality, fundamentals, growth, valuation, momentum and technical context.
   - **Structural discovery:** industry change, bottlenecks, capacity constraints, value-chain shifts, technology adoption and company positioning.
4. Integrate SSIE as an internal specialist capability for structural events and catalysts.
5. Perform evidence-backed company research, forward-earnings analysis, valuation and thesis monitoring.
6. Maintain provenance, freshness, confidence, uncertainty, invalidation conditions and historical outcomes.
7. Publish versioned candidate intelligence for GOW to evaluate independently.
8. Validate research quality and outcomes without allowing synthetic or unverified performance data to masquerade as real evidence.

## 3. Non-goals and boundaries

MB2 is not responsible for:

- Broker connectivity, order placement, execution routing or LIVE-mode activation.
- Replacing GOW's market-timing and opportunity-actionability responsibilities.
- Treating a technical breakout or a high screener score as proof of a multibagger thesis.
- Treating news volume, correlated sources or repeated copies of one claim as independent evidence.
- Promoting candidates solely because a synthetic backtest, heuristic score or unverified model output is attractive.
- Creating a new standalone engine for every specialist function.

The initial build is local-first. No recurring cloud expenditure is to be introduced as a prerequisite. Any future infrastructure proposal must be separately justified and comply with the QE3 expenditure guardrail: recurring infrastructure should be funded from realized net profits, not trading capital or borrowed funds.

## 4. Architecture principles

### 4.1 Independent discovery paths

Conventional and structural discovery must retain separate scores, evidence and rankings. A combined view may be produced later, but must not erase the original path-specific assessment.

### 4.2 Evidence before conviction

Every material claim must retain its source, publication/effective date, retrieval timestamp, entity mapping, evidence type and confidence. Conflicting evidence must be represented, not silently discarded.

### 4.3 Explainable decisions

A candidate's ranking must be decomposable into understandable factors. The engine must show why a company qualified, which evidence supports the thesis, what could invalidate it and what information is missing.

### 4.4 Separation of discovery, research and actionability

Discovery generates candidates; research tests the business thesis; valuation assesses expectations and price; thesis monitoring tracks whether the facts continue to support the case. GOW independently assesses market actionability.

### 4.5 No duplicate authorities

One canonical owner must exist for each responsibility: company identity, evidence records, thesis state, ranking outputs, SSIE catalyst records and MB2-to-GOW publication. Existing implementations must be mapped before any replacement is built.

### 4.6 Graceful degradation

Optional feeds and specialist modules may be unavailable. The engine must disclose degraded coverage and must not convert missing data into positive evidence or false certainty.

## 5. Target logical architecture

```text
                    MULTIBAGGER ENGINE 2.0
                              |
             +----------------+----------------+
             |                                 |
     Conventional Discovery           Structural Discovery
             |                                 |
     Financial / Fundamental       Industry / Bottleneck / Value-chain
     Growth / Quality / Momentum   Technology / Capacity / Policy shifts
             |                                 |
             +----------------+----------------+
                              |
                    Candidate Identity Layer
                              |
                 SSIE — Internal Specialist
             Events / M&A / Demergers / Management /
                Turnarounds / Corporate Catalysts
                              |
                  Evidence & Research Layer
                              |
          CHANGE -> BOTTLENECK -> CUO -> COMPANY
             -> FORWARD EARNINGS -> VALUATION
                    -> THESIS MONITORING
                              |
                 Independent Ranking Views
                              |
                 Validation & Governance
                              |
                Versioned Opportunity Records
                              |
                    MB2 ↔ GOW Adapter
                              |
               GOW market assessment/actionability

       Shared QE3 services: canonical data contracts,
       research memory, provenance, risk governance,
       telemetry and audit history.
```

This is a logical target, not a claim that all components already exist or are wired in the current repository.

## 6. Capability specifications

### 6.1 Existing engine consolidation

Before implementation, inventory all existing MultiBagger versions, scripts, datasets, services, schedulers, alert routes and tests.

Classify each item as:

- **Retain:** useful, sufficiently correct and compatible with the target contracts.
- **Merge:** overlapping capabilities with one canonical replacement.
- **Repair:** valuable logic with correctness, reliability or data-quality defects.
- **Retire:** redundant, obsolete or unsupported logic, after dependency checks.
- **Research:** unclear ownership or insufficient evidence; defer a decision.

Do not delete or rewrite a module merely because a newer design is proposed. Record its consumers, inputs, outputs, side effects, persistence and tests first.

**Known starting context (to be re-verified against the selected checkout):** earlier project work described an NSE universe of roughly 500 stocks, conventional momentum/DMA screening, fundamental data sourced through Screener.in, a V1 CSV-based foundation and a V2 yfinance screening prototype. These are inventory leads, not proof of current production readiness or complete source coverage.

### 6.2 Conventional discovery

Evaluate companies using distinct, auditable dimensions:

- Financial strength and balance-sheet resilience.
- Revenue, operating profit, cash-flow and earnings growth.
- Return ratios, capital efficiency and reinvestment runway.
- Debt, dilution, working-capital and governance risks.
- Valuation relative to growth, quality, peers and scenario assumptions.
- Momentum and technical context as discovery/monitoring signals, not substitutes for business research.

Financial metrics must retain reporting period, currency, units, consolidation basis, source and freshness. Missing or stale values must be marked explicitly.

### 6.3 Structural discovery

Identify changes that can create durable pools of economic value. Research areas may include:

- Supply-chain bottlenecks and constrained inputs.
- Capacity shortages, capex cycles and new capacity commissioning.
- Import substitution, localization and export opportunity.
- Technology adoption and productivity transitions.
- Infrastructure, energy transition and industrial automation.
- Regulatory or policy changes and their transmission to company economics.
- Value-chain shifts, customer concentration and bargaining power.

Each structural thesis must connect the macro/industry change to a specific bottleneck, the economic beneficiary, the company's ability to capture value, the expected financial transmission and the evidence that would disprove the thesis.

### 6.4 SSIE — internal specialist

SSIE is a specialist capability within MB2, not a separate top-level engine. Its responsibilities include discovery, research, classification, ranking and monitoring of:

- Acquisitions, divestments and mergers.
- Demergers, spin-offs and restructuring.
- Management, promoter and board changes.
- Turnarounds, strategic pivots and capital-allocation changes.
- Material corporate actions and identifiable catalysts.

SSIE outputs must include event status, announcement/effective dates, source evidence, affected entities, expected transmission to fundamentals, uncertainty and invalidation conditions. Rumours must never be presented as confirmed events.

### 6.5 Research and valuation chain

Use the agreed chain:

`CHANGE → BOTTLENECK → CUO → COMPANY → FORWARD EARNINGS → VALUATION → THESIS MONITORING`

The expansion or formal definition of **CUO** is intentionally not invented in this blueprint; retain the project's established meaning when the canonical definition is confirmed.

Research must distinguish:
- Reported facts.
- Management guidance.
- Analyst estimates.
- Engine-generated estimates.
- Scenario assumptions.
- Unverified hypotheses.

Forward earnings should use explicit assumptions and scenarios rather than a single opaque extrapolation. Valuation should show the method, key inputs, sensitivity and implied expectations. A high-quality company can still be an unattractive investment at an excessive price.

### 6.6 Thesis monitoring

Every active thesis should track:

- Thesis statement and expected value-creation mechanism.
- Supporting and contradicting evidence.
- Key operating and financial milestones.
- Expected time horizon.
- Valuation range and assumption changes.
- Catalysts and expected timing windows, where evidenced.
- Risks, red flags and explicit invalidation conditions.
- Last reviewed timestamp and next review trigger.
- Status transitions with reason and evidence.

Suggested lifecycle: `DISCOVERED → SCREENED → RESEARCH_PENDING → RESEARCHED → WATCHLIST → ACTIVE_THESIS → INVALIDATED / REALIZED / ARCHIVED`. Lifecycle transitions must be auditable; a ranking change alone must not silently rewrite thesis history.

## 7. Ranking framework

Keep three distinct outputs:

1. **Conventional score/rank** — quality, growth, financial strength, valuation and momentum dimensions.
2. **Structural score/rank** — change significance, bottleneck severity, company capture potential, evidence strength, duration and financial transmission.
3. **Research conviction** — completeness and reliability of the underlying company thesis, including counter-evidence and valuation risk.

A combined shortlist may be provided with transparent weighting, but must display component scores and missing-data penalties. Do not double-count correlated factors or multiple reports repeating the same originating source.

No final numerical weights are ratified by this document. Weight calibration requires historical coverage, documented rationale, sensitivity analysis and independent validation. Do not tune weights to make known winners appear successful.

## 8. Canonical opportunity record and MB2–GOW contract

The adapter must publish a versioned, self-describing record. Minimum proposed fields:

| Field | Meaning |
|---|---|
| `schema_version` | Contract version |
| `opportunity_id` | Stable MB2 opportunity identifier |
| `company_id` | Canonical issuer/entity identifier |
| `symbol`, `exchange`, `asset_type` | Instrument mapping |
| `discovery_paths` | Conventional, structural or both |
| `thesis_summary` | Concise business thesis |
| `evidence_refs` | Source/evidence identifiers and provenance |
| `conventional_rank`, `structural_rank` | Separate path outputs |
| `research_conviction` | Research-quality assessment, not trade probability |
| `valuation_context` | Method, range, assumptions and timestamp |
| `catalysts` | Confirmed/potential events with status |
| `horizon` | Expected thesis horizon |
| `risks`, `invalidation_conditions` | Thesis failure conditions |
| `data_as_of`, `created_at`, `updated_at` | Temporal provenance |
| `engine_version`, `model_version` | Reproducibility |
| `lifecycle_status` | Current thesis lifecycle |
| `change_reason` | Why the record changed |

GOW may return a separate assessment containing its own timestamp, market regime, liquidity/volatility context, timing state, instrument-level observations, execution constraints and outcome feedback. GOW must not overwrite MB2's underlying business thesis or research evidence.

The adapter must support idempotency, schema compatibility checks, retries, stale-record handling and explicit rejection reasons. No shared mutable in-process objects across engine boundaries.

## 9. Research memory, provenance and audit

Research memory should preserve durable, queryable records of:

- Source documents and source metadata.
- Extracted claims and claim-to-source links.
- Company and industry research snapshots.
- Thesis versions and status transitions.
- Ranking snapshots and score explanations.
- Catalyst/event histories.
- Model, prompt, configuration and engine versions.
- GOW publication/acknowledgement and feedback records.
- Outcomes and post-mortem findings.

A memory write must have an observable success/failure result. Failed persistence must not be counted as successful promotion, publication or completion. Research records should be append/version oriented; corrections should preserve the previous value and reason.

## 10. Data quality and source governance

For each data provider/source, document coverage, licensing/usage constraints, update cadence, historical depth, failure behaviour and entity mapping.

Validation requirements include:

- Correct issuer, instrument and corporate-action mapping.
- Period, currency, scale and consolidated/standalone consistency.
- Duplicate and conflicting record detection.
- Publication date versus effective date.
- Staleness and missingness indicators.
- Restatement handling.
- Source reliability and independence.
- Explicit separation of fact, estimate and inference.

A provider outage or missing observation must produce an unavailable/degraded state, not a fabricated value or silent zero.

## 11. Independent validation and promotion governance

A candidate must not be promoted to a stronger research lifecycle state merely because a single score exceeds a threshold.

Validation should include:

- Source and claim verification.
- Independent review of the business thesis and counter-thesis.
- Financial statement consistency and data-quality checks.
- Valuation sensitivity and downside scenarios.
- Survivorship and look-ahead bias controls in historical studies.
- Separation of real observations from synthetic or heuristic test data.
- Sample-size and evidence sufficiency requirements.
- Reproducible scoring and versioned configuration.
- Monitoring of false positives, missed opportunities, thesis decay and outcome attribution.

Backtests are supporting evidence only. Synthetic price series, heuristic metrics or unverified simulated trades must be labelled and excluded from claims about realized performance. Research promotion and trading authorization are separate decisions.

## 12. Delivery roadmap

| Stage | Scope | Exit evidence |
|---|---|---|
| 0 — Inventory | Inspect existing engines, datasets, interfaces, dependencies and tests | Evidence-backed retain/merge/repair/retire map |
| 1 — Architecture | Confirm module boundaries, ownership, schemas and interfaces | Approved architecture and contract specification |
| 2 — Consolidation | Preserve and unify validated conventional discovery capabilities | Regression evidence and duplicate-logic disposition |
| 3 — Structural intelligence | Implement structural discovery and internal SSIE workflow | Traceable structural thesis records |
| 4 — Research & valuation | Evidence, forward earnings, valuation and counter-thesis | Reproducible company research dossier |
| 5 — Thesis & ranking | Separate rankings, lifecycle and monitoring | Explainable versioned ranking/thesis history |
| 6 — Validation | Independent data, methodology and outcome validation | Documented validation report and acceptance results |
| 7 — GOW exchange | Implement versioned adapter and shadow exchange | Contract tests, replay, idempotency and failure tests |

GOW continues independently in parallel. MB2 must not delay GOW's current work. Integration begins only when both engines expose validated contracts; begin with shadow/read-only exchange before any operational reliance.

## 13. Acceptance criteria

MB2 is not considered complete merely because the application starts or a screener returns symbols.

Minimum acceptance evidence:

1. Existing-engine inventory is complete for the selected checkout and all important dependencies are mapped.
2. Duplicate modules and ranking authorities have explicit dispositions.
3. Both discovery paths operate independently and produce separate explainable outputs.
4. Each candidate links to provenance-backed evidence and displays missing/stale data.
5. SSIE event records distinguish confirmed events, potential catalysts and rumours.
6. Company research includes counter-evidence, forward assumptions, valuation sensitivity and invalidation conditions.
7. Thesis lifecycle changes are versioned and auditable.
8. Ranking is reproducible from recorded data and configuration versions.
9. Synthetic and heuristic evidence is clearly segregated from real evidence.
10. Persistence failures cannot be reported as successful research promotion.
11. MB2 works when GOW is unavailable; GOW works when MB2 is unavailable.
12. GOW exchange passes schema, replay, idempotency, stale-data and failure-mode tests.
13. No broker order or LIVE execution capability is introduced by MB2.
14. Documentation, test evidence, known limitations and rollback/recovery procedures are complete.

## 14. Initial consolidation register

This is a work register, not a claim that every item has been fully inspected in the current checkout.

| Area | Starting knowledge | Required action |
|---|---|---|
| NSE universe | Prior project context described an approximately 500-stock universe | Verify source, membership, exchange mapping and refresh process |
| Conventional screener | Momentum and DMA screening previously described | Inventory modules, scoring and alert consumers |
| Fundamentals | Screener.in integration previously described | Verify fields, periods, provenance, refresh and failure behaviour |
| V1 foundation | CSV-based foundation previously described | Inspect schemas, completeness, duplicates and lineage |
| V2 prototype | yfinance-based screening prototype previously described | Inspect source and separate prototype logic from production logic |
| SSIE | Agreed as an internal MB2 specialist | Locate existing implementation/specification and map overlaps |
| Research memory | QE3 shared research-memory work has had integration/persistence gaps in prior audits | Verify current interfaces and durable-write semantics before reuse |
| ResearchGrid/backtesting | Prior audits identified synthetic-data and metric/promotion risks | Keep in allied validation backlog; fix only where MB2 validation depends on it |
| GOW adapter | GOW work is proceeding independently | Agree contract and integration gate with GOW owner |

## 15. Work sequencing and operating controls

- Start with read-only inventory and source mapping.
- Do not create replacement modules until existing implementations and consumers are understood.
- Do not remove or rename existing files as part of the foundation phase.
- Keep changes narrow, reviewable and reversible.
- Preserve untracked files and unrelated work.
- Do not switch, reset, clean, rebase or merge working branches without explicit authorization.
- Do not connect to a live broker, place orders or enable LIVE execution.
- Do not introduce recurring cloud services or paid data subscriptions without a separate approval and funding review.
- Record assumptions, unresolved questions and evidence gaps in the architecture decision log.

## 16. Immediate next actions

1. Confirm the active local checkout, branch and repository status without modifying anything.
2. Inventory all MultiBagger versions and relevant modules in the selected repository and any identified companion archives.
3. Trace each module's callers, data sources, outputs, persistence and tests.
4. Produce the detailed consolidation matrix with file paths and evidence.
5. Confirm SSIE's current source/specification and the canonical meaning of CUO.
6. Draft the detailed module architecture and canonical schemas from the actual inventory.
7. Review the MB2–GOW contract with the independently evolving GOW design.
8. Only then begin implementation in small, isolated, testable increments.

---

## Decision record

| ID | Decision / position | Status |
|---|---|---|
| D-001 | MB2 is the opportunity-discovery and business-research engine; GOW independently assesses market actionability | Agreed direction |
| D-002 | Conventional and structural discovery remain separate paths and rankings | Proposed architecture baseline |
| D-003 | SSIE is internal to MB2, not a separate top-level engine | Agreed direction |
| D-004 | Use the CHANGE → BOTTLENECK → CUO → COMPANY → FORWARD EARNINGS → VALUATION → THESIS MONITORING chain | Agreed direction |
| D-005 | GOW and MB2 exchange versioned intelligence and remain independently operable | Proposed contract principle |
| D-006 | Local-first initial development; no broker execution or LIVE trading through MB2 | Guardrail |
| D-007 | Complete source inventory and consolidation mapping before implementation | Required next gate |
| D-008 | Numerical ranking weights, final schemas and CUO expansion require source-backed confirmation | Open |

**Document control:** This blueprint establishes the MB2 foundation scope. Changes to engine boundaries, responsibilities, ranking authority, GOW integration or LIVE/execution boundaries require an explicit decision-log update.
