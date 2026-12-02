# Independent Review

Review policy is independent of interactive/unattended supervision. Evaluate risk at
classification, plan sealing, scope change and delivery/integration boundaries.

- on_demand: review when requested, plus mandatory high-risk override.
- risk_based: review material risk, uncertain evidence or mandatory triggers.
- always: review every plan and delivery boundary.
- All policies: security/permissions, destructive/irreversible changes, migrations/data
  loss, external/production effects and consequential compatibility/API changes require
  independent review. Unknown material risk is unresolved, never assumed low-risk.

High-risk plans require review before execution; delivered changes require review of
the actual integrated state before acceptance. Review is additional to required user
approval and cannot grant permission. Interactive cannot waive a mandatory review;
unattended cannot waive an approval.

Use a separate read-only reviewer context with references/review-package.md (including
`role_module: roles/reviewer.md`), contract, diff/plan, source-backed validation,
repository fingerprint, prior findings and risks. Do not pass implementer private
reasoning or ask the reviewer to repair. Review checks scope, criteria, reproducibility,
skipped checks, dirty/generated state, dependencies, rollback and consequential risks,
and audits both plans and diffs for over-defensiveness (redundant internal guards,
silent fallback catches, speculative shims) and over-engineering (single-use
abstractions, pass-through wrappers, unrequested scaffolding). A plan review checks
executable units, minimal direct scope and assumptions without requiring a whole-project
master plan.

Return PASS, REVISE or BLOCK. Every REVISE/BLOCK finding includes finding_id, severity,
criterion_or_source, evidence and required_change. Proven over-defensiveness or
over-engineering requires REVISE with a deletion/inlining `required_change`, even when
functional checks pass. PASS requires sufficient current evidence and a lean
implementation, not plausibility. REVISE -> bounded authorized repair and fresh
validation, then review within counters. BLOCK or exhausted budget stops affected work.
If required review is unavailable, report BLOCKED; never silently approve or replace the
reviewer.
