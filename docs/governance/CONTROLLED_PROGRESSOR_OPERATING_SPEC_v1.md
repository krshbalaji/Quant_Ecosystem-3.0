# Controlled Progressor (CP) — Operating Specification
**Version:** 1.0  
**Status:** Implementation baseline — specification only; runtime not yet implemented  
**Date:** 2026-12-19  
**Repository:** `krshbalaji/Quant_Ecosystem-3.0`  
**Branch:** `cp/operational-governance-foundation`

## 1. Mission

CP is the independent development-governance and progress-control layer for the QE3 delivery programme. It protects the approved mission, detects delivery drift, preserves verified checkpoints, reports evidence-backed status, and routes corrective work to the appropriate specialist workflow.

CP is not a trading engine, research engine, GOW lifecycle controller, or MB2 research orchestrator. It does not replace human authority.

## 2. Delivery sequence governed by CP

1. Complete and validate GOW independently.
2. Complete and validate MB2 independently, evolving the existing engine in place.
3. Integrate the shared Research Lab capabilities.
4. Complete QE3 integration after the preceding delivery gates.
5. Maintain the interim GOW + MB2 operating arrangement in Mode C until QE3 integration is accepted.

The adopted QE3 architecture charter and existing mission checkpoints remain authoritative where present. This specification does not silently supersede them.

## 3. Core control model

The CP lifecycle is:

`APPROVED_MISSION → BASELINE_CAPTURED → MONITORING → DEVIATION_DETECTED → IMPACT_ASSESSED → CORRECTIVE_ROUTE_PROPOSED → AUTHORIZATION (when required) → CORRECTION_VERIFIED → CHECKPOINT_RECONCILED`

A mission contains:
- Stable mission ID and one active mission per governed workstream.
- Approved objective, scope, non-goals and acceptance criteria.
- Roadmap and dependency versions.
- Canonical repository/worktree identity and protected refs.
- Last verified checkpoint and evidence references.
- Current state, owner workflow, risk classification and next review trigger.

## 4. Versioned evidence and scheduled reports

Every report is an append-only, versioned snapshot. Never overwrite an earlier report.

Required report fields:
- Report ID, sequence/version, generated timestamp and reporting window.
- Mission ID, approved baseline version and checkpoint ID.
- Repository, branch, commit SHA and observed working-tree identity when available.
- Evidence references, source timestamps and freshness.
- Planned versus actual milestone state.
- Test/validation results and their exact scope.
- Dependencies, blockers, deviations, severity and impact.
- Corrective route, approval state and recovery verification.

Report families:
- Session start/end and checkpoint report.
- Roadmap alignment report.
- Repository and preservation-integrity report.
- Milestone acceptance report.
- Dependency and blocker report.
- Deviation incident report.
- Recovery and reconciliation report.
- CP service-health and alert-delivery report.

## 5. Deviation detection and alerting

Use both scheduled polling and event-triggered checks. The event path should detect relevant repository, CI, milestone and checkpoint changes without waiting for the next scheduled report.

Severity:
- **Critical:** protected-branch/repository identity mismatch, destructive or unauthorized change, checkpoint integrity loss, prohibited execution activity, or monitoring integrity failure.
- **High:** failed acceptance gate, broken critical dependency, unauthorized scope/sequence change, missing critical evidence, repeated monitor failure.
- **Medium:** milestone slippage, unexpected non-critical change, stale evidence or emerging blocker.
- **Low/advisory:** documentation drift and non-blocking improvement.

Alerts must be deduplicated by incident identity and include observed-versus-expected state, first-known evidence timestamp, detection timestamp, location, impact, report version, recommended next action and acknowledgement/closure state.

Acknowledgement is not resolution. Close an incident only after verification evidence is recorded.

## 6. Adaptive monitoring schedule

Monitoring cadence is risk-driven and bounded by policy:
- Stable: normal scheduled cadence.
- Active implementation or approaching milestone: increased cadence.
- Deviation: immediate check plus accelerated follow-up.
- Critical unresolved incident: frequent checks and escalation.
- Recovery: verify each corrective milestone.
- Stable after recovery: gradually return to normal cadence.

