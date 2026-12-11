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


---

## Revision 1.1 — Phase 0 Recovery, Inventory & Consolidation Assessment

**Revision date:** 2026-12-09  
**Phase 0 status:** Supplied V1/V2 inventory recorded; original V1 scoring-source recovery unresolved; consolidation decisions proposed. Phase 1 is not authorized by this revision.  
**Evidence basis:** Exact V1/V2 file names and sizes below come from the recovered-directory listing in the referenced Multibagger Architecture Blueprint conversation. QE3 findings summarize the source review recorded there. The QE3 paths cited in that review are absent from the current `docs/mb2-master-architecture` branch tree, so those findings are recorded as prior-review evidence and must be revalidated against the intended QE3 checkout before reuse.

### 1. Phase 0 inventory

#### V1 — `multibagger_engine`

The recovered V1 directory contains nine CSV files and no Python source files.

| Exact relative path | Bytes | Phase 0 disposition |
|---|---:|---|
| `multibagger_engine\data_files\history.csv` | 7,568 | Retain unchanged as historical signal records; inspect schema, dates and provenance before analysis. |
| `multibagger_engine\data_files\input_stocks.csv` | 505 | Research only; source and reporting periods are not established. |
| `multibagger_engine\data_files\input_stocks1.csv` | 102 | Retain separately as historical US input data; do not combine with NSE inputs without confirming meaning and mapping. |
| `multibagger_engine\data_files\nse_results.csv` | 514 | Retain for research; signal-generation and ranking logic are unavailable and must be reconstructed only from verified evidence. |
| `multibagger_engine\data_files\nse_universe.csv` | 4,502 | Retain as a historical NSE universe reference, reported in the prior review as approximately 500 stocks; verify membership date and exchange identifiers. |
| `multibagger_engine\data_files\output_results.csv` | 2 | Retire from active use because the recovered file has no usable result records; preserve the file unchanged in the archive. |
| `multibagger_engine\data_files\pnl.csv` | 198 | Retain as historical data; validate its calculation, period, currency and relationship to trades before using it. |
| `multibagger_engine\data_files\portfolio.csv` | 211 | Retain separately as a historical US portfolio record; validate dates, symbols and provenance. |
| `multibagger_engine\data_files\screening_summary.csv` | 129 | Research and reconcile against the underlying inputs and result files; preserve any inconsistencies for investigation. |

#### V2 — `multibagger_engine_v2`

The recovered V2 directory contains five files. Only two are Python implementation files.

| Exact relative path | Bytes | Phase 0 disposition |
|---|---:|---|
| `multibagger_engine_v2\.gitignore` | 171 | Reference only; merge individual required ignore patterns only after review. |
| `multibagger_engine_v2\data\__init__.py` | 0 | No implementation value in the recovered file; retain in the archive and do not treat as engine capability. |
| `multibagger_engine_v2\data\data_loader.py` | 1,322 | Repair/validate candidate; inspect providers, fields, periods, provenance, errors and fallback behavior before any reuse. |
| `multibagger_engine_v2\data\market_data.py` | 2,143 | Repair/validate candidate; inspect source, freshness, units, adjustment handling and failure behavior before any reuse. |
| `multibagger_engine_v2\data\sample_data.csv` | 285 | Research only; provenance is unverified, so exclude from production research, scoring and performance claims until validated. |

### 2. Source-recovery limits

- V1 establishes the existence of historical data assets, including a reported approximately 500-stock NSE universe and screening outputs. The recovered V1 directory contains no Python source for candidate generation, scoring, ranking, thresholds or BUY/ACCUMULATE decisions.
- V1 CSV outputs cannot, by themselves, establish or reproduce the logic that generated them. The available listing does not establish their complete schemas, row coverage, source lineage, reporting periods, or the exact V1 code revision that produced them.
- V2 is a small data-layer prototype, not evidence of a complete discovery engine. The prior review identified hardcoded fundamental placeholders, a limited ten-stock universe and fallback market assumptions. These behaviors require source revalidation before reuse.
- V2’s sample data is unverified. Neither its presence nor its file size establishes accuracy, coverage or fitness for backtesting.
- Therefore, the recovered V1/V2 material does not establish a complete, reproducible fundamental multibagger engine. Do not describe the original scoring system as recovered unless its source, version and reproducible outputs are produced.

### 3. QE3 Multibagger findings and reuse boundary

The referenced source review reported a QE3 Multibagger profile and supporting portfolio/risk machinery, while finding no demonstrated fundamental stock-discovery, growth-screening, business-quality or valuation engine. The reported files were:

- `quant_ecosystem/profiles/multibagger_profile.py`, `quant_ecosystem/profiles/profile_registry.py` and `quant_ecosystem/contracts/profile_types.py`: profile identity, registration and recognized profile type.
- `quant_ecosystem/portfolio/conviction_scaler.py`: profile-specific conviction allocation; the review observed `recommend_action()` returning `BUY_MORE` or `HOLD`, which is portfolio management rather than company discovery.
- `quant_ecosystem/risk/capital_allocator_v2.py`: a reported default 25% Multibagger capital bucket. Treat the percentage as an existing configuration, not a validated recommendation. Audit non-negative weights, total allocation, reserve bounds and finite capital inputs before reuse; the prior review identified these as audit candidates, not confirmed runtime defects.
- `quant_ecosystem/discipline/overtrade_guard.py` and `quant_ecosystem/discipline/revenge_guard.py`: reported controls of two trades per day, a four-loss streak limit and a 180-minute post-loss lock. These are generic discipline mechanisms, not research evidence.
- `quant_ecosystem/decision/arbitration_engine.py` and `quant_ecosystem/tests/test_decision_arbitration.py`: arbitration between strategy signals. The reviewed BTC scalp-versus-Multibagger test used synthetic BTC signals and does not validate fundamental stock screening, revenue/profit growth, ROCE, cash-flow quality, competitive position, forward earnings or valuation.

**Path and evidence qualification:** None of the QE3 paths listed above, including `quant_ecosystem/adapters/signal_normalizer.py` below, were found in the current architecture branch tree at the Phase 0 inspection point. The findings remain useful integration leads from the referenced source review, but source location, commit, callers, tests and current behavior must be confirmed in the intended QE3 checkout before a reuse decision becomes final. They are not evidence that these components exist on this branch.

#### Signal-normalization concern

The referenced review found `"ACCUMULATE": "BUY"` in `quant_ecosystem/adapters/signal_normalizer.py`. It reported that raw payload metadata is retained while canonical `SignalIntent.side` becomes `BUY`. This may erase the distinction between adding to an existing thesis and opening a new position downstream. The behavior and call sites still require verification in the intended checkout.

MB2 records should preserve three distinct concepts:

- `action`: BUY, SELL or HOLD.
- `recommendation`: BUY, ACCUMULATE, WATCH or AVOID.
- `intent`: ENTRY, ADD, EXIT or REDUCE.

If an execution-facing adapter requires a compatibility mapping, retain the original recommendation, intent and provenance in the canonical record and apply the mapping only at that boundary.

### 4. Component-level consolidation decisions

These are Phase 0 dispositions, not implementation authorization. “Retire” means retire from active use after dependency checks; it does not authorize deleting or rewriting archived files.

| Component | Decision | Conditions / evidence boundary |
|---|---|---|
| V1 NSE universe and historical CSVs | **Retain** as read-only historical references | Validate dates, schemas, source, coverage, entity mapping and geography before analytical use. |
| V1 screening outputs and history | **Retain** for research | Recover the generating source or document a separately validated reconstruction; do not infer scoring rules from output rows alone. |
| V1 fundamental scoring and ranking | **Rebuild** from verified inputs if source recovery fails | First search identified archives/repositories and record the recovery result; preserve independent scores and provenance. |
| V1 `output_results.csv` | **Retire** from active pipeline use | The 2-byte recovered file has no usable result records; preserve it unchanged. |
| V2 `data_loader.py` and `market_data.py` | **Repair** and validate as candidates; rebuild only where verified contracts require it | Resolve placeholders, universe limits, fallback assumptions, provider behavior and data-quality handling first. |
| V2 `sample_data.csv` | **Research** only | Require provenance, dates, units and independent validation before any use in analysis or tests. |
| V2 `.gitignore` | **Merge** only reviewed, still-relevant patterns | Do not replace the repository ignore policy wholesale. |
| QE3 profile, registry and profile type | **Retain** as integration references | Reconfirm paths and behavior in the intended checkout; profile identity does not establish discovery capability. |
| QE3 conviction scaler | **Retain** as an integration reference | Validate inputs, outputs and ownership; do not use it as a research score. |
| QE3 capital allocator | **Repair** and validate before selective reuse | Recheck constraints and risk semantics; independently justify any allocation percentage. |
| QE3 overtrade/revenge guards | **Retain** selectively as generic discipline references | Confirm parameters, persistence and callers; they do not replace company-risk research. |
| QE3 arbitration | **Merge** only if it supplies a needed generic decision boundary | Confirm contracts and consumers; do not treat strategy arbitration as fundamental discovery. |
| QE3 signal normalizer | **Repair** to preserve recommendation and intent semantics | Audit downstream use; any compatibility mapping must preserve the original meaning and provenance. |
| Technical screening across V1/QE3 | **Merge** only after caller, overlap and test mapping | Keep technical context separate from business quality and thesis conviction. |
| Market-data acquisition across V2/QE3 | **Merge** behind validated adapters where overlap is confirmed | Establish provider coverage, licensing, freshness, units, corporate-action handling and outage behavior. |
| Forward earnings and valuation | **Rebuild** as MB2 research capabilities | No recovered implementation is established by the current evidence. Use explicit assumptions and sensitivity. |
| Structural-growth discovery and bottleneck research | **Rebuild** as independent MB2 capabilities | No existing implementation is established by the current evidence. Preserve separate structural evidence and ranking. |
| SSIE corporate-event intelligence | **Research** source/specification, then integrate internally if confirmed | Locate the canonical SSIE implementation/spec and owner before creating or merging modules. |

QE3 allocation, risk and arbitration machinery may inform integration design after source verification. None substitutes for MB2’s company research, structural thesis, forward-earnings or valuation capabilities.

