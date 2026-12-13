# Independent Review

Review policy is independent of interactive/unattended supervision. Evaluate risk at
classification, plan sealing, scope change and delivery/integration boundaries.
An obvious lean-design violation already identified by the supervisor is rejected
directly and is not, by itself, a review trigger. When review is otherwise selected, the
reviewer still audits the plan or diff under `roles/reviewer.md`.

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

Use a separate read-only context with references/review-package.md. Apply
roles/reviewer.md to the plan or integrated changes. Check that assertions
exercise the real contract and mocks do not hide failures.

The supervisor assesses findings under references/supervisor.md. Only confirmed
REVISE findings go to repair, followed by fresh validation and review. BLOCK,
unavailable required review or exhausted budget stops the affected work.
