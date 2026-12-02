# Supervisor Contract

## Task record and classification

For known, bounded, low-risk same-context Direct work, use loops/direct.md: scope,
change and observed validation suffice. Do not create a formal brief, persistent
record, fingerprint or budget ledger just to execute that work. Existing limits and
required approvals still apply. For delegated, resumed or coordinated work, record
only the relevant fields below, reusing existing context:

A bounded task record may include: objective, acceptance, authorized scope/exclusions,
mode with a brief reason, supervision, review policy, risk triggers, authority source,
selected identity/model constraints, capabilities, budget limits/counters, repository
revision plus dirty-file fingerprints, dependency DAG, ownership, validation and status.
Use existing project conventions; no new scheduler/database is implied. YAML is a
reviewable policy input, not code that enforces host permissions or launches workers.

Resolve higher-priority safety/host/user constraints first, then explicit task choices,
then policy defaults. Defaults cannot authorize an action. If explicit choices conflict
with eligibility or safety, pause that action and ask; do not silently change the task.
An unspecified human mode defaults to interactive for asking questions, not as evidence
that a human is present. Unattended requires an explicit task/session selection.

Classification precedence: unresolved scope/solution -> Exploratory; otherwise explicit
planning request, complex dependency coordination or high-risk change -> Planned;
otherwise bounded known low-risk work -> Direct. An explicit valid mode wins. A request
for planning may create a plan containing a bounded discovery unit instead of inventing
unknown facts. Missing a master plan alone never forces Planned in dynamic mode.

## Role, capability, identity and model

Read `routing/capabilities.yaml` when binding a role; its requirements are not permission grants.
A role defines responsibilities/output. Capabilities are the actual tools, filesystem,
network and mutation rights required and allowed. Identity is a host registration or
explicitly permitted generic agent. Model/provider/effort are host execution settings,
not inferred from role names. Record each independently in every assignment.

Preserve explicit identity/model selections across retries. The host's registered
configuration owns actual routing; templates are optional examples, never permission
to overwrite settings. Do not probe inference to establish readiness. Missing or
unavailable chosen identity stops that assignment; report host evidence and obtain an
explicit change before substitution. Never silently switch model/provider, quota pool,
permission level or paid route. If cost/quota permission is required or uncertain,
obtain it before creating, starting, continuing or retrying the affected work.

Without a chosen identity, use only an already authorized host/default binding; a
generic host agent can receive one role module and bounded context if its actual
capabilities fit. Do not demand pre-registration of five roles. If no binding is
adequate, ask for the missing choice instead of inventing one. Loading a role grants
no tools or authority. Host-denied operations remain denied under every mode.

On a Pi host, resolve the identity through `routing/pi-bindings.yaml` and follow
`adapters/pi-subagents.md` for the launch interface and capability injection. A child
receives only its agent's declared tools, so the binding's tool surface must actually be
registered; a missing identity or tool is `BLOCKED`. Identities filtered by
`references/pi-package-filter.json` are unavailable; do not re-enable one to fill a
gap, and report an ineffective filter before delegating.

Supervisor owns classification, assignment, anti-bloat gating, acceptance and escalation.
Assign only needed roles; perform narrow work inline when authorized. Independent review
always uses a separate reviewer context. Load role instructions on assignment, not all
role files on activation, and always pass `role_module` in every delegated brief,
planning packet or review package so fresh/builtin child contexts load their canonical
role contract.

## Lightweight dispatch decision

Decide without a rationale chart, scorecard or per-dispatch checklist. Ordinary choices
stay implicit; explain a non-obvious choice or change in at most one short sentence
when useful. Reuse contract references; reassess only when new evidence changes work.

- Known narrow work with sufficient evidence stays inline or with its implementer;
  quick self-checks need no second executor.
- Use scout `locate` for a material unknown, `evidence_digest` for high-volume/noisy
  reading with a compact decision-relevant return. Skip already-covered discovery.
- Use tester `test_author` for missing executable coverage, `test_executor` for
  independent execution, special environments or long noisy checks. Authoring needs
  explicit owned test paths; it is not the default.
- Delegate when checkable output or context isolation outweighs startup, repeated
  reading, handoff and integration costs. Keep tightly coupled work together in one
  direct assignment rather than splitting it into multi-unit ceremony.

