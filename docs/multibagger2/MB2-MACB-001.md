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
