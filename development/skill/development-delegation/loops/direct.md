# Direct Execution

Known, bounded, low-risk work in the same context uses a lightweight fast path:
confirm the requested scope and a concrete completion check, make the smallest direct
in-place change (following roles/implementer.md anti-overdefense/anti-overengineering
rules), and report the checks actually run. No formal brief, persistent task record,
baseline fingerprint, budget ledger, master plan or extra role is required.

Inspect only missing relevant evidence. Quick implementer self-checks need no second
executor and are not independent review. Apply the supervisor lean-design gate against
the canonical `roles/implementer.md` rules, and apply modules/review.md only when its
policy requires independent review. Accept only evidence for the current changed state;
report unavailable checks rather than claiming success.

For a handoff, provide a concise bounded assignment using
references/implementation-brief.md as an optional field guide. Load
loops/implementation.md for dependencies, parallel work or recovery. Parallel writers
still require isolated workspaces and disjoint ownership; serial inline work does not
need a DAG. Repeated failed repairs use the policy retry ceiling, not unlimited retries.

New uncertainty -> Exploratory; complex dependencies or material risk -> Planned.
Pause only the affected action when authority or scope is unresolved. Carry existing
limits and evidence forward when escalating; never reset consumed budgets.
