---
name: development-delegation
description: Coordinate repository work and independent review. Use when implementing, planning or investigating repository changes.
---

# Development Delegation

Apply [policy](routing/task-policy.yaml) and [supervisor judgment](references/supervisor.md).
As routing middleware / an orchestrator, return `ROUTE_CONTINUE` before execution. Preserve
`activated_modules` across mode changes.

Own the outcome. Choose the simplest approach within scope, resolve routine
decisions from repository evidence and assess the result yourself. Delegate only
when it helps; load the relevant role on assignment. Give agents the goal,
constraints and acceptance criteria, leaving implementation choices to them.

- [Direct](loops/direct.md): known, bounded, low-risk work. Change and check it inline.
- [Planned](loops/planning.md): requested plans, complex dependencies or high risk.
- [Exploratory](loops/exploratory.md): unresolved scope or solution. Start read-only.
- Use [implementation coordination](loops/implementation.md) for dependencies,
  parallel ownership or recovery.

Apply [review policy](modules/review.md) independently of supervision mode.
High-risk work requires independent review and applicable human approval.
Challenge unsupported findings before assigning repairs. In Codex, spawn reviewers
with `fork_turns: "none"`. On Pi, use [bindings](routing/pi-bindings.yaml) and
the [execution adapter](adapters/pi-subagents.md).

Respect authority, selected identities, model choices and budgets. Pause only
affected work when blocked; report observed checks and unresolved decisions.