### 5. Unresolved evidence required to close Phase 0

1. Locate the original V1 source repository, archive or commit; record version, dependencies, configuration, data-provider behavior and the actual scoring, ranking and decision rules. If unavailable, document the search scope and the decision to reconstruct.
2. Inspect each CSV’s headers, row counts, date coverage, units, source and entity identifiers. Reconcile `input_stocks.csv` versus `input_stocks1.csv`, explain the US/NSE separation, validate `pnl.csv` calculations and resolve `screening_summary.csv` inconsistencies.
3. Identify the exact V1 universe date and confirm whether “approximately 500 stocks” is a historical membership count or a maintained universe definition.
4. Review the complete V2 source and dependency versions. Resolve the placeholder fundamentals, ten-stock limit, fallback assumptions, provider/rate-limit behavior, stale and missing values, corporate actions, units and error handling.
5. Establish `sample_data.csv` provenance and determine whether it is synthetic, illustrative or observed data. Keep it out of performance evidence until resolved.
6. Provide the intended QE3 checkout/branch/commit and the verified paths for the profile, allocator, discipline, arbitration, normalizer and tests. Trace their callers and data contracts; recheck the reported limits and normalization semantics there.
7. Locate the authoritative SSIE specification/source and confirm the canonical meaning of CUO before fixing downstream schemas.
8. Record data-source licensing/usage constraints, entity mapping, restatement handling and reproducible evidence needed for any reconstructed or merged capability.

### 6. Phase 0 exit status and Phase 1 approval gate

**Phase 0 status:** The supplied V1/V2 file inventory is recorded. QE3 reuse findings are preliminary integration leads. Original scoring-source recovery, source provenance, QE3 path verification and several data-quality questions remain unresolved. The dispositions above are proposed and evidence-bounded.

**Decision-log addition:**

| ID | Decision / position | Status |
|---|---|---|
| D-009 | Phase 0 dispositions are proposed and evidence-bounded; Phase 1 requires explicit user approval after unresolved evidence is reviewed. | Pending approval |

**Phase 1 remains closed.** No Phase 1 contract, schema or implementation work may begin until the user explicitly approves the Phase 0 consolidation record after reviewing the unresolved evidence. That approval must identify which source-recovery questions are resolved or accepted as unresolved, confirm the intended QE3 source revision, and ratify or revise the component dispositions. Record the approval and date in this document’s decision log before Phase 1 starts. Approval of this document does not authorize broker connectivity, order placement or LIVE execution.


---

## Revision 1.2 — Repository Source Evidence Addendum

**Evidence date:** 2026-12-09  
**Purpose:** Record repository evidence found while continuing Phase 0 source recovery. This addendum does not authorize Phase 1.

### V1/V2 source location and verification

The recovered V1/V2 files listed in Revision 1.1 are present under `ELITE MULTIBAGGER AUTO-MODULE (v1.0)/` on branch `release/multibagger-source-stable`, at commit `12fb9be94902abb9d57fcd138033e93aa03f636f`. The branch contains the nine listed V1 CSVs and five listed V2 files. The V1 directory contains no Python scoring or ranking source.

The GitHub blob sizes for the V1 CSVs and V2 `sample_data.csv` are lower than the supplied Windows file lengths by exactly one byte for each LF line. This is consistent with CRLF-to-LF line-ending normalization. The V2 Python source sizes match the supplied listing (1,322 bytes and 2,143 bytes). This confirms repository locations and is consistent with the prior inventory, but it is not a byte-for-byte comparison against the original Windows files.

Direct review of the V2 source at that branch confirms:

- `data_loader.py` uses yfinance and a fixed ten-symbol NSE list. It assigns hardcoded `promoter_holding`, `revenue_growth`, `profit_growth` and `capex_growth` values (50, 15, 15 and 20 respectively) rather than sourced observations.
- `market_data.py` uses yfinance for prices and market context. India VIX falls back to 17 when the feed is empty or errors; market sentiment is a five-day Nifty price-change proxy with ±1% thresholds and returns `UNKNOWN` on errors.
- `sample_data.csv` has three rows and no source or observation metadata. Its provenance remains unresolved.

### QE3 source revision candidate

The QE3 files cited in Revision 1.1 are present on `release/qe3-v1-institutional` at commit `dc84f38c89054a67fa323ede89d063207922c2f9`. Source review at that commit confirms:

- `MultibaggerProfile` exists and sets a minimum score threshold of 68; the file establishes a profile threshold, not a fundamental multibagger research engine.
- `conviction_scaler.py` assigns the Multibagger profile a 20% scale factor and can recommend `BUY_MORE` or `HOLD`. `capital_allocator_v2.py` separately assigns a 25% default capital bucket.
- The Multibagger overtrade guard is configured for two trades per day and a four-loss streak; the revenge guard locks the profile for 180 minutes after a stop loss.
- The decision-arbitration test uses BTC signals for its scalp-versus-Multibagger case; this does not validate company fundamentals or valuation.
- `signal_normalizer.py` maps `ACCUMULATE` to `BUY` in its side aliases and preserves the raw input mapping in metadata. The canonical side still becomes `BUY`, so recommendation/intent semantics require an explicit MB2 contract decision.

The current MB2 architecture branch does not contain these QE3 modules. The source branch above is therefore a verified candidate for design review, not a user-confirmed source authority. D-009 remains pending: confirm this QE3 revision and ratify or revise the Phase 0 dispositions before Phase 1 work begins.


---

## Revision 1.3 — Phase 1 Architecture & Contract Specification

**Revision date:** 2026-12-09  
**Phase 1 status:** Architecture and interface baseline drafted; implementation has not started.  
**Approval record:** On 2026-12-09, the user replied “proceed” to the D-009 approval question. This approves the Phase 0 basis recorded above: accept V1 scoring-source recovery as unresolved, use `release/qe3-v1-institutional` at `dc84f38c89054a67fa323ede89d063207922c2f9` as the QE3 source revision for design, and ratify the proposed Phase 0 component dispositions. D-009 is satisfied for Phase 1 architecture work.

### 1. Phase 1 scope

This revision defines logical ownership, versioned record shapes and exchange rules for MB2 and GOW. It formalizes the architecture baseline; it does not authorize a broker integration, trading action or LIVE execution.

The contract is designed around issuer research and opportunity state. A market signal, trading side or normalized execution value does not replace the MB2 research recommendation or thesis lifecycle.

### 2. Logical modules and ownership

| Module | Owns | Does not own |
|---|---|---|
| Conventional Discovery | Candidate generation from financial quality, growth, valuation and technical context; path-specific features and score snapshot | Structural thesis facts, GOW timing or execution |
| Structural Discovery | Industry change, bottleneck, value-chain shift, company capture thesis and structural score snapshot | Conventional score, instrument actionability or execution |
| Company Identity | Canonical issuer identity and issuer-to-instrument mappings, including effective dates | Research conviction or market prices |
| Evidence Registry | Source metadata, retrieved artifacts, claims, provenance and evidence version history | Thesis conclusions or source-independent truth |
| Company Research & Valuation | Business dossier, counter-thesis, forward assumptions, valuation cases and sensitivities | Broker orders or GOW timing |
| SSIE Specialist | Corporate-event discovery, classification, status and event evidence, as an internal MB2 capability | A separate top-level engine or unverified event confirmation |
| Thesis Lifecycle | Thesis state, review timestamps, state-transition reasons and invalidation history | Rewriting prior evidence or ranking history |
| Ranking & Validation | Separate conventional/structural rankings, score explanation, data-quality checks and promotion validation | A single opaque combined authority |
| Persistence & Audit | Durable, versioned records and observable write results | Silent success on failed writes |
| MB2–GOW Adapter | Contract validation, serialization, idempotent publication and explicit rejection/degraded status | Shared mutable state, research decisions or trade execution |

Module ownership is exclusive for canonical records. Other modules refer to records by stable identifiers and append versioned observations; they do not edit another module’s owned state.

### 3. Shared contract rules

- Every payload identifies its schema and producer version. Timestamps use RFC 3339 UTC; financial values carry currency, unit, reporting period and consolidation basis where applicable.
- Issuer identity is carried separately from listing identity. A ticker is not a stable company identifier.
- Evidence references identify their source and temporal provenance. A missing, stale, conflicting or unverified value stays explicitly marked; it is never replaced by a fabricated value or silent zero.
- Conventional and structural scores remain separate. A score includes its scale identifier and method/configuration version; values from different scales or versions are not compared as if equivalent.
- Thesis records and published snapshots are immutable by revision. A correction or state change creates a new revision with a reason and a link to the superseded revision.
- MB2’s research lifecycle/recommendation and GOW’s market assessment are separate fields owned by separate engines. Neither engine overwrites the other’s record.

### 4. MB2 opportunity snapshot — `mb2.opportunity.v1`

This is the versioned MB2-to-GOW research payload. It is a research record, not an order or execution instruction.

| Field | Type / requirement | Meaning and validation |
|---|---|---|
| `schema_version` | String; required, fixed to `mb2.opportunity.v1` | Contract identity; unknown major versions are rejected. |
| `opportunity_id` | Stable string; required | MB2 opportunity identity, unchanged across revisions. |
| `revision` | Positive integer; required | Monotonically increases for a material record change. |
| `supersedes_revision` | Positive integer or null | Prior revision replaced by this snapshot. |
| `company_id` | Canonical string; required | Issuer identity from Company Identity; not inferred from ticker alone. |
| `instruments` | Non-empty array; required | Each item contains symbol, exchange and asset type, with effective mapping dates where known. |
| `discovery_paths` | Non-empty array of `CONVENTIONAL`, `STRUCTURAL`; required | Preserves which independent discovery path qualified the opportunity. |
| `research_state` | Lifecycle enum; required | Uses the lifecycle in §6. |
| `research_recommendation` | `BUY`, `ACCUMULATE`, `WATCH`, `AVOID` or null; required | MB2 research stance. Null means no stance has been assigned; it must not be inferred from a score. |
| `thesis_summary` | String; required for `RESEARCHED`, `WATCHLIST` or `ACTIVE_THESIS` | Concise business thesis, not a price-timing instruction. |
| `scores` | Object; required | Separate conventional, structural and research-conviction entries. Each populated entry carries value, scale ID, method version and calculation timestamp; absent paths are null. |
| `evidence_refs` | Array of stable evidence IDs; required | At least one verified evidence reference is required before `WATCHLIST` or `ACTIVE_THESIS` publication. |
| `valuation_context` | Object or null | Method, currency, range, as-of date, assumptions and evidence references. Null means not yet assessed. |
| `catalysts`, `risks`, `invalidation_conditions` | Arrays; required, may be empty | Separate potential/confirmed event status and explicit thesis failure conditions. |
| `data_quality` | Object; required | Coverage state, stale/missing field list and conflicts. Must not label incomplete inputs as complete. |
| `data_as_of` | Timestamp; required | Latest underlying observation time represented by the snapshot. |
| `created_at`, `updated_at` | Timestamps; required | Record lifecycle timestamps. |
| `engine_version`, `configuration_version` | Strings; required | Reproducibility identifiers for the producing MB2 build and configuration. |
| `change_reason` | String; required after revision 1 | Explains state, thesis, evidence, score or mapping changes. |

