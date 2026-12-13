---
name: global-skill-router
description: Select relevant skills. Use when working on repositories, Photoshop documents, Office VBA, Android builds or evidence-based investigations.
---

# Global Skill Router

## Contract

Resolve paths from `router_root`, the directory of this loaded `SKILL.md`.
Read `router_root/_platform/routes/index.yaml` (schema v4). Stop and report
missing, malformed or unsupported data. Never probe alternate roots or scan
`library/` or `adapters/` for substitutes.

## Selection

1. Match active `global_routes` first, highest `routing_priority` first.
2. If none remain applicable, use task, repository and environment evidence
   to select at most one scenario. Read only its registered shard and apply
   the same priority rule. Skip this step if no scenario fits.
3. Report `ROUTE_AMBIGUOUS` for unresolved scenario choices or tied matches
   before loading either candidate. Never break ties by name. If nothing
   matched in either scope, report `ROUTE_NO_MATCH` and proceed without a module.

## Activation

For each match, read its `skill_path` and mark it in `activated_modules` before
initialization; initialize each module at most once. Preserve the route,
scenario and activated set across delegation and replanning. Resume paused
initialization before selecting another match.

Pass `router_root` and the route's `adapters` mapping unchanged. The module
selects and validates adapters. Keep its contract active for relevant work,
including work assigned to others.

Check the initialization result against `routing_outcome`:

- `continue` returns `ROUTE_CONTINUE`: consider remaining applicable modules.
- `terminal` returns `ROUTE_TERMINAL`: stop discovery immediately, not execution.

Stop and report a missing or inconsistent result. When candidates run out,
proceed with the contracts already loaded.