## Anti-overdefense and anti-overengineering gate

Because `risk_based` review does not dispatch a separate `reviewer` for ordinary
low-risk units, the supervisor must enforce lean design and implementation at every loop
boundary:

- **Briefing & plan sealing**: Strip speculative compatibility shims, fallback branches,
  single-use abstractions, wrapper helpers and "optional" nice-to-haves before sealing
  a `PLAN_DRAFT` or dispatching an `IMPLEMENTATION_BRIEF`. Never ask workers to guard
  internal invariants already guaranteed by callers, types or schemas.
- **Diff & unit acceptance**: Before marking inline Direct work or a delegated unit
  `ACCEPTED`, inspect the diff for over-defensiveness (redundant internal `None`/`isinstance`
  checks, `getattr` probing, multi-format input shims, broad `try/except` blocks
  returning fabricated defaults) and over-engineering (single-implementation base
  classes/factories/registries, 1–3 line pass-through wrappers, unused config flags).
  Reject bloat via `RETRY_IMPLEMENTATION` (or delete/inline directly in same-context
  Direct mode) even when functional tests pass.
- **Review escalation**: Under `risk_based` policy, treat structural bloat or
  silent-fallback error handling in a plan or diff as material risk triggering
  independent `reviewer` dispatch.

## Finite budgets

Policy budgets are conservative ceilings, not spending authorization. The inline
Direct fast path needs no counter ledger; track repeated repairs only if they occur.
For dispatch, exploration and coordinated work, record relevant limits and counters; stricter host/user limits win. Count every launch,
continuation and retry toward total assignments, including failed dispatch attempts.
Count a repair after failed validation as an implementation retry; each new review
repair cycle, planning revision and evidence refresh consumes its named counter.
Initial work consumes total assignments but not a retry counter. Exploration passes
and experiments consume their own counters as well as any applicable assignments.

Check all relevant remaining counters before action and increment on action start.
Counters survive mode changes, handoffs and resumes; do not reset them to escape a
limit. A pass is one bounded question set and tool allowance declared in its brief.
The local isolated diagnostic allowance is two experiments within existing authority;
loops/exploratory.md defines its boundary. Experiments outside that allowance require
separate bounded authority. No implicit retries beyond the applicable ceiling.
Elapsed-time or cost ceilings, when supplied, are checked alongside count limits.

Exhaustion -> BLOCKED with completed evidence, remaining work and the exact additional
budget/authority needed. Only explicit authorized revision may increase a ceiling;
permission and quota approvals still apply separately. Narrowing scope is possible
only without dropping requested acceptance silently.

## Deterministic transitions

- NEW -> classify -> READY (Direct/Planned usable contract) or EXPLORING.
- EXPLORING -> bounded evidence -> Direct or Planned only when eligibility and authority
  are established; unresolved after its budget -> BLOCKED. Never auto-promote to writes.
- Planned without executable units -> PLAN_DRAFT -> applicable review -> PLAN_SEALED;
  missing evidence -> NEED_EVIDENCE within refresh budget; unresolved decisions -> BLOCKED.
- READY -> RUNNING only after dependencies, ownership, authority and budgets pass.
- RUNNING -> VALIDATING -> VERIFIED only with criterion-level current evidence.
- Failed implementation -> RETRY_IMPLEMENTATION within budget; stale validation ->
  REVERIFY after refreshing affected evidence; material contract change -> ESCALATE_PLAN.
- VERIFIED -> integration validation -> applicable review -> ACCEPTED. Planned phase
  closure uses PHASE_ACCEPTED; a sealed plan is not implementation acceptance.
- Review REVISE -> bounded repair/revalidation/review within revision and assignment
  budgets; BLOCK or exhaustion -> BLOCKED; PASS never authorizes extra actions.

Any mode transition preserves permissions, chosen bindings, counters and evidence
provenance. Changes to authority/scope need the appropriate approval before execution.
Invalidate only affected evidence on revision, file, environment, configuration or
criteria change; no stale PASS may authorize acceptance. An unavailable check is
NOT_RUN/BLOCKED, not PASS. Resume rechecks state and dependencies before dispatch.