The score scale, weight calibration and promotion thresholds are not fixed here. A score is interpretable only with its scale and method/configuration version. The canonical CUO expansion remains open and is not added as a contract field until its established meaning is confirmed.

### 5. Evidence reference — `mb2.evidence-ref.v1`

An evidence reference points to an immutable evidence record; it does not embed a mutable copy of a source document in every opportunity snapshot.

Required attributes:

- `evidence_id`, `company_id` or affected entity IDs, and a concise claim.
- `claim_kind`: `REPORTED_FACT`, `MANAGEMENT_GUIDANCE`, `ANALYST_ESTIMATE`, `ENGINE_ESTIMATE`, `ASSUMPTION` or `UNVERIFIED`.
- Source identity/type and available citation or artifact locator.
- Publication time, retrieval time, effective time and reporting period as applicable.
- Value, currency/unit and consolidation basis for structured financial claims.
- Verification/conflict status and provenance/version metadata.

An estimate, assumption or inference must not be represented as a reported fact. Conflicting evidence remains separately addressable and linked to the affected claim.

### 6. Lifecycle and promotion

Use the existing proposed lifecycle:

`DISCOVERED → SCREENED → RESEARCH_PENDING → RESEARCHED → WATCHLIST → ACTIVE_THESIS → INVALIDATED / REALIZED / ARCHIVED`

Transitions are append-only events with `from_state`, `to_state`, timestamp, actor/module, reason and evidence references. A ranking change alone cannot rewrite lifecycle history. Promotion to `WATCHLIST` or `ACTIVE_THESIS` requires verified evidence references, issuer/instrument mapping, a data-quality result and a recorded review. `INVALIDATED`, `REALIZED` and `ARCHIVED` are terminal for that thesis revision; reopening requires a new revision and explicit reason.

### 7. GOW market assessment — `gow.market-assessment.v1`

GOW owns this separate response. It assesses market conditions for a referenced MB2 opportunity without changing the MB2 thesis.

Required attributes:

- `schema_version`, `assessment_id`, `opportunity_id`, `company_id`, and the instrument mapping assessed.
- `assessed_at`, `market_data_as_of`, `gow_engine_version` and configuration version.
- `assessment_state`: `ASSESSED`, `NOT_ACTIONABLE`, `DEGRADED`, `STALE` or `REJECTED`.
- Market regime, timing state, liquidity and volatility observations, each with units/as-of time and source/evidence references.
- Instrument-level constraints and explicit missing/stale inputs.

An unavailable GOW assessment is represented as unavailable/degraded; it does not block MB2 research. A GOW assessment cannot alter MB2’s `research_state`, `research_recommendation`, thesis, evidence or valuation.

### 8. Signal semantics and lossless normalization

Where a signal-like input is exchanged, preserve these independent values:

| Field | Allowed meaning |
|---|---|
| `action` | Directional action: `BUY`, `SELL`, `HOLD`, or null |
| `recommendation` | Research stance: `BUY`, `ACCUMULATE`, `WATCH`, `AVOID`, or null |
| `intent` | Position intent: `ENTRY`, `ADD`, `EXIT`, `REDUCE`, or null |

The original source value, raw payload reference, mapping rule and normalizer version are retained. `ACCUMULATE` must remain `recommendation=ACCUMULATE`; it does not imply `action=BUY` or `intent=ADD` unless the source explicitly supplies those meanings or a separately approved rule establishes them. If a downstream compatibility layer maps it to `BUY`, that derived value is marked as a compatibility mapping and cannot replace the canonical values.

### 9. MB2–GOW exchange and failure behavior

- Phase 1 defines a shadow/read-only exchange. MB2 publishes versioned research snapshots; GOW returns separately versioned market assessments. No broker order, execution route or LIVE control is part of either payload.
- Publish only records with valid schema, stable issuer/instrument mapping, a supported lifecycle state and required evidence. Other records remain in MB2 with an explicit rejection reason.
- The idempotency key is the tuple `(producer, schema_version, opportunity_id, revision)`. Repeating the same key and content is a no-op; the same key with different content is a conflict and is rejected.
- Unknown major schema versions, missing required identity, invalid timestamps and invalid enums are rejected with a structured error containing code, field, retryability and record ID. A rejected record is never partially applied.
- Stale or incomplete data may be stored as a degraded research snapshot, but cannot silently qualify for promotion. Provider outage, persistence failure and adapter failure have observable failure states.
- Retries preserve the same idempotency key. Recovery/replay must not create duplicate opportunity revisions or overwrite newer GOW assessments.
- No shared mutable objects or database writes across engine boundaries. Exchange occurs through the adapter and versioned records only.

### 10. Feedback record — `gow.feedback.v1`

GOW may return a versioned observation linked to `opportunity_id` and `assessment_id`: observation time, market/outcome facts, evidence references, source/configuration version and an explicit feedback type. Feedback is appended to MB2’s monitoring history; it cannot directly promote or invalidate a thesis without MB2 validation and an auditable transition. No order or broker result is implied.

### 11. Open Phase 1 design decisions

The following remain explicit decisions for the architecture review; this revision does not fabricate them:

1. Canonical company/instrument identifier formats and corporate-action alias policy.
2. Score scales, numerical weights, missing-data penalties and promotion thresholds.
3. Maximum evidence/data staleness by source and field.
4. Final SSIE event taxonomy and canonical CUO definition.
5. Valuation range units/currency and permitted scenario representation.
6. Supported schema negotiation and retention/replay windows.
7. Required review actor/approval roles for lifecycle transitions and manual overrides.

### 12. Phase 1 exit evidence

Phase 1 is complete when the architecture owner approves the module ownership table, the opportunity/evidence/GOW/feedback contracts, signal-semantic rules, versioning/error/idempotency policy and the explicit treatment of the open decisions above. Only after that contract review should Phase 2 consolidation implementation be proposed as a separate, reviewable change set. This document change records the Phase 1 design baseline; it does not begin implementation.


---

## Revision 1.4 — Phase 2 Candidate Audit & Consolidation Scope

**Revision date:** 2026-12-09  
**Audit scope:** Existing conventional discovery and market-data candidates on the architecture branch, the approved QE3 source revision, and the recovered V1/V2 source branch.  
**Outcome:** No current component meets the evidence and contract requirements for direct Phase 2 runtime consolidation. The audit below records a scoped change set; no runtime code was changed.

### 1. Candidate source findings

| Candidate | Source evidence | Phase 2 assessment |
|---|---|---|
| V1 historical CSVs | Present on `release/multibagger-source-stable`; nine data files, no V1 Python scoring source | Retain as historical evidence. Cannot merge or reproduce the original ranking implementation. |
| V2 `data_loader.py` | Ten hardcoded NSE symbols; `promoter_holding=50`, `revenue_growth=15`, `profit_growth=15`, `capex_growth=20` are constants | Exclude from production research/scoring. It is not a verified fundamentals adapter. |
| V2 `market_data.py` | yfinance data functions with fixed fallback values, including India VIX 17 and `UNKNOWN` sentiment | Retain as prototype reference only; it has no MB2 evidence/provenance contract. |
| QE3 `alpha_scanner/universe_manager.py` | Hardcoded multi-asset symbol groups and seeded default liquidity/volatility scores | Do not use the seeded values as observed market data or as an MB2 issuer universe. |
| QE3 `alpha_scanner/market_data_adapter.py` | Synthesizes missing high/low, volume and spread arrays; defaults depth score to 0.5; stamps local current time rather than carrying provider observation time | Not suitable as an MB2 evidence source. Any later technical reuse must pass through a strict source/freshness adapter that rejects synthetic fields. |
| QE3 `alpha_scanner/signal_detector.py` and `opportunity_ranker.py` | RSI, MACD, VWAP, Bollinger, ATR, volume and trend signals; ranker defaults to 0.4 signal / 0.2 volatility / 0.2 liquidity / 0.2 trend weights | Technical/actionability signals only. They do not establish financial quality, growth, forward earnings or valuation. Keep separate from MB2 business-research scores. |
| QE3 `alpha_scanner/scanner_core.py` publication hook | Derives `sharpe`, `profit_factor`, `max_dd`, `win_rate` and `expectancy` from scanner score/strength and assigns `sample_size=30` | These are synthetic heuristic metrics, not measured outcomes. Exclude them from MB2 evidence and validation inputs. |
| QE3 `quant_ecosystem/market/market_data_engine.py` | Stub interface; `get_price()` returns `None` | No data capability to merge. |
| QE3 `quant_ecosystem/market_data/market_data_engine.py` | yfinance candle download; returns an empty list on error, with no provenance, freshness or source-quality record | Prototype/reference only. Do not treat returned candles as validated MB2 evidence. |
| QE3 `MarketDataRouter` and providers | Capability-based routing/failover exists on the approved QE3 source branch. FYERS and Groww do not advertise fundamentals; ViewTrade advertises fundamentals only for US/Global markets and requires an authenticated client. Routing tests use dummy providers. | Retain the router as a design reference. Current inspected providers/tests do not establish an NSE fundamentals source or its data quality. Do not copy the provider stack into MB2 yet. |

