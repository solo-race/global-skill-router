# Coordinated implementation

Keep a single assignment simple (references/implementation-brief.md).
For dependent units, use stable IDs and resolve missing or cyclic dependencies
before dispatch. Choose ready work within concurrency and assignment limits.
Prerequisites must be accepted on the integration baseline.

## Parallel work

Readers may share a stable snapshot. Concurrent writers need authorized isolated
workspaces and disjoint ownership, including generated files, caches, databases
and services. Serialize when isolation or ownership is uncertain. Keep production
and test writes separate; test executors report failures without repairing them.

## Acceptance and recovery

Use modules/integration.md when combining outputs. Accept each unit on current
integrated evidence, lean design and any required review. Check phase exit
criteria only after all units are accepted.

A failure blocks dependants, not unrelated work. Return confirmed defects to
the owner within retry limits. For confirmed REVISE, revalidate the repair and
obtain fresh review. Revisit the plan if scope or architecture changes.
