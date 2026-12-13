# Integration

An authorized supervisor or implementer can combine outputs in dependency
order. Check each diff against its base, scope and ownership. Preserve unrelated
dirty work. Pause affected units on conflicts, stale bases, failed or partial
outputs, missing prerequisites or undeclared shared writes.

Identify the combined revision and dirty changes. Run the relevant checks
there; isolated passes are insufficient. If a check needs an unfinished
successor, correct the unit boundaries rather than waiving the check.
Failures invalidate affected acceptance and downstream evidence.

Report integrated changes, check results and unresolved risks. Use only
approved rollback procedures for owned changes. If recovery fails or risks
unrelated work, stop and report the current state.