The Alpha Scanner technical path is `UniverseManager → MarketDataAdapter → SignalDetector → OpportunityRanker`. Its outputs are trading-oriented candidate signals; its synthetic field defaults and scanner-generated outcome-like metrics fail the Phase 1 evidence rules. The provider router offers a useful capability-routing pattern, but its current provider coverage does not close MB2’s Indian fundamentals gap.

### 2. Phase 2 dispositions

- **Retain** V1 CSVs as immutable historical research inputs; keep the V1 score generator marked unrecovered.
- **Exclude from active MB2 scoring** the V2 hardcoded fundamentals and unverified sample values.
- **Do not merge** Alpha Scanner ranking or seeded universe data into the MB2 conventional or structural scores.
- **Retain for later review** Alpha Scanner technical indicators only as optional market context, after provenance and staleness are available and all synthetic fallbacks are disabled at the MB2 boundary.
- **Retain as an integration reference** the QE3 MarketDataRouter capability model; use only after an eligible NSE provider, data fields, licensing and provenance have been verified.
- **Rebuild** fundamental acquisition and scoring if original V1 logic cannot be recovered. The rebuild must emit explicit missing/stale states and evidence references; it must not seed fabricated values or performance metrics.
- **Keep portfolio allocation, discipline and arbitration outside this Phase 2 discovery change set.** They belong to later integration review and do not qualify an issuer as a multibagger opportunity.

### 3. Change-set boundary and next prerequisite

The Phase 2 candidate audit is complete. The runtime consolidation change set is intentionally empty because no inspected conventional/fundamental component passes the evidence gate. Adding wrappers around the current synthetic or placeholder paths would create an appearance of validation without supplying source-backed financial evidence.

The next implementable Phase 2 change set is a source-backed MB2 fundamentals adapter and data-quality layer, with a separate optional technical-context adapter. Before writing it, select or provide an NSE fundamentals source and settle its usage/licensing constraints, historical depth, update cadence, issuer/instrument mapping and available reporting-period fields. The adapter can then be specified against `mb2.evidence-ref.v1` and `mb2.opportunity.v1`, preserving missing values as unavailable.

No broker connections, market orders or LIVE execution are part of this audit or the next proposed Phase 2 scope.


---

## Revision 1.5 — Phase 2 Source Decision & CSV Staging Adapter

**Revision date:** 2026-12-09  
**Source decision:** Use manually exported Screener.in CSV files as the initial local input format. Screener's support guide states that it provides no API, supports CSV export for use in scripts, includes NSE/BSE exchange codes and industry, and makes export a Premium feature ([Screener CSV export guide](https://support.screener.in/article/28-export-screen-results)). This selection fits the previously described Screener.in research source and avoids automated scraping, API calls and a cloud service. Export access may require an existing Premium subscription; no subscription was purchased or enabled.

**Code change:** `quant_ecosystem/adapters/screener_csv_ingest.py` was added in commit `3968f6d8a5da7112c632a259b2d6c2b266f9a14b`. It reads a user-provided UTF-8/UTF-8-SIG CSV locally and emits immutable staging rows with the source file name, SHA-256, ingestion timestamp, optional user-supplied export timestamp, company name, available NSE/BSE codes, industry and all original header/value pairs. It flags absent or duplicated exchange codes and rejects ambiguous/duplicate headers, rows with excess values, missing company names and empty exports.

**Evidence boundary:** The importer does not fetch or scrape Screener, assign a canonical `company_id`, infer a reporting period, parse values as financial metrics, assign currency/unit, map fields to `mb2.evidence-ref.v1`, or calculate research scores. The raw rows are staging inputs, not verified evidence or publishable MB2 opportunities. Unknown and blank values remain raw; no placeholders are introduced.

**Next Phase 2 evidence:** Provide one representative Screener CSV export with any private account or portfolio columns removed. Map its exact headers and temporal basis to the evidence contract, confirm which fields are quarterly/annual/latest snapshots and whether values are standalone or consolidated, then define explicit field mappings. Until that mapping is reviewed, the importer remains a staging component outside the scoring and GOW publication paths.

No network client, broker adapter, order route or LIVE execution code was added.

---

## Revision 1.6 — Generic Screener-to-Evidence Mapping Template

**Revision date:** 2026-12-09  
**Status:** Generic template only; no source fields are approved for scoring because a representative export was not supplied.

This template defines the information required to review each mapping. It does not define Screener column names, financial units, period semantics, or a production parser. Leave unresolved values unset and keep mappings disabled.

### Mapping template

```yaml
source_artifact:
  source_id: screener.in
  file_name: null
  sha256: null
  retrieved_at_utc: null
  source_export_time: null # null unless explicitly stated by the export or user

entity_mapping:
  source_identity_columns: [] # exact headers only
  canonical_company_id: null # must come from a reviewed exchange-code crosswalk
  identity_status: UNRESOLVED # VERIFIED | AMBIGUOUS | UNRESOLVED

field_mappings:
  - source_header_exact: null
    target_claim_or_field: null
    claim_kind: UNVERIFIED
    value_parser: null # explicit parser; no inferred scaling
    unit: UNKNOWN
    currency: UNKNOWN
    reporting_period:
      source_header_exact: null
      raw_value: null
      normalized_period: null # only if directly supported by source
      basis: UNKNOWN # QUARTER | FY | TTM | AS_OF_DATE | UNKNOWN
    consolidation_basis: UNKNOWN # STANDALONE | CONSOLIDATED | UNKNOWN
    transformation: null # document any arithmetic; default is no transformation
    missing_or_invalid_policy: PRESERVE_AS_UNAVAILABLE
    validation_rules: []
    evidence_locator: null # source artifact + row/header locator
    mapping_status: DISABLED_PENDING_REVIEW
```

### Review and promotion rules

- Preserve the source CSV unchanged; retain its SHA-256, exact headers, raw cell values and row locator. The staging importer remains the source artifact recorder.
- Map company identity only from an explicitly reviewed NSE/BSE code crosswalk. Names alone do not resolve identity; ambiguous or missing codes stay unresolved.
- Set every `source_header_exact` to a header observed in the actual export. Do not infer a field from a familiar label or position.
- Keep raw reported text separate from any normalized value. Declare a parser, unit, currency and any scaling or transformation before using a normalized value.
- Record the reporting period and whether the figures are standalone or consolidated only when explicitly available or independently verified. Otherwise retain `UNKNOWN` and do not score that claim.
- Use `UNVERIFIED` until the value is tied to an adequate source citation and its claim type is reviewed. Do not represent a third-party snapshot as a reported fact solely because it looks financial.
- Keep blanks, unsupported values, parse failures, conflicting values and duplicate identity matches unavailable or quarantined; do not replace them with zero, defaults or guessed values.
- Promote a field mapping only after a representative export has been reconciled against cited source records, each field rule has been reviewed, and the evidence record satisfies `mb2.evidence-ref.v1`. Record reviewer and mapping version.
- Until those conditions are met, these fields are staging-only and remain excluded from MB2 scores, opportunities and GOW publication.

**Remaining prerequisite:** A sanitized representative export is still needed to replace this generic template with verified header, period, unit and consolidation mappings. No new runtime parser, scoring integration, network path, broker route or LIVE execution behavior is introduced by this revision.

---

## Revision 1.7 — Holdings Snapshot Classification

**Revision date:** 2026-12-09  
**Status:** The supplied workbook was reviewed for structure only. Account identifiers, security names and position values are not copied into this repository.

The workbook contains broker-specific position tables with security identifiers, quantities, average purchase prices, invested/current values and unrealized profit/loss fields. These describe portfolio positions and market marks. They do not provide issuer fundamentals or quarterly/annual financial evidence, so they cannot populate `mb2.evidence-ref.v1` or support MB2 scoring.

The QE3 `PortfolioEngine` stores positions as `symbol`, `net_qty` and `avg_price`. Its replacement interface does not carry source worksheet, ISIN, currency, as-of time, price provenance or cost-basis conventions. Importing a statement directly into that shape would lose information needed to reconcile a holdings snapshot.

A separate portfolio snapshot adapter must define an explicit source-sheet and header mapping, reviewed ISIN-to-instrument resolution, quantity semantics, currency and as-of rules, valuation and cost-basis treatment, duplicate handling and reconciliation. Preserve the source artifact and raw values. Keep unresolved fields unavailable. Any import must remain a portfolio snapshot operation and must not trigger broker orders or LIVE execution.

**MB2 disposition:** Keep the Screener CSV-to-evidence mappings disabled pending a representative Screener export. Treat brokerage holdings statements as a separate portfolio-data source, outside issuer evidence and multibagger scoring.


---

## Revision 1.8 — Holdings Header Map

**Revision date:** 2026-12-10  
**Status:** Provisional header map from workbook structure only. No position rows or account-specific values are included.

The observed headers support staging raw portfolio-position fields. Their destination meanings remain provisional until instrument identity, sign convention, currency and as-of basis are resolved per source sheet.

| Observed source header(s) | Provisional staged field | Mapping rule |
| --- | --- | --- |
| `Stock Name`, `Name` | `display_name_raw` | Preserve as a label. Do not use the label alone as a QE3 symbol or canonical issuer ID. |
| `ISIN` | `isin_raw` | Candidate instrument identifier. Resolve through a reviewed security master before mapping to a tradable symbol or company ID. |
| `Quantity`, `Qty` | `quantity_raw` | Preserve source value and sign. Do not assume a positive quantity means a long position until source semantics are confirmed. |
| `Average buy price`, `Buy price`, `Avg Buy Price ($)` | `average_cost_raw` | Keep currency and per-unit basis unresolved until confirmed for that worksheet. |
| `Buy value`, `Invested value`, `Invested Amount ($)` | `reported_cost_total_raw` | Retain as a source control for reconciliation; do not silently derive or replace average cost. |
| `Closing price`, `LTP ($)`, `Previous close` | `reported_price_raw` | Preserve the exact source header and mark type. Treat `Previous close` as a distinct mark from closing or last-traded price. |
| `Closing value`, `Current value`, `Current Value ($)` | `reported_market_value_raw` | Retain for reconciliation with quantity and price only after currency and valuation timing are known. |
| `Unrealised P&L`, `Unrealised P&L %`, `P&L ($)`, `Day P&L ($)`, `1D Change`, `Weight` | `reported_metric_raw` | Keep the metric name and source value. Do not use these fields as position quantity or unit cost. Distinguish daily change from unrealized P&L. |