Every cadence change must record old/new interval, reason, actor, timestamp and governing policy. A monitor must not silently disable itself or defer a critical check indefinitely. A separate watchdog should detect missed runs where the platform supports it.

## 7. Corrective routing and human authority

CP may classify, prepare and route corrective work to the correct specialist workflow. It must not recursively dispatch itself or create uncontrolled agent loops.

Require explicit human authorization before:
- Changing approved mission scope, roadmap order or acceptance criteria.
- Modifying protected branches or merging to the primary branch.
- Destructive, irreversible or externally consequential actions.
- Broker/exchange connectivity, order submission or LIVE execution.
- Activating GOW or changing trading authority modes.

Routine, reversible, branch-isolated implementation may proceed under an explicitly approved work package and repository guardrails. Every dispatch needs an idempotency key, bounded retries/backoff, timeout, audit event and failure route.

## 8. Recovery and return-to-track

Recovery is not a blind reset or rollback. CP must:
1. Identify the last verified checkpoint.
2. Identify the earliest available evidence of deviation (do not claim an exact origin if evidence is insufficient).
3. Determine affected work and downstream dependencies.
4. Separate valid subsequent work from invalid or out-of-scope work.
5. Propose the smallest safe corrective route.
6. Obtain required approval.
7. Verify the original baseline or a formally approved revised baseline.
8. Publish a recovery report and new checkpoint.

Maintain both the original approved baseline and the current approved baseline. Never erase history when a roadmap revision is approved.

## 9. Git and repository safety

- Work on a dedicated, non-protected development branch.
- Verify repository, branch and base SHA before every implementation sequence.
- Preserve tracked modifications and untracked user work; do not assume remote Git contains local-only files.
- Review untracked files individually; do not blindly stage all files.
- Never use destructive cleanup/reset/stash/force operations to resolve ambiguity.
- Commit only coherent, reviewed, verified milestones.
- Compare complete branch diffs before pull request creation.
- Do not merge into the primary branch until required CI, regression and review gates pass.
- Record every commit SHA and associated report/checkpoint.

## 10. Runtime architecture

Target components:
1. Mission registry and approved-baseline store.
2. Evidence collectors/adapters (GitHub, CI, repository-local checks and approved project telemetry).
3. Append-only report and incident store.
4. Scheduled monitor and event receiver.
5. Deviation classifier and dependency-impact evaluator.
6. Alert dispatcher and escalation/watchdog.
7. Corrective-work router with idempotency and policy gates.
8. Checkpoint/reconciliation service.
9. Operator dashboard and audit export.

Prefer existing project infrastructure and free/native GitHub capabilities. Do not introduce recurring paid infrastructure as a prerequisite without a separate cost/benefit approval. Secrets must remain in supported secret stores and never be committed.

## 11. Acceptance gates before CP is called production-ready

- Persistent mission and baseline survive process restart.
- Scheduled reports are append-only, versioned and comparable.
- Event-triggered and scheduled detection both work.
- Critical/high/medium/low alerts are correctly classified, deduplicated and delivered.
- Missed monitor runs and failed alert delivery are detected.
- Adaptive cadence is bounded, auditable and tested.
- Corrective routing is idempotent, non-recursive and approval-aware.
- Acknowledgement cannot falsely close an incident.
- Recovery preserves valid work and proves alignment against an approved baseline.
- Cross-session and cross-machine checkpoint reconciliation works.
- Adversarial tests cover wrong repository/branch, scope drift, missing evidence, failing tests, interrupted execution, duplicate dispatch, stale reports, alert outage and recovery.
- No broker order, GOW activation or LIVE execution path is available to CP.

## 12. Current implementation status

This document is the versioned specification baseline only. It does not claim that a CP runtime, scheduler, alert dispatcher, persistent store or corrective router already exists.

The next implementation step is a focused source inventory of this repository's existing cognitive-control, monitoring, scheduler, research-orchestration and test components, followed by an implementation map that reuses canonical components and avoids duplicate controllers.

The Home LT MB2 worktree previously recorded as branch `mb2-b0-integration` at HEAD `318b113e54ad3aad58a8e7731001521f83967e2e` contains local tracked modifications and untracked files. Its current state must be reverified and reconciled before treating this remote branch as containing that work.
