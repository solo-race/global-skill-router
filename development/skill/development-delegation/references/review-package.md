# Review Package

Use at policy-selected plan/delivery boundaries under either supervision mode. High-risk review is mandatory. Keep the package bounded and independent of worker reasoning history.

```text
REVIEW_PACKAGE

review_type: IMPLEMENTATION | PLAN
role_module: roles/reviewer.md
subject: <direct unit, integration boundary or scoped phase/plan identifier>
supervision: interactive | unattended
review_policy: on_demand | risk_based | always
review_trigger: <request, policy or mandatory risk trigger>
status: READY_FOR_REVIEW

contract_or_plan:
- <path/reference> -> <active acceptance/exit criteria>

changes_or_plan_delta:
- <path/unit/section> -> <what changed and why>

evidence:
- <criterion> -> <source/command/artifact> -> <PASS/FAIL/NOT_RUN or observed fact>

scope_integrity:
- unexpected_changes: none | <list>
- approved_scope_changes: none | <reference>

repo_state:
- head: <commit/ref>
- working_tree: <clean/dirty/unknown; fingerprint of tested integrated tree>
- environment: <validation environment and relevant config fingerprint>
- freshness: <whether all evidence matches current scope and state>

prior_findings:
- <none or finding id -> disposition/evidence>

material_risks:
- <none or explicit risk/decision>

review_questions:
- are all criteria directly evidenced within scope, with no unrequested scaffolding?
- does the diff or plan add over-defensive internal checks (redundant None/isinstance guards, getattr probing, multi-format shims) or broad catches/silent fallbacks that hide bugs?
- does the diff or plan introduce over-engineering (single-use abstractions/factories/registries, 1-3 line pass-through wrappers, speculative config flags) that should be deleted or inlined?
- do integration and unit checks exercise real contracts and failure paths rather than isolated mocks?
- are material external boundary risks or authority decisions exposed without inventing hypothetical ones?

return:
- PASS | REVISE | BLOCK
```

Review test adequacy as well as results: do assertions exercise the claimed contract,
and do mocks hide the failure path? Test-author conclusions need source-backed evidence
and do not substitute for independent review. The reviewer does not author repairs.
For `REVISE`/`BLOCK`, use the finding schema defined in `modules/review.md`.