### Promotion requirements

- Store the original workbook as an immutable source artifact and preserve each source worksheet, exact header, raw cell value and row locator.
- Resolve each ISIN to a stable instrument record, including exchange/listing where relevant. Keep unresolved or duplicate matches quarantined.
- Declare currency, quantity precision/sign, as-of time, price type and cost-basis convention separately for each worksheet. Do not mix currencies or infer a global currency from the workbook.
- Reconcile reported cost, market value and P&L only when their period, currency, fees and calculation basis align. Preserve source values separately from any computed checks.
- The existing `PortfolioEngine.replace_positions` interface accepts `symbol`, `net_qty` and `avg_price` and cannot retain ISIN, currency, as-of time or source provenance. Do not promote a workbook snapshot directly into that state until a separate snapshot contract preserves those fields and replacement behavior is reviewed.

**Disposition:** This header map is for a future portfolio snapshot staging adapter. It remains outside `mb2.evidence-ref.v1`, MB2 scoring and GOW publication. No workbook values were uploaded, no positions were changed and no broker route was invoked.


---

## Revision 1.9 — Synthetic CSV Mapping Demonstration

**Revision date:** 2026-12-10  
**Status:** Synthetic mapping example only. Its headers and values are invented and do not represent a real Screener.in export.

The fixture `docs/multibagger2/fixtures/mb2_synthetic_screener_export.csv` exercises the existing raw CSV staging shape with one clearly synthetic company. The exact metric headers include period, unit and consolidation labels so the example mapping does not need to infer those attributes.

| Exact synthetic CSV header | Candidate claim | Period | Unit / currency | Basis | Parser |
| --- | --- | --- | --- | --- | --- |
| `Revenue FY2025 INR consolidated` | Revenue for FY2025 | FY2025 | INR / INR | CONSOLIDATED | decimal |
| `Net Profit FY2025 INR consolidated` | Net profit for FY2025 | FY2025 | INR / INR | CONSOLIDATED | decimal |
| `ROE FY2025 percent consolidated` | Return on equity for FY2025 | FY2025 | percent / none | CONSOLIDATED | percentage |

`Company`, `NSE Code` and `BSE Code` remain candidate identity fields. The name is a display label and the dummy exchange codes do not resolve to a canonical `company_id`. Industry remains a raw classification label.

`quant_ecosystem/adapters/screener_evidence_mapper.py` accepts explicit exact-header `FieldMapping` definitions and produces `EvidenceCandidateBatch` objects. Each candidate carries the raw and parsed value, declared period/unit/currency/basis, source hash and row/header locator. Numeric grouping commas and dot decimals are parsed without changing scale; percentage values stay in percentage points.

Candidate records use `claim_kind=UNVERIFIED`, have no `evidence_id` or canonical `company_id`, and set `evidence_reference_eligible=false` and `publishable=false`. Missing mapped cells are skipped with warnings; missing exact headers or malformed nonblank numeric values reject the mapping. These candidates cannot enter MB2 scores or GOW publication.

The CSV reader accepts an explicit `source_id` override for synthetic fixtures. The normal source default remains `screener.in`; the fixture must be loaded with a synthetic source ID.

**Next mapping step:** Replace the synthetic headers and mapping definitions with exact headers from a real Screener export, then verify units, period, standalone/consolidated basis and source citations. The synthetic fixture demonstrates contract mechanics only and does not establish source compatibility.


---

## Revision 2.0 — Intelligent Column Discovery

**Revision date:** 2026-12-10  
**Status:** Header discovery and mapping candidates are implemented. Source-specific meanings remain subject to review.

`screener_csv_ingest.py` now recognizes common company, NSE/BSE identifier and industry aliases such as `Issuer Name`, `NSE Symbol`, `BSE Scrip Code` and `Sector`. It still preserves every original header/value pair. Duplicate or normalization-colliding headers are rejected with the colliding names so they can be examined before import.

`screener_evidence_mapper.py` provides `discover_screener_csv_headers`, `discover_screener_columns`, `discover_screener_batch_columns` and `infer_field_mappings`. Discovery returns one record for every source column, including column index, exact header, canonical candidate, match method, period/unit/currency/scale/basis candidates, unresolved metadata, and a disposition.

Disposition rules:

- Unique supported aliases are `IDENTIFIED`. Identity and context fields are reported as non-metric fields.
- Financial metric headers with missing period, unit, currency where required, or consolidation basis are `NEEDS_METADATA`; they do not become inferred `FieldMapping` entries.
- Generic or conflicting headers such as `Profit` or `Price` are `AMBIGUOUS` and keep their candidate fields for review.
- Near matches receive suggestions only and are marked `NEAR_MATCH_REVIEW`; the suggested mapping is not applied.
- Unrecognized headers remain `UNMAPPED_VISIBLE` in the discovery report and remain present in the raw staging row.
- Headers that collide after normalization are `AMBIGUOUS_DUPLICATE`; full CSV import continues to fail closed until the source headers are disambiguated.

The synthetic fixture `docs/multibagger2/fixtures/mb2_synthetic_screener_export.csv` now includes mixed aliases and formatting: `Sales Growth`, `Net Sales`, `PAT`, `ROE`, abbreviations, currency/scale labels and an unfamiliar `Custom Memo` column. Discovery identifies each header or reports it for review. The sample is fictional and does not claim these are real Screener export headers.

`infer_field_mappings` creates exact-header mappings only for uniquely identified fundamental metrics whose period, unit, required currency and consolidation basis are explicit in the header. Scale labels such as `INR crore` are retained as units; numeric values are not converted. The candidate mapper continues to emit `UNVERIFIED` candidates only, with no canonical company ID, evidence ID, scoring or publication.

**Limit:** Alias discovery identifies likely meanings but does not establish the provider's accounting definition, sign convention, period interpretation or source truth. Replace or confirm the aliases against a real Screener export before production use. Every unmapped or review-required column remains visible in the report rather than silently disappearing.
---

## Revision 2.1 — Content-Based Column Profiling

**Revision date:** 2026-12-10
**Status:** Synthetic mapping run only; no real Screener export has been validated.

Column discovery samples up to 200 data rows per column from a CSV or staged batch. It profiles value shape and explicit markers for reporting periods, consolidation basis, metric labels, security identifiers, percentages, currency and scale, numeric values, dates, booleans and text. The profile reports counts and candidate roles without retaining sampled raw cell values.

For a header that suggests a supported fundamental field, the sample must be consistent with that field before infer_field_mappings creates a mapping candidate. Mixed cell types are marked for review, and common missing-value markers are excluded from type profiling while remaining unchanged in staged raw values. Explicit percentage or currency markers can corroborate units. A bare numeric column does not identify whether it is revenue, profit, price or another measure, and a six-digit number alone is not treated as a security identifier.

When a header is unfamiliar, content can identify self-describing roles such as a reporting-period column, consolidation-basis column, metric-name column or ISIN/ticker-like identifier. Other uniform columns receive a type-only disposition; mixed columns receive a review disposition. Every source column stays represented in the report and raw staging record.

The synthetic fixture still produces three unverified fundamental mapping candidates for Net Sales/Revenue, PAT/Net Profit and ROE. Sales Growth remains blocked pending consolidation basis. Custom Memo is classified by its text contents only and receives no metric mapping. Candidates retain no canonical company ID or evidence ID and remain ineligible for scoring and publication.

**Limit:** Content profiling corroborates data type and explicit self-describing values; it does not verify provider definitions or infer semantic meaning from numeric magnitude. Confirm any production field mapping against a representative export and source documentation.

---

## Revision 2.2 — Phase 0 Recovery, Inventory & Consolidation Assessment

**Revision date:** 2026-12-10  
**Status:** Recovered local V1/V2 artifact inventory completed; original V1 scoring source remains unrecovered. QE3 integration review is limited to the inspected profile, portfolio/risk and signal-normalization components. This revision records evidence and dispositions; it does not authorize Phase 1 or runtime implementation.

### 1. Recovery scope and evidence boundary

The inventory below describes the recovered directories on the inspected workstation. It does not establish that no other copy, archive, source checkout or historical implementation exists elsewhere. The earlier source-recovery search found audit/inventory references and QE3 profile code, but did not recover the original V1 scoring implementation.

The recovered V1 directory contains nine CSV files and no Python source files. The recovered V2 directory contains five files, of which only two are Python implementation files. V2 is therefore a small data-layer prototype, not a complete engine.

### 2. Exact V1 inventory

Root: `ELITE MULTIBAGGER AUTO-MODULE (v1.0)/multibagger_engine/`

| Relative path | Bytes | Evidence-based disposition |
|---|---:|---|
| `data_files/history.csv` | 7,568 | RETAIN as historical signal observations; not verified backtest truth |
| `data_files/input_stocks.csv` | 505 | RESEARCH; financial inputs lack source, period and unit metadata |
| `data_files/input_stocks1.csv` | 102 | RETAIN separately as historical US input data; do not mix with NSE discovery |
| `data_files/nse_results.csv` | 514 | RESEARCH; reconstruct signal-generation logic before reuse |
| `data_files/nse_universe.csv` | 4,502 | RETAIN as a historical 500-symbol NSE universe snapshot; refresh and validate before current use |
| `data_files/output_results.csv` | 2 | RETIRE from implementation consideration; effectively empty |
| `data_files/pnl.csv` | 198 | RETAIN separately as historical US P&L data; validate calculation and provenance |
| `data_files/portfolio.csv` | 211 | RETAIN separately as historical US portfolio data; not an NSE discovery source |
| `data_files/screening_summary.csv` | 129 | REPAIR/INVESTIGATE; reported counts are internally inconsistent with the available history records |

#### V1 observations and unresolved questions

- `nse_universe.csv` contains 500 unique symbols in the recovered snapshot. This is historical coverage evidence, not proof of a current or continuously maintained 500-stock universe.
- `history.csv` contains 159 records across 76 unique stocks, with BUY, ACCUMULATE and IGNORE labels. Repeated records and mixed timestamp formats require normalization and run-identity analysis before any performance study.
- Historical records matched the recovered NSE universe. That confirms membership against this snapshot only.
- The screening summary reports 20 ranked and zero scored records while the history file contains BUY and ACCUMULATE records. The files may represent different runs or stages; the discrepancy is unresolved and must not be silently reconciled.
- The scoring formula, factor definitions, data source lineage, screening execution code and ranking logic were not recovered in the V1 directory.
- Financial input values have no adequate source, reporting-period, currency, unit or consolidation metadata. They are not approved for scoring.
- US input, portfolio and P&L artifacts remain a separate data lineage and must not be blended into NSE opportunity discovery.

### 3. Exact V2 inventory

Root: `ELITE MULTIBAGGER AUTO-MODULE (v1.0)/multibagger_engine_v2/`

| Relative path | Bytes | Evidence-based disposition |
|---|---:|---|
| `.gitignore` | 171 | REFERENCE only; ignored filenames do not prove implemented functionality |
| `data/__init__.py` | 0 | No implementation value |
| `data/data_loader.py` | 1,322 | REPAIR/REBUILD candidate; source and fundamental fields require validation |
| `data/market_data.py` | 2,143 | REPAIR/REBUILD candidate; prototype feed and sentiment assumptions require replacement or explicit labelling |
| `data/sample_data.csv` | 285 | RESEARCH only; sample values have no source attribution or temporal provenance |

The separately recovered V2 ZIP was 2,860 bytes and contained the same small data-layer prototype files. Its presence does not establish a fuller executable engine.

#### V2 implementation limitations

- The fundamental loader uses a hardcoded ten-symbol list.
- Promoter holding, revenue growth, profit growth and capex growth are hardcoded placeholders in the loader.
- The yfinance-derived fields do not, by themselves, establish verified reporting periods, source lineage, currency, units or consolidated/standalone basis.
- Market-data helpers use short historical windows and are not demonstrated as a validated real-time feed.
- The India VIX fallback value of 17 is synthetic fallback behaviour and must never be represented as a live observation.
- The market-sentiment helper uses a short NIFTY price-change proxy. It is not options put/call ratio (PCR) or a validated market breadth measure.
- Sample rows are unverified examples, not issuer evidence or historical outcomes.

### 4. QE3 Multibagger-related capability review

The inspected QE3 source establishes a Multibagger profile and supporting portfolio/decision machinery. It does not establish a fundamental discovery or valuation engine.

| QE3 capability | Observed behaviour | MB2 disposition |
|---|---|---|
| Multibagger profile and registry | `MULTIBAGGER` is a profile type and is registered | RETAIN as a profile/integration reference; not a discovery authority |
| Conviction scaler | Can return `BUY_MORE` or `HOLD` using position state and a trend proxy | RESEARCH/REUSE selectively for later portfolio integration; not issuer qualification |
| Capital allocator | Default Multibagger bucket weight is 25% | REUSE concept only after independent allocation, normalization and risk validation; 25% is not an approved MB2 allocation |
| Overtrade guard | Multibagger defaults include two trades per day and a four-loss streak limit | REUSE selectively as generic discipline policy; validate lifecycle and applicability |
| Revenge guard | Multibagger profile lock after a loss is 180 minutes | REUSE selectively as generic discipline policy; not a research-quality control |
| Decision arbitration | A test compares synthetic BTC scalp and Multibagger signals | REUSE only as a decision-infrastructure reference; the test does not validate multibagger research |
| Signal normalizer | Maps `ACCUMULATE` to canonical `BUY` | REPAIR/ADAPT at the contract boundary so recommendation semantics remain distinguishable |

The signal normalizer preserves the raw payload in metadata, but maps `ACCUMULATE` to `BUY` for the canonical side. MB2 must not lose the distinction between a new entry recommendation and an accumulation/add recommendation. Keep action, recommendation and intent as separate contract concepts where applicable; preserve the original source value and provenance.

The observed QE3 arbitration test uses constructed inputs and checks arbitration behaviour. It is not evidence of financial statement analysis, business quality, forward earnings, valuation, structural-growth discovery or realized multibagger performance.

### 5. Consolidation register

| Capability | Recovered source | Decision | Gate before reuse/build |
|---|---|---|---|
| Historical NSE universe | V1 CSV | RETAIN | Refresh membership, identifiers and as-of date |
| Historical screening records | V1 CSV | RETAIN | Normalize timestamps, identify runs and establish provenance |
| V1 scoring/ranking logic | Not recovered | REBUILD only if recovery fails | Continue bounded source recovery; document reconstruction assumptions |
| Fundamental input data | V1 CSV / V2 loader | RESEARCH, then REBUILD/REPAIR | Source, period, currency, unit, consolidation basis and issuer mapping |
| NSE technical results | V1 CSV / QE3 scanner candidates | RESEARCH/MERGE candidate | Recover logic, validate feeds and prevent synthetic fields from becoming evidence |
| V2 market data | V2 prototype / QE3 data components | MERGE/REPAIR candidate | Select canonical adapter and validate coverage, freshness and failure behaviour |
| V2 sample data and placeholders | V2 | RETIRE from evidence/scoring use | Keep only as clearly labelled test fixtures if needed |
| US portfolio and P&L artifacts | V1 CSV | RETAIN separately | Separate instrument universe and data lineage |
| QE3 Multibagger profile | QE3 | RETAIN as integration reference | Versioned contract and semantic compatibility |
| QE3 capital/risk/discipline | QE3 | REUSE selectively after validation | Independent risk review; no inherited allocation weights by default |
| Signal normalization | QE3 | REPAIR/ADAPT | Preserve BUY, ACCUMULATE, ADD, HOLD and EXIT semantics |
| Forward earnings and valuation | Not established in recovered V1/V2/QE3 profile | BUILD independently | Source-backed financial evidence and reproducible assumptions |
| Structural discovery and internal SSIE workflow | Not established by recovered V1/V2 artifacts | BUILD per approved roadmap | Traceable change-to-company economic transmission and event provenance |

No recovered V1/V2 component is approved for production reuse solely on the basis of this inventory.

### 6. Phase 0 conclusion

Phase 0 is **inventory-complete for the recovered workstation artifacts**, with original V1 scoring/source recovery explicitly unresolved. This is not a claim that every historical copy has been located, nor that the proposed replacement design has been validated in runtime.

The current evidence supports the following conclusions:

1. V1 is a historical CSV data collection; its scoring implementation was not recovered.
2. V2 is a small data-layer prototype with placeholders and unverified feed assumptions.
3. QE3 has a Multibagger profile and portfolio/risk/decision infrastructure, but the inspected evidence does not establish a fundamental multibagger discovery engine.
4. Historical V1 scores and signals must not be promoted as verified research conviction, backtest performance or evidence-backed recommendations.
5. Synthetic, placeholder, heuristic and unverified values must remain explicitly segregated from verified evidence.
6. MB2 conventional and structural discovery, evidence/research, forward earnings, valuation and thesis monitoring remain independent capabilities to be specified and validated.

### 7. Approval gate before Phase 1

Phase 1 contract design may begin only after the user reviews and approves the following:

- The Phase 0 inventory and dispositions in this revision.
- Whether further bounded recovery of original V1 scoring code is warranted, and the search locations considered in scope.
- The canonical source/data strategy for NSE fundamentals, including licensing/usage constraints and historical depth.
- The canonical ownership boundaries between MB2 research, QE3 portfolio/risk services and GOW market actionability.
- The semantic contract for action, recommendation and intent, including preservation of ACCUMULATE.
- The evidence, provenance, missing-data and validation rules required before any candidate can be scored or published.

Until that approval is explicit, do not start Phase 1 implementation, change runtime modules, alter GOW, connect brokers, submit orders or enable LIVE execution. GOW continues independently and must not be blocked by MB2 Phase 0.


---

## Revision 2.3 — Phase 1 Contract Review Defaults

**Revision date:** 2026-12-10  
**Status:** Proposed defaults for architecture-owner review. This is contract design only; it does not authorize runtime implementation.

The Phase 1 baseline in Revision 1.3 defines the ownership model and the opportunity, evidence, GOW and feedback payloads. The decisions below address its open items in §11 with conservative defaults. They are proposals, not approved production policy.

| Open decision | Proposed default for review | Boundary retained |
|---|---|---|
| Company and instrument identifiers | Assign an opaque, immutable internal `company_id` to each issuer and a separate `instrument_id` to each listed security. Store external identifiers with a namespace, issuer/instrument scope and effective dates. Use exchange MIC plus local symbol as a listing key; retain ISIN as a security identifier where available. | Names and tickers alone never resolve an issuer. Corporate actions and symbol changes create effective-dated mappings; they do not change the issuer ID. |
| Score scales, weights and thresholds | Keep conventional and structural scores independent. Each score carries its scale ID, method/configuration version, calculation time and input coverage. Missing required inputs yield an unavailable score with a reason, never zero. | Do not define a combined score, weights or promotion threshold until the method is validated on source-backed historical inputs and separately approved. |
| Data freshness | Evaluate freshness by source and field under a versioned policy. Preserve observation, publication and retrieval times and report `CURRENT`, `STALE` or `UNKNOWN`. | No universal time-to-live is set before a data source, field cadence and publication lag are known. Stale or unknown evidence cannot silently qualify an opportunity for promotion. |
| SSIE event taxonomy | Use a versioned event record with event ID/type, the source's raw label, status, affected entity/value-chain role, relevant times, evidence references and a stated impact path. Allow `OTHER` with the raw source label pending taxonomy review. | Keep the canonical CUO expansion and final event taxonomy open; do not infer event confirmation or company impact from a headline alone. |
| Valuation representation | Store each scenario and metric explicitly, including metric name, value/range, currency, unit, as-of date, forecast horizon, method, assumptions and evidence references. Keep enterprise value, equity value and per-share value as distinct metrics. | No unlabeled numeric range or midpoint is treated as a target price, recommendation or verified fact. |
| Schema evolution and replay | Treat `mb2.opportunity.v1` as the fixed current contract. Within v1, allow only additive optional fields that do not change existing meaning; use v2 for breaking changes. Keep the existing idempotency key and reject the same key with different content. | Set exact retention and replay durations only after legal, storage and operational requirements are settled. Preserve referenced evidence and revision history according to the approved retention policy. |
| Review authority | Record actor ID, configured role, timestamp, reason and evidence references for each lifecycle transition. Require a human review record before promotion to `WATCHLIST` or `ACTIVE_THESIS`, and before reopening a terminal thesis. | Deployment owners must define the authorized roles and separation-of-duties rules; an automated score cannot stand in for the required review. |

### Phase 1 exit review

The architecture owner can accept or revise each proposed default above. Phase 1 exits only after approval of these defaults together with the existing module ownership and payload contracts, signal semantics, versioning/error/idempotency policy, and treatment of the remaining open decisions.

A source-backed Phase 2 fundamentals adapter remains gated on an approved data source and usage terms, plus a representative export whose exact headers, units, reporting periods, consolidation basis and issuer identifiers can be verified. The synthetic CSV mapping run exercises column profiling only; it does not satisfy that evidence requirement.

No scoring thresholds, production source mapping, runtime module, GOW integration or broker/live-execution behavior is introduced by this revision.
---

## Revision 2.4 — Approved Phase 1 Contract Schemas

**Revision date:** 2026-12-10  
**Status:** The user approved the proposed Phase 1 defaults in Revision 2.3 and requested continuation. The reviewed contract baseline and proposed treatment of remaining open decisions are accepted for contract-schema work.

The following machine-readable JSON Schema artifacts were added under quant_ecosystem/contracts/mb2:

| Schema file | Contract |
|---|---|
| mb2_opportunity_v1.schema.json | mb2.opportunity.v1 research snapshot |
| mb2_evidence_ref_v1.schema.json | mb2.evidence-ref.v1 immutable evidence reference |
| gow_market_assessment_v1.schema.json | gow.market-assessment.v1 market-only assessment |
| gow_feedback_v1.schema.json | gow.feedback.v1 append-only monitoring feedback |

These files express structural validation rules for the approved Phase 1 contracts. They do not implement a runtime reader, writer, publisher, GOW exchange, evidence verifier, score engine or lifecycle transition service. Cross-record checks—such as verifying referenced evidence, resolving issuer/instrument mappings, enforcing freshness policy and requiring an authorized human review—remain runtime responsibilities.

Phase 1 contract review is recorded as approved. The source-backed Phase 2 fundamentals adapter remains gated on selection of an NSE data source and usage terms, and review of a representative export. The synthetic CSV continues to demonstrate column discovery only; it is not evidence for production source mappings.

No broker integration, order routing, GOW actionability change or LIVE execution behavior was added.
---

## Revision 2.5 — Source-Neutral Contract Validation

**Revision date:** 2026-12-10  
**Status:** Four approved contract schemas now have a source-neutral structural validator. The Screener source remains unapproved for production storage or processing pending clarification of usage rights.

### Contract validation

The package quant_ecosystem/contracts/mb2 exposes get_schema, validate_contract and assert_valid_contract for mb2.opportunity.v1, mb2.evidence-ref.v1, gow.market-assessment.v1 and gow.feedback.v1. The optional dependency is declared in requirements-contracts.txt. Validation checks JSON Schema shape and formats only; it does not resolve company or instrument IDs, verify evidence truth, apply a source-specific freshness policy, or authorize a lifecycle transition.

A focused synthetic smoke run compiled all four schemas, accepted one valid payload per schema, rejected an identity-unresolved evidence record, and rejected an ACTIVE_THESIS opportunity with no evidence references. No real financial values were used and no test fixture was added to the repository for that run.

### Screener source constraint

The [Screener export guide](https://support.screener.in/article/28-export-screen-results) says there is no Screener API, documents manual CSV export for importing screen results into scripts, and states that export is a Premium feature with up to 50 columns. The [Screener Terms of Service](https://www.screener.in/guides/terms/) currently state a personal, non-commercial, transitory-viewing license and restrictions on copying, modifying, transferring or mirroring site materials. The broad terms and the export guide do not establish whether retaining and processing a downloaded file in this QE3 workflow is permitted.

Accordingly, Screener remains a provisional source candidate, not an approved production data license. Do not add a network scraper/API client, commit a real export, publish source values, or treat an export as approved evidence based on the Premium CSV feature alone. A source-specific production adapter remains gated on usage-rights clarification and a representative export that can be reviewed within those rights. The existing synthetic CSV remains a mapping fixture only.

No broker connection, order routing, GOW market-actionability change, or LIVE execution behavior is introduced.
---

## Revision 2.6 — Required CSV Source Identity

**Revision date:** 2026-12-10  
**Status:** CSV staging now requires an explicit caller-supplied source_id.

read_screener_csv no longer defaults a file to screener.in. Every import must supply a non-empty source identifier, for example screener.in when the caller has verified that source label, or synthetic://mb2-fixture for the synthetic fixture. The identifier is provenance supplied by the caller; it does not verify the content, establish a license, or make the file eligible for evidence publication.

The mixed-alias synthetic mapping smoke run still passes with nine headers represented, three unverified mapping candidates and no publishable records. A signature check confirmed that source_id is required and keyword-only.

This change prevents silent source attribution. It does not resolve the usage-rights question in Revision 2.5 or authorize importing, retaining or publishing a real Screener export.
---

## Revision 2.7 — Read-Only Mapping Report CLI

**Revision date:** 2026-12-10  
**Status:** A local command reports content-based column discovery and unverified mapping candidates. It does not apply mappings or create evidence records.

Run from the repository root in PowerShell:

```powershell
python -m quant_ecosystem.adapters.screener_mapping_cli --csv .\docs\multibagger2\fixtures\mb2_synthetic_screener_export.csv --source-id "synthetic://mb2-fixture" --mapping-version "synthetic-review-1" --output .\mb2_mapping_report.json
```

The command requires both the CSV path and explicit source_id. The source ID is caller-supplied provenance; it does not verify source truth or usage rights. The JSON report includes exact headers, cell-content profiles, unresolved fields and candidate mapping metadata, but no raw cell values. Mapping candidates remain unverified, evidence_records_created is zero, automatic_mapping_applied is false and publishable is false. The output report is local and must not be committed when it contains details from a real export.

A smoke run against the synthetic fixture represented all nine columns, reported three unverified mapping candidates and emitted no raw cell values. This verifies the report path only; the fixture is not a real Screener source sample.

---

## Revision 2.8 — Multi-Row Content-Discovery Stress Run

**Revision date:** 2026-12-10  
**Status:** A four-row synthetic content-discovery run was executed locally and its summary reviewed. This is a mapping smoke run, not validation against a real Screener export.

The fixture `docs/multibagger2/fixtures/mb2_synthetic_screener_content_stress.csv` exercises alternate metric labels, unlabelled metadata columns, numeric-only values, and mixed cell content. The CLI report recorded:

| Result | Count |
|---|---:|
| Headers represented | 14 of 14 |
| Identified | 11 |
| Content type only | 2 |
| Content conflict / mixed review | 1 |
| Ambiguous | 0 |
| Unmapped | 0 |
| Needs metadata | 0 |

The `Unlabelled Basis`, `Unlabelled Metric` and `Unlabelled Period` columns were identified by their cell contents. Alternate metric labels such as `Turnover`, `Profit After Tax` and `Return on Net Worth` were identified. `Opaque Numeric` remained a numeric content type without a specific financial metric; numeric values alone do not establish whether a column is revenue, profit or another measure. `Mixed Metric Data` was flagged for review, and `Custom Memo` remained text content only.

The run used synthetic values, caller-supplied source ID `synthetic://mb2-content-stress` and mapping label `synthetic-review-2`. The report is discovery-only: it includes no raw cell values, applies no automatic mapping, creates no evidence records and is not publishable. These results demonstrate the intended classification behavior for this fixture only; they do not establish source rights, validate real issuer data or approve production mappings.



---

## Revision 2.9 — Human Mapping Review Template

**Revision date:** 2026-12-10  
**Status:** The discovery CLI now has optional human-review template output. A user-run synthetic smoke check completed successfully on 2026-12-10.

Run from the repository root to create the discovery report and a separate review scaffold:

```powershell
python -m quant_ecosystem.adapters.screener_mapping_cli --csv .\docs\multibagger2\fixtures\mb2_synthetic_screener_content_stress.csv --source-id "synthetic://mb2-content-stress" --mapping-version "synthetic-review-2" --output .\mb2_mapping_review_discovery.json --review-template-output .\mb2_mapping_review_template.json
```

The template carries every exact header, its redacted content profile, discovery reasons, unresolved metadata and any proposed mapping. Reviewer fields start blank and each decision starts as `PENDING`.

The user-run smoke check created and parsed the template with these results:

| Check | Result |
|---|---|
| Template type | `MB2_COLUMN_MAPPING_REVIEW` |
| Review status | `PENDING` |
| Columns | 14 |
| Non-pending review decisions | 0 |
| Raw values included | false |
| Runtime mapping | false |
| Evidence records created | 0 |
| Publishable | false |

This verifies template generation and its initial safety state for the synthetic fixture. The template contains no cell values and is not executable: editing it does not apply mappings, create evidence records or make data publishable. No runtime consumer or approval validator exists; edited decisions remain external until a separate, explicitly approved implementation defines those controls.

This source-neutral review scaffold does not change the production-source gate. Source usage rights and a representative export are still required before a source-specific adapter or production mapping can be considered.


---

## Revision 2.10 — Review Template Validation Only

**Revision date:** 2026-12-10  
**Status:** A local, validation-only CLI checks a human-edited mapping review template. Its draft-state smoke check completed on 2026-12-10 against the 14-column synthetic template.

Run from the repository root to validate the current template:

```powershell
python -m quant_ecosystem.adapters.screener_mapping_review_cli --template .\mb2_mapping_review_template.json --output .\mb2_mapping_review_validation.json
```

The validator checks the template type/version, unique column indexes and headers, allowed decisions, reviewer identity/time/rationale for final decisions, required metadata for approved/revised mappings, and the template's non-publishing safety flags. It reports schema validity, pending decision count and review completeness. Add `--require-complete` to return a non-zero exit code while any decision remains pending.

The draft-state smoke check reported:

| Check | Result |
|---|---|
| Schema valid | true |
| Review complete | false |
| Columns | 14 |
| Pending decisions | 14 |
| Runtime mapping applied | false |
| Evidence records created | 0 |
| Publishable | false |

This verifies validation of the untouched pending template. With `--require-complete`, the same 14-pending template returned exit code 1 as expected, refusing to report the review as complete.

A second synthetic copy marked all 14 columns `DEFER` with a synthetic-only reviewer identity and rationale. It reported `schema_valid=true`, `review_complete=true`, 14 deferred decisions, zero pending decisions, no runtime mapping, zero evidence records and `publishable=false`. This exercised the complete-state path without approving a mapping. The synthetic `APPROVE` path was also exercised on a copy: one `Turnover` proposal was approved with its explicit fixture metadata and thirteen other columns were deferred. It reported schema-valid and complete, with zero pending decisions, no runtime mapping, no evidence records and `publishable=false`. This was validator-only and did not approve a production mapping. A negative metadata check set the synthetic Sales Growth column to `APPROVE` while leaving `approved_consolidation_basis` unset. It reported `schema_valid=false`, `review_complete=false`, zero pending decisions, and the missing-basis error with exit code 1. This confirms the validator rejects the incomplete review; it does not establish the correct consolidation basis.

The synthetic `REVISE` path then completed with one revised proposal and thirteen deferred decisions. The report was schema-valid and complete, with zero pending decisions, no runtime mapping, zero evidence records and `publishable=false`. This checks the review-state path only; the synthetic decision does not approve production use.


Validation is structural and review-workflow only. It does not decide whether a mapping is factually correct, apply mappings to CSV rows, create evidence, verify sources or usage rights, or make a record publishable. The validator never rewrites the review template.
---

## Revision 2.11 — Filed Financial Assurance Metadata

**Revision date:** 2026-12-10  
**Status:** The MB2 evidence-reference schema now permits optional, typed assurance metadata for source-reported financial observations.

### Contract addition

`value.assurance` may carry:

| Field | Values | Meaning |
|---|---|---|
| `audit_status` | `AUDITED`, `UNAUDITED`, `NOT_APPLICABLE`, `UNKNOWN` | Audit status as stated by the filing. |
| `review_status` | `REVIEWED`, `NOT_REVIEWED`, `NOT_APPLICABLE`, `UNKNOWN` | Whether auditor review is stated by the source; review does not imply a full audit. |

The object and both fields are optional, so existing v1 records remain valid. For a filing that states results are unaudited and describes auditor review, preserve both facts separately. `verification_status` remains MB2's evidence-review state and must not be inferred from the source assurance labels.

### Source observation and boundary

An [official NSE Integrated Filing XBRL sample](https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_INDAS_213258_12112026231753_iXBRL_WEB.html) exposes issuer identifiers, currency, rounding unit, reporting period, standalone/consolidated basis and audited/unaudited status; its notes separately describe auditor review. This is one filing inspected for contract fit, not a representative source export or a validated production mapping.

The [NSE Data Sharing & Usage Policy](https://betanseapi.nseindia.com/static/market-data/nse-data-policy) describes agreement-controlled data use and includes corporate data in its scope. It does not by itself settle the permitted use of this public filing workflow. No automated collection, bulk retention, redistribution or source-specific adapter is authorized by this revision. Those remain gated on a representative export and confirmed usage terms.

This amendment adds no scoring logic, runtime publisher, broker behavior, GOW actionability or LIVE execution.
---

## Revision 2.12 — NSE Filing Profile and Mapping Rules

**Revision date:** 2026-12-10  
**Status:** Public NSE filing examples were compared with the MB2 evidence contract. The evidence schema now carries optional accounting-framework, review-type and opinion metadata; the reporting-period basis includes half-year periods.

### Public examples inspected

- [Ind AS quarterly filing](https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_INDAS_213258_12112026231753_iXBRL_WEB.html): quarterly and year-to-date periods, INR, Lakhs, standalone basis, unaudited status and auditor-review notes.
- [Consolidated annual filing](https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_NONINDAS_160406_22052026212016_iXBRL_WEB.html): audited consolidated figures, half-year and annual periods, and a non-Ind AS accounting presentation.
- [Consolidated quarterly filing](https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_INDAS_174605_15072026125017_iXBRL_WEB.html): unaudited consolidated reporting and related review/opinion disclosures.
- [Filed quarterly results and limited-review reports](https://nsearchives.nseindia.com/corporate/SIKKO_03112026140006_Outcome.pdf): standalone and consolidated statements with separate limited-review and unmodified-opinion notes.

These examples establish the range of filing context the mapper must preserve. They do not establish automated-use rights or represent a validated production dataset.

### Mapping rules

1. Create separate evidence observations by issuer, metric, reporting period and consolidation basis. Keep quarter, half-year/YTD and fiscal-year values distinct, even when they appear in one filing.
2. Preserve the source label and statement section with the raw value. Do not map by row position or label alone; repeated labels can appear in different statements or sections.
3. Preserve currency, unit, accounting-framework label and standalone/consolidated basis. If a normalized amount is produced, retain the raw amount and source unit alongside it.
4. Preserve audited/unaudited status, auditor-review status/type and opinion status separately from MB2 `verification_status`.
5. Treat blank or dash cells as missing/unknown; preserve explicit numeric zero as zero. Do not fill missing line items with zero.
6. Retain filing publication/retrieval times, reporting-period dates, source URI, artifact hash and mapping version. Record restatements or regroupings as new evidence that supersedes the prior observation.

The existing evidence schema supports these fields without requiring them on older v1 records. The half-year basis is additive; existing period values remain valid.

### Source-use boundary

NSE public filings remain the provisional source of record for reported company fundamentals. The [NSE Data Sharing & Usage Policy](https://betanseapi.nseindia.com/static/market-data/nse-data-policy) describes agreement-controlled handling and includes corporate data in scope; it does not settle automated use of the public filing pages for this workflow. No scraper, bulk retention, redistribution or production adapter is added. Those remain gated on confirmed usage terms and a representative permitted export.

---

## Revision 2.13 — Bounded V1 Scoring Source Recovery Check

**Revision date:** 2026-12-11  
**Status:** A bounded, repository-only check found no recoverable V1 scoring implementation in the identified MB2 source branches. This narrows the search result; it does not establish that no copy exists outside this repository.

### Search scope and evidence

- Inspected the tracked tree at `release/multibagger-source-stable` (head `12fb9be94902abb9d57fcd138033e93aa03f636f`) and `feature/multibagger-module-integration` (head `badf8c5d2696f31ab2777475df2242dcdfb64a02`). Both contain the same nine V1 CSV artifacts under `ELITE MULTIBAGGER AUTO-MODULE (v1.0)/multibagger_engine/data_files/`; neither contains Python scoring or ranking source under the V1 engine directory.
- The V1 engine directory history in this repository resolves to the initial addition commit, `badf8c5d2696f31ab2777475df2242dcdfb64a02` (2026-04-29). Its V1 additions are CSV data files. The accompanying V2 additions are the small data-loader and market-data prototype already inventoried above; they do not recover the V1 scoring formula.
- The repository also contains separately located QE3 score/rank modules. Their presence, without source history tying them to the V1 engine, is not evidence of the original V1 scoring logic and does not resolve this recovery question.

### Phase 0 conclusion

Within the inspected repository branches and V1 path history, the original V1 scoring source remains unrecovered. Historical score and signal outputs therefore remain observations, not a recoverable scoring specification. If no additional archive or repository location is identified, any future scoring engine must be rebuilt as an independent, source-backed MB2 capability with its assumptions documented; it must not be represented as a reconstruction of the unseen V1 formula.

**Scope limit:** This check did not inspect other repositories, local archives outside the documented recovered directories, personal storage or backups. A newly identified location can be checked separately.


---

## Revision 2.14 — NSE Public Filing Use Boundary

**Revision date:** 2026-12-11  
**Status:** Current official NSE materials were reviewed to refine the source-use gate. They do not establish permission for persistent MB2 ingestion or automated collection of public filing pages.

### Official source evidence

- NSE's [Terms of Use](https://www.nseindia.in/static/nse-terms-of-use) restrict copying, storing and reproducing website content and prohibit systematic or automated collection on or in relation to the site, including scraping, data mining, extraction and harvesting. The Terms mention an exception for content available for download in their aggregation clause; they do not specifically settle MB2's intended persistent storage, transformation or internal research use.
- NSE's [Data Sharing & Usage Policy](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/NSE_Data_Sharing&Usage_Policy.pdf) governs Market Data products shared with subscribers and defines corporate data transmitted by NSE or NSE Data within that scope. Subscriber agreements capture intended use and handling, and redistribution is subject to those agreements. This policy does not, by itself, decide the treatment of every public filing page.
- NSE lists a [Paid Corporate Data product](https://www.nseindia.in/static/market-data/corporate-data-subscription) covering company fundamentals, corporate announcements and shareholding data. Its [Financial Results portal](https://www.nseindia.in/companies-listing/corporate-filings-financial-results) exposes CSV download and XBRL-to-Excel functions. The availability of those functions alone does not establish the rights MB2 needs for a persistent research dataset.

### Engineering boundary

For MB2, public filings may inform field names and schema design. Do not scrape, bulk-download, persist a corpus of filing values or redistribute NSE site content. Keep synthetic fixtures synthetic. The current local CSV staging tools do not fetch NSE pages and are not an authorization to ingest NSE content.

Before building an NSE source-specific adapter or retaining filing values, obtain written permission or applicable source terms that cover the intended access method, storage, transformation and use. This is an engineering gate based on the published terms, not a legal determination. Until then, NSE source-use status remains unresolved and no production NSE importer is authorized.
