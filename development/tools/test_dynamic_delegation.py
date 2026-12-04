#!/usr/bin/env python3
"""Executable checks for the dynamic-delegation *instruction* contract.

The small evaluators below interpret its declarative tables in tests only. They
are neither a host scheduler nor proof that an LLM/host enforces those tables.
Deployment checks exercise the real payload builder in a disposable directory.
"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1] / "skill" / "development-delegation"
SPEC = importlib.util.spec_from_file_location(
    "dynamic_delegation_deploy", Path(__file__).with_name("deploy_skills.py")
)
deploy = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(deploy)


def _load(name):
    return yaml.safe_load((ROOT / "routing" / name).read_text(encoding="utf-8"))


def _bindings():
    return _load("pi-bindings.yaml")


def _filter_spec():
    return json.loads((ROOT / "references" / "pi-package-filter.json").read_text(encoding="utf-8"))


def _check_local_links(root):
    """Resolve actual links, including private deployed MODULE.md entrypoints."""
    checked = 0
    for document in root.rglob("*.md"):
        for target in re.findall(r"\[[^\]]*\]\(([^\s)]+)\)", document.read_text(encoding="utf-8")):
            url = urlsplit(target)
            if url.scheme or url.netloc or not url.path:
                continue
            path = (document.parent / unquote(url.path)).resolve()
            assert path.is_relative_to(root.resolve()), (document, target)
            assert path.is_file(), (document, target)
            checked += 1
    assert checked > 10, "Expected navigable, on-demand role and workflow modules"


def test_source_links_are_self_contained():
    _check_local_links(ROOT)


def test_deployed_dynamic_contract_is_complete_and_private(tmp_path):
    payload = deploy.build_payload(deploy.DEFAULT_MANIFEST, tmp_path / "staging")
    deployed = payload["payload_root"] / "library" / ROOT.name
    assert (deployed / "MODULE.md").read_bytes() == (ROOT / "SKILL.md").read_bytes()
    assert not list(deployed.rglob("SKILL.md"))
    assert not (deployed / "agents" / "openai.yaml").exists()
    for directory in ("adapters", "routing", "roles", "loops", "modules", "references", "scripts"):
        sources = list((ROOT / directory).rglob("*"))
        assert sources, directory
        for source in sources:
            if (
                source.is_file()
                and "__pycache__" not in source.parts
                and source.suffix not in {".pyc", ".pyo"}
            ):
                assert (deployed / source.relative_to(ROOT)).read_bytes() == source.read_bytes()
    # Role profiles and their owner-selected runtime bindings travel unchanged;
    # only the top-level discovery metadata is omitted from a private module.
    for profile in (ROOT / "agents").glob("*.toml"):
        assert (deployed / "agents" / profile.name).read_bytes() == profile.read_bytes()
    _check_local_links(deployed)
    result = deploy.apply_payload(tmp_path / "installed", payload)
    assert result["ok"]
    assert deploy.verify_target(tmp_path / "installed")["ok"]


@pytest.fixture
def policy():
    return _load("task-policy.yaml")


@pytest.fixture
def capabilities():
    return _load("capabilities.yaml")


def _classify(policy, *, unresolved=False, planning=False, complex_dag=False,
              high_risk=False, bounded=True, explicit=None):
    """Test-only interpretation of eligibility predicates and documented precedence."""
    predicates = {
        "unresolved_scope_or_solution": unresolved,
        "explicit_plan_or_complex_dependencies_or_high_risk": planning or complex_dag or high_risk,
        "bounded_known_low_risk": bounded and not unresolved and not high_risk,
    }
    if explicit:
        if explicit not in policy["modes"] or not predicates[policy["modes"][explicit]["eligibility"]]:
            return "BLOCKED"
        return explicit
    for predicate in policy["selection"]["precedence"]:
        if predicate == "explicit_valid_choice":
            continue
        if predicates[predicate]:
            return policy["selection"][predicate]
    return policy["selection"]["otherwise"].upper()


def _review_required(policy, review_policy, *, supervision, high_risk=False,
                     requested=False, material_risk=False, uncertain_evidence=False):
    assert supervision in policy["supervision"]
    if high_risk and policy["review"]["mandatory_high_risk"]:
        return True
    interpretation = {
        "explicit_request_or_mandatory_override": requested,
        "material_risk_or_uncertain_evidence_or_mandatory_override": requested or material_risk or uncertain_evidence,
        "every_plan_and_delivery_boundary": True,
    }
    return interpretation[policy["review"]["policies"][review_policy]]


def _budget_allows(policy, counters, *actions):
    return all(counters.get(name, 0) < policy["budgets"][name] for name in actions)


def _identity(capabilities, selected, available, authorized_default=None):
    rules = capabilities["identity_selection"]
    if selected:
        if selected in available:
            return selected
        if rules["preserve_explicit_choices"] and not rules["silent_model_or_quota_substitution"]:
            return "BLOCKED"
    if rules["generic_host_agent_allowed_when_authorized"] and authorized_default in available:
        return authorized_default
    return "BLOCKED"


@pytest.mark.parametrize("facts, expected", [
    ({}, "direct"),
    ({"planning": True}, "planned"),
    ({"complex_dag": True}, "planned"),
    ({"high_risk": True}, "planned"),
    ({"unresolved": True}, "exploratory"),
    ({"unresolved": True, "high_risk": True}, "exploratory"),
    ({"unresolved": True, "planning": True}, "exploratory"),
    ({"bounded": False}, "BLOCKED"),
    ({"explicit": "direct", "high_risk": True}, "BLOCKED"),
    ({"explicit": "unknown"}, "BLOCKED"),
    ({"explicit": "planned", "planning": True}, "planned"),
])
def test_dynamic_classification_contract(policy, facts, expected):
    assert _classify(policy, **facts) == expected


def test_no_master_plan_or_legacy_ceremony_for_dynamic_direct(policy):
    assert "compatibility" not in policy["defaults"]
    assert "compatibility" not in policy
    assert policy["defaults"]["mode"] == "auto"
    assert not policy["modes"]["direct"]["master_plan_required"]
    fast = policy["modes"]["direct"]["inline_fast_path"]
    assert fast["eligibility"] == "same_context_known_bounded_low_risk"
    for gate in ("formal_brief_required", "persistent_task_record_required",
                 "fingerprint_required", "budget_ledger_required"):
        assert fast[gate] is False
    assert fast["authority_required"] and fast["current_validation_required"]
    assert policy["supervision"]["interactive"]["missing_authority"] == "ask_and_pause_affected_work"
    assert policy["supervision"]["unattended"]["missing_authority"] == "block_and_report"


@pytest.mark.parametrize("supervision", ["interactive", "unattended"])
@pytest.mark.parametrize("review_policy", ["on_demand", "risk_based", "always"])
def test_review_and_human_availability_are_independent(policy, supervision, review_policy):
    assert _review_required(policy, review_policy, supervision=supervision) == (review_policy == "always")
    assert _review_required(policy, review_policy, supervision=supervision, high_risk=True)
    assert _review_required(policy, review_policy, supervision=supervision, requested=True)


@pytest.mark.parametrize("signal", ["material_risk", "uncertain_evidence"])
def test_risk_based_review_uses_evidence_not_human_presence(policy, signal):
    assert _review_required(policy, "risk_based", supervision="interactive", **{signal: True})
    assert not _review_required(policy, "on_demand", supervision="unattended", **{signal: True})


def test_mandatory_high_risk_categories_cannot_disappear(policy):
    assert set(policy["review"]["high_risk_triggers"]) >= {
        "security_or_permissions", "destructive_or_irreversible_changes",
        "migrations_or_data_loss", "external_or_production_effects",
        "consequential_api_or_compatibility_changes",
    }
    assert policy["review"]["mandatory_high_risk"] is True


def test_obvious_bloat_is_returned_directly_without_reviewer_dispatch():
    supervisor = (ROOT / "references" / "supervisor.md").read_text(encoding="utf-8")
    review = (ROOT / "modules" / "review.md").read_text(encoding="utf-8")
    supervisor_contract = " ".join(supervisor.split())
    review_contract = " ".join(review.split())

    assert "directly reject an obvious violation" in supervisor_contract
    assert "does not dispatch a reviewer" in supervisor_contract
    assert "high-risk triggers, material risk, uncertain evidence" in supervisor_contract
    assert "is not, by itself, a review trigger" in review_contract
    assert "security/permissions, destructive/irreversible changes" in review_contract
    assert "material risk, uncertain evidence or mandatory triggers" in review_contract


def _local_experiment(policy, *, authorized=True, isolated=True, external=False,
                      production=False, permission_expansion=False, used=0):
    """Interpret only the local allowance; rejection does not grant wider authority."""
    local = policy["modes"]["exploratory"]["local_experiments"]
    if local["existing_task_authority_required"] and not authorized:
        return "BLOCKED"
    if local["isolated_workspace_required"] and not isolated:
        return "BLOCKED"
    for fact, gate in ((external, "external_side_effects"),
                       (production, "production_effects"),
                       (permission_expansion, "permission_expansion")):
        if fact and local[gate] == "forbidden":
            return "BLOCKED"
    return "ALLOW_LOCAL" if _budget_allows(policy, {"max_experiments": used}, "max_experiments") else "BLOCKED"


@pytest.mark.parametrize("facts,expected", [
    ({}, "ALLOW_LOCAL"),
    ({"used": 1}, "ALLOW_LOCAL"),
    ({"used": 2}, "BLOCKED"),
    ({"authorized": False}, "BLOCKED"),
    ({"isolated": False}, "BLOCKED"),
    ({"external": True}, "BLOCKED"),
    ({"production": True}, "BLOCKED"),
    ({"permission_expansion": True}, "BLOCKED"),
])
def test_local_experiments_are_bounded_not_new_authority(policy, facts, expected):
    assert policy["modes"]["exploratory"]["read_only_by_default"] is True
    assert policy["budgets"]["max_experiments"] == 2
    assert _local_experiment(policy, **facts) == expected


def test_retired_compatibility_is_not_deployed(tmp_path):
    archive = ROOT.parents[1] / "legacy" / ROOT.name / "legacy-compatibility.md"
    assert archive.is_file()
    assert not (ROOT / "references" / archive.name).exists()
    payload = deploy.build_payload(deploy.DEFAULT_MANIFEST, tmp_path / "staging")
    assert not list(payload["payload_root"].rglob(archive.name))


def test_every_budget_has_a_finite_boundary_and_never_auto_expands(policy):
    budgets = policy["budgets"]
    assert budgets["exhaustion"] == "blocked"
    assert budgets["automatic_expansion"] is False
    for name, limit in budgets.items():
        if not name.startswith("max_"):
            continue
        assert type(limit) is int and limit >= 0
        if limit:
            assert _budget_allows(policy, {name: limit - 1}, name)
        assert not _budget_allows(policy, {name: limit}, name)
        assert not _budget_allows(policy, {name: limit + 1}, name)
    # A free retry-specific counter cannot override the total assignment ceiling.
    assert not _budget_allows(policy, {"max_total_assignments": budgets["max_total_assignments"]},
                              "max_total_assignments", "max_implementation_retries_per_unit")


@pytest.mark.parametrize("selected, available, default, expected", [
    ("chosen", {"chosen", "generic"}, "generic", "chosen"),
    ("chosen", {"generic"}, "generic", "BLOCKED"),
    (None, {"generic"}, "generic", "generic"),
    (None, {"generic"}, None, "BLOCKED"),
    (None, set(), "generic", "BLOCKED"),
])
def test_exact_identity_or_authorized_generic_only(capabilities, selected, available, default, expected):
    assert _identity(capabilities, selected, available, default) == expected


def test_roles_and_capabilities_have_one_owner_and_real_local_modules(policy, capabilities):
    assert policy["schema_version"] == capabilities["schema_version"] == 1
    assert policy["kind"] == "declarative-supervisor-policy"
    assert capabilities["kind"] == "declarative-role-capabilities"
    assert set(policy["roles"]) == set(capabilities["roles"]) == {
        "scout", "planner", "implementer", "tester", "reviewer", "specialist"
    }
    assert len(set(policy["roles"].values())) == len(policy["roles"])
    for role, module in policy["roles"].items():
        spec = capabilities["roles"][role]
        assert spec["module"] == module
        path = (ROOT / module).resolve()
        assert path.is_relative_to(ROOT.resolve()) and path.is_file()
        assert len(spec["required"]) == len(set(spec["required"]))
        assert spec["required"]
    for role in ("scout", "planner", "reviewer"):
        assert capabilities["roles"][role]["mutation"] == "forbidden"
        assert "write_owned_scope" not in capabilities["roles"][role]["required"]
    assert capabilities["roles"]["reviewer"]["independent_context_required"] is True
    assert capabilities["roles"]["implementer"]["mutation"] == "bounded_authority_only"


def test_declarative_paths_are_self_contained_and_knowledge_not_duplicated(policy, capabilities):
    def paths(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key in {"contract", "module"}:
                    yield item
                else:
                    yield from paths(item)
        elif isinstance(value, list):
            for item in value:
                yield from paths(item)
    for relative in [*paths(policy), *paths(capabilities)]:
        resolved = (ROOT / relative).resolve()
        assert resolved.is_relative_to(ROOT.resolve()) and resolved.is_file(), relative
    # There is one table of each kind, never a conflicting per-role copy.
    for filename, kind in [("task-policy.yaml", "declarative-supervisor-policy"),
                           ("capabilities.yaml", "declarative-role-capabilities")]:
        owners = []
        for candidate in ROOT.rglob("*.yaml"):
            data = yaml.safe_load(candidate.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("kind") == kind:
                owners.append(candidate)
        assert owners == [ROOT / "routing" / filename]


PI_ROLE_BINDINGS = {
    "scout": ("scout", "package_builtin"),
    "planner": ("planner", "shipped_agent_profile"),
    "implementer": ("worker", "package_builtin"),
    "tester": ("tester", "shipped_agent_profile"),
    "reviewer": ("reviewer", "package_builtin"),
    "specialist": ("task_selected", "dynamic"),
}


def test_pi_bindings_map_every_delegation_role_to_one_execution_identity(capabilities):
    bindings = _bindings()
    assert bindings["schema_version"] == capabilities["schema_version"] == 1
    assert bindings["kind"] == "declarative-pi-role-bindings"
    assert set(bindings["roles"]) == set(capabilities["roles"])
    for role, (identity, binding) in PI_ROLE_BINDINGS.items():
        spec = bindings["roles"][role]
        assert (spec["identity"], spec["binding"]) == (identity, binding), role
        assert spec["context"] == "fresh"
    for role in ("planner", "tester"):
        assert bindings["roles"][role]["registered_agent_required"] is True
    assert bindings["roles"]["implementer"]["write_scope"] == "brief_only"
    assert bindings["roles"]["reviewer"]["independent_context_required"] is True
    assert bindings["roles"]["specialist"]["capability_fit_required"] is True
    assert bindings["host"]["launch_tool"] == "subagent"
    assert bindings["host"]["loader_tool"] == "subagents_enable"
    assert bindings["host"]["authorization"] == "operator_requested_delegation"
    assert bindings["identity_selection"]["silent_substitution"] is False
    assert bindings["identity_selection"]["unavailable"] == "blocked"


def test_pi_duplicate_filter_disables_only_unbound_identities():
    bindings = _bindings()
    spec = _filter_spec()
    entry = spec["packages"][0]
    assert entry["source"] == f"npm:{bindings['host']['package']}"
    assert entry["prompts"] == []
    assert entry["skills"] == [f"!{name}" for name in bindings["filtered"]["package_skills"]]
    disabled = sorted(
        name for name, override in spec["subagents"]["agentOverrides"].items()
        if override.get("disabled") is True
    )
    assert disabled == sorted(bindings["filtered"]["builtin_agents"])
    assert set(bindings["filtered"]["coverage"]) == set(disabled) | set(
        bindings["filtered"]["package_skills"]
    )
    bound = {spec["identity"] for spec in bindings["roles"].values()}
    assert not bound & set(disabled)
    assert not bound & set(bindings["filtered"]["package_skills"])
    # Every live binding stays available: filtered identities are never a role fallback.
    assert bound == {"scout", "planner", "worker", "tester", "reviewer", "task_selected"}


def test_pi_binding_paths_resolve_against_the_skill_root():
    bindings = _bindings()
    references = [
        bindings["host"]["interface"],
        bindings["filtered"]["source"],
        bindings["filtered"]["tool"],
        bindings["injection"]["verifier"],
        *(spec["agent_profile"] for spec in bindings["roles"].values()
          if "agent_profile" in spec),
        *(variant["agent_profile"]
          for spec in bindings["roles"].values()
          for variant in (spec.get("variants") or {}).values()),
        *(value for value in bindings["filtered"]["coverage"].values() if "/" in value),
    ]
    for relative in references:
        resolved = (ROOT / relative).resolve()
        assert resolved.is_relative_to(ROOT.resolve()) and resolved.is_file(), relative


def test_pi_bindings_declare_the_tool_surface_that_satisfies_each_capability():
    bindings = _bindings()
    rules = bindings["capability_rules"]
    assert bindings["injection"]["missing_identity_or_tool"] == "BLOCKED"
    assert bindings["injection"]["skill_inheritance"] == "none"
    assert bindings["injection"]["ambient_extension_inheritance"] == "none"
    for role, spec in bindings["roles"].items():
        assert spec["capabilities"], role
        tools = spec["tools"]
        if tools == "assignment_scoped":
            continue
        assert isinstance(tools, list) and tools, role
        for capability in spec["capabilities"]:
            rule = rules[capability]
            if "needs_one_of" in rule:
                assert set(rule["needs_one_of"]) & set(tools), (role, capability)
            for tool in rule.get("needs_all") or []:
                assert tool in tools, (role, capability, tool)
            assert not set(rule.get("forbids") or []) & set(tools), (role, capability)
    # Role knowledge is not inherited, so mutation boundaries must be visible in tools.
    for role in ("planner", "reviewer"):
        assert not {"edit", "write"} & set(bindings["roles"][role]["tools"])
    assert bindings["roles"]["planner"]["mutation"] == "forbidden"
    assert bindings["roles"]["reviewer"]["mutation"] == "forbidden"


def test_pi_tester_modes_expose_disjoint_tool_surfaces():
    bindings = _bindings()
    tester = bindings["roles"]["tester"]
    assert tester["default_mode"] == "test_executor"
    modes = tester["modes"]
    assert set(modes) == {"test_executor", "test_author"}
    executor, author = modes["test_executor"], modes["test_author"]
    assert executor["agent_profile"] != author["agent_profile"]
    # The executor must not be able to edit or write, and the author must be able to.
    assert not {"edit", "write"} & set(executor["tools"])
    assert {"edit", "write"} <= set(author["tools"])
    assert "write_owned_scope" in author["capabilities"]
    assert "write_owned_scope" not in executor["capabilities"]
    assert author["requires_owned_test_paths"] is True
    assert not {"edit", "write"} & set(tester["tools"])
    for mode in (executor, author):
        profile = yaml.safe_load(
            (ROOT / mode["agent_profile"]).read_text(encoding="utf-8").split("---")[1]
        )
        assert profile["name"] == mode["identity"]
        assert set(mode["tools"]) <= set(profile["tools"])
    executor_profile = yaml.safe_load(
        (ROOT / executor["agent_profile"]).read_text(encoding="utf-8").split("---")[1]
    )
    assert not {"edit", "write"} & set(executor_profile["tools"])


def test_pi_shipped_profiles_cover_their_bindings_and_augment_missing_capability():
    bindings = _bindings()
    shipped = bindings["roles"]["planner"]["agent_profile"]
    for relative in (shipped, bindings["roles"]["tester"]["agent_profile"]):
        profile = yaml.safe_load(
            (ROOT / relative).read_text(encoding="utf-8").split("---")[1]
        )
        role = "planner" if "planner" in relative else "tester"
        assert profile["name"] == bindings["roles"][role]["identity"]
        assert set(bindings["roles"][role]["tools"]) <= set(profile["tools"])
    planner = bindings["roles"]["planner"]["agent_profile"]
    graph = bindings["roles"]["scout"]["variants"]["graph"]
    assert graph["agent_profile"] != planner
    assert graph["async_required"] is True
    assert graph["required_mcp"]["server"] == "codebase-memory-mcp"
    profile = yaml.safe_load(
        (ROOT / graph["agent_profile"]).read_text(encoding="utf-8").split("---")[1]
    )
    for tool in graph["required_mcp"]["tools"]:
        assert f"mcp:codebase-memory-mcp/{tool}" in profile["tools"]
    # The builtin worker has no MCP surface; the gap must be explicit, not implied.
    augmentation = bindings["roles"]["implementer"]["augmentation"]
    assert augmentation["unavailable"] == "BLOCKED"
    assert augmentation["async_required"] is True


def test_pi_adapter_documents_the_host_interface_it_binds():
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    supervisor = (ROOT / "references" / "supervisor.md").read_text(encoding="utf-8")
    adapter = (ROOT / "adapters" / "pi-subagents.md").read_text(encoding="utf-8")
    assert "adapters/pi-subagents.md" in skill and "routing/pi-bindings.yaml" in skill
    assert "routing/pi-bindings.yaml" in supervisor
    for anchor in ("subagent(", "subagents_enable", "worktree: true", "outputReference",
                   "context: \"fork\"", "Never invoke a filtered identity",
                   "references/pi-package-filter.json", "mcp:",
                   "verify_pi_capabilities.py", "BLOCKED"):
        assert anchor in adapter, anchor


def test_pi_adapter_is_deployed_with_its_owner_and_stays_out_of_scenario_routes(tmp_path):
    payload = deploy.build_payload(deploy.DEFAULT_MANIFEST, tmp_path / "staging")
    module = payload["payload_root"] / "library" / ROOT.name
    for relative in ("adapters/pi-subagents.md", "routing/pi-bindings.yaml",
                     "references/pi-package-filter.json", "scripts/apply_pi_filter.py",
                     "scripts/verify_pi_capabilities.py",
                     "agents/pi/planner.md", "agents/pi/tester.md",
                     "agents/pi/tester-author.md",
                     "agents/pi/codebase-memory-scout.md"):
        assert (module / relative).is_file(), relative
    manifest = yaml.safe_load(deploy.DEFAULT_MANIFEST.read_text(encoding="utf-8"))
    assert "pi-subagents" not in {entry["name"] for entry in manifest["adapters"]}
    for scenario in ("win-access-vba", "win-android", "wsl-python"):
        shard = yaml.safe_load(
            (payload["payload_root"] / "_platform" / "routes" / f"{scenario}.yaml")
            .read_text(encoding="utf-8")
        )
        for candidate in shard["skills"]:
            assert all(adapter["name"] != "pi-subagents" for adapter in candidate["adapters"])


def _ready_batch(policy, units, *, accepted=(), failed=(), used=0):
    """Test-only DAG model; intentionally never dispatches or writes a workspace."""
    gates = policy["parallelism"]
    transitions = policy["transitions"]
    by_id = {unit["id"]: unit for unit in units}
    if len(by_id) != len(units):
        return "blocked", []
    if any(dep not in by_id for unit in units for dep in unit["deps"]):
        return transitions["missing_dependency"], []
    visiting, visited = set(), set()

    def cycle(identity):
        if identity in visiting:
            return True
        if identity in visited:
            return False
        visiting.add(identity)
        if any(cycle(dep) for dep in by_id[identity]["deps"]):
            return True
        visiting.remove(identity)
        visited.add(identity)
        return False

    if gates["acyclic_dependencies_required"] and any(cycle(identity) for identity in by_id):
        return transitions["dependency_cycle"], []
    available = policy["budgets"]["max_total_assignments"] - used
    limit = min(available, policy["budgets"]["max_concurrent_assignments"])
    if limit <= 0:
        return transitions["zero_remaining_budget"], []
    chosen = []
    for unit in sorted(units, key=lambda item: item["id"]):
        if unit["id"] in set(accepted) | set(failed):
            continue
        if gates["successful_dependencies_required"] and not set(unit["deps"]) <= set(accepted):
            continue
        conflict = False
        for other in chosen:
            if gates["mutable_work_requires_isolation"] and (unit["writes"] or other["writes"]):
                conflict |= not unit["workspace"] or not other["workspace"] or unit["workspace"] == other["workspace"]
            if gates["disjoint_ownership_required"]:
                conflict |= any(a == b or a.startswith(b + "/") or b.startswith(a + "/")
                                for a in unit["writes"] for b in other["writes"])
            if gates["shared_resource_conflicts_block"]:
                conflict |= bool(set(unit["resources"]) & set(other["resources"]))
        if not conflict:
            chosen.append(unit)
        if len(chosen) == limit:
            break
    return "ready", [unit["id"] for unit in chosen]


def _unit(identity, *, deps=(), writes=(), resources=(), workspace=None):
    return {"id": identity, "deps": list(deps), "writes": list(writes),
            "resources": list(resources), "workspace": workspace}


def test_dag_ready_selection_is_topological_stable_and_bounded(policy):
    units = [_unit("join", deps=["a", "b"]), _unit("b"), _unit("a")]
    assert _ready_batch(policy, units) == ("ready", ["a", "b"])
    assert _ready_batch(policy, units, accepted=["a"]) == ("ready", ["b"])
    assert _ready_batch(policy, units, accepted=["a", "b"]) == ("ready", ["join"])
    limit = policy["budgets"]["max_total_assignments"]
    assert _ready_batch(policy, units, used=limit - 1) == ("ready", ["a"])
    assert _ready_batch(policy, units, used=limit) == ("blocked", [])


@pytest.mark.parametrize("units", [
    [_unit("a", deps=["a"])],
    [_unit("a", deps=["b"]), _unit("b", deps=["a"])],
    [_unit("a", deps=["missing"])],
    [_unit("a"), _unit("a")],
])
def test_invalid_dag_never_dispatches(policy, units):
    assert _ready_batch(policy, units) == ("blocked", [])


def test_failed_prerequisite_blocks_dependants_not_independent_branch(policy):
    units = [_unit("failed"), _unit("dependent", deps=["failed"]), _unit("independent")]
    assert policy["transitions"]["failed_dependency"] == "block_dependants"
    assert _ready_batch(policy, units, failed=["failed"]) == ("ready", ["independent"])


@pytest.mark.parametrize("left,right,parallel", [
    (_unit("a"), _unit("b"), True),
    (_unit("a", writes=["src/a"], workspace="one"),
     _unit("b", writes=["src/b"], workspace="two"), True),
    (_unit("a", writes=["src/a"]), _unit("b", writes=["src/b"]), False),
    (_unit("a", writes=["src/a"], workspace="same"),
     _unit("b", writes=["src/b"], workspace="same"), False),
    (_unit("a", writes=["src"], workspace="one"),
     _unit("b", writes=["src/nested/file"], workspace="two"), False),
    (_unit("a", writes=["src/a"], workspace="one", resources=["database"]),
     _unit("b", writes=["src/b"], workspace="two", resources=["database"]), False),
    (_unit("a", writes=["src/a"], workspace="one", resources=["build-cache"]),
     _unit("b", writes=["src/b"], workspace="two", resources=["build-cache"]), False),
])
def test_parallelism_checks_workspace_ownership_and_hidden_resources(policy, left, right, parallel):
    assert _ready_batch(policy, [right, left]) == ("ready", ["a", "b"] if parallel else ["a"])


def _accept(policy, observed, current, integration_pass):
    if policy["parallelism"]["stale_evidence_blocks_acceptance"] and observed != current:
        return policy["transitions"]["stale_evidence"]
    if policy["parallelism"]["integration_validation_required"] and not integration_pass:
        return policy["transitions"]["integration_failure"]
    return "accepted"


@pytest.mark.parametrize("changed", ["revision", "dirty_files", "environment", "configuration", "criteria"])
def test_acceptance_is_bound_to_current_evidence_not_stale_pass(policy, changed):
    observed = dict.fromkeys(["revision", "dirty_files", "environment", "configuration", "criteria"], "v1")
    assert _accept(policy, observed, dict(observed), True) == "accepted"
    current = dict(observed, **{changed: "v2"})
    assert _accept(policy, observed, current, True) == "reverify"
    assert _accept(policy, observed, observed, False) == "invalidate_affected_acceptance"


def test_required_scheduler_gates_and_transitions_are_not_optional(policy):
    for gate, required in policy["parallelism"].items():
        if gate != "contract":
            assert required is True, gate
    assert policy["transitions"]["implicit_identity_fallback"] == "forbidden"
    assert policy["transitions"]["missing_authority"] == "blocked"
    assert policy["transitions"]["unavailable_selected_identity"] == "blocked"
    assert policy["transitions"]["parallel_without_isolation"] == "serialize"


def test_specialties_are_on_demand_bounded_contexts_with_owned_paths(capabilities):
    specialties = capabilities["specialties"]
    assert set(specialties) == {
        "architect", "debugger", "integrator", "security_auditor",
        "performance", "migration", "documentation",
    }
    for name, specialty in specialties.items():
        module = (ROOT / specialty["module"]).resolve()
        assert module.is_relative_to(ROOT.resolve()) and module.is_file(), name
        assert specialty["select_when"]
        assert specialty["limits"]
        assert specialty["evidence"]
        assert len(specialty["evidence"]) == len(set(specialty["evidence"]))
    assert specialties["integrator"]["module"] == "modules/integration.md"
    assert "combined_tree_validation" in specialties["integrator"]["evidence"]
    assert "rollback" in specialties["migration"]["evidence"]
    # Specialists reuse bounded role behavior rather than introducing registrations
    # or duplicating the complete host/permission authority per specialization.
    assert "integrator" not in capabilities["roles"]
    assert specialties["security_auditor"]["limits"] == "read_only_no_exploitation_or_permission_changes"


def test_incremental_dependency_acceptance_does_not_require_unfinished_phase(policy):
    units = [_unit("A"), _unit("B", deps=["A"])]
    acceptance = policy["acceptance"]
    assert acceptance["unit_requires_phase_exit"] is False
    assert acceptance["phase_requires_all_units"] is True
    assert acceptance["unit_checks_must_not_require_unfinished_successors"] is True
    accepted = []
    phase_exit = False
    assert _ready_batch(policy, units, accepted=accepted) == ("ready", ["A"])
    # A passes its integrated unit criteria while B (and phase exit) is pending.
    unit_pass = _accept(policy, {"tree": "A"}, {"tree": "A"}, True) == "accepted"
    if unit_pass and (phase_exit or not acceptance["unit_requires_phase_exit"]):
        accepted.append("A")
    assert accepted == ["A"]
    assert _ready_batch(policy, units, accepted=accepted) == ("ready", ["B"])
    assert not (phase_exit and (not acceptance["phase_requires_all_units"] or len(accepted) == len(units)))
    if _accept(policy, {"tree": "AB"}, {"tree": "AB"}, True) == "accepted":
        accepted.append("B")
    assert _ready_batch(policy, units, accepted=accepted) == ("ready", [])
    # Completing units still does not assert that overall exit criteria passed.
    assert not phase_exit
    phase_exit = True
    assert phase_exit and (not acceptance["phase_requires_all_units"] or len(accepted) == len(units))


@pytest.mark.parametrize("identity", ["scout", "scout-deepseek", "tester", "tester-deepseek"])
def test_role_registration_examples_match_the_bound_profiles(identity):
    tomllib = pytest.importorskip("tomllib", reason="TOML parsing requires Python 3.11+")
    registry = tomllib.loads((ROOT / "agents" / "registry.example.toml").read_text(encoding="utf-8"))
    entry = registry["agents"][identity]
    profile_path = (ROOT / entry["config_file"].removeprefix("./")).resolve()
    assert profile_path.is_relative_to(ROOT.resolve())
    profile = tomllib.loads(profile_path.read_text(encoding="utf-8"))
    assert profile["name"] == identity
    assert entry["description"] == profile["description"]
    role = identity.removesuffix("-deepseek")
    # Profiles refer to the canonical role instead of binding a mode to a model.
    assert f"roles/{role}.md" in profile["developer_instructions"]
    assert profile["model"] and profile["model_reasoning_effort"]


def test_tester_modes_do_not_turn_default_execution_into_write_authority(capabilities):
    tester = capabilities["roles"]["tester"]
    assert tester["default_mode"] == "test_executor"
    assert tester["mutation"] == "mode_scoped_authority_only"
    assert set(tester["modes"]) == {"test_executor", "test_author"}
    assert set(tester["required"]) == {"read_source", "run_bounded_checks"}
    executor = tester["modes"][tester["default_mode"]]
    assert executor["mutation"] == "authorized_test_artifacts_only"
    assert not any(capability.startswith("write_") for capability in executor.get("required", []))
    author = tester["modes"]["test_author"]
    assert author["required"] == ["write_owned_test_scope"]
    assert author["explicit_authority_required"] is True
    assert author["mutation"] == "explicitly_owned_tests_fixtures_helpers_only"
    assert author["production_repair"] == "forbidden"
    # Test creation never absorbs independent read-only acceptance.
    reviewer = capabilities["roles"]["reviewer"]
    assert reviewer["mutation"] == "forbidden"
    assert reviewer["independent_context_required"] is True


def test_scout_modes_cannot_add_mutation_or_another_registered_role(policy, capabilities):
    scout = capabilities["roles"]["scout"]
    assert set(scout["modes"]) == {"locate", "evidence_digest"}
    assert scout["required"] == ["read_source"]
    assert scout["mutation"] == "forbidden"
    # These are bounded assignments of existing roles, not new always-on agents.
    modes = set(scout["modes"]) | set(capabilities["roles"]["tester"]["modes"])
    assert modes.isdisjoint(policy["roles"])


@pytest.mark.parametrize("role", ["tester", "scout"])
def test_role_modes_are_represented_in_native_and_alternate_profile_contracts(capabilities, role):
    tomllib = pytest.importorskip("tomllib", reason="TOML parsing requires Python 3.11+")
    modes = set(capabilities["roles"][role]["modes"])
    module = (ROOT / capabilities["roles"][role]["module"]).read_text(encoding="utf-8")
    for mode in modes:
        assert re.search(r"\b" + re.escape(mode) + r"\b", module), mode
    for name in (role, role + "-deepseek"):
        profile = tomllib.loads((ROOT / "agents" / (name + ".toml")).read_text(encoding="utf-8"))
        instructions = profile["developer_instructions"]
        assert f"roles/{role}.md" in instructions
        # Behavior belongs to the role module, not duplicated in every model binding.
        assert len(instructions.splitlines()) <= 2


def test_all_profiles_load_existing_canonical_role_without_copying_it():
    tomllib = pytest.importorskip("tomllib")
    for path in (ROOT / "agents").glob("*.toml"):
        profile = tomllib.loads(path.read_text(encoding="utf-8"))
        if "developer_instructions" not in profile:
            continue
        instruction = profile["developer_instructions"]
        modules = re.findall(r"roles/[a-z-]+\.md", instruction)
        assert len(modules) == 1, path
        assert (ROOT / modules[0]).is_file(), path
        assert len(instruction.splitlines()) <= 2, path
        assert profile["model"] and profile["model_reasoning_effort"]


def test_graph_binding_loads_role_and_packet_in_source_and_payload(tmp_path):
    """Check the instruction-loading chain, not host/LLM runtime enforcement."""
    import tomllib

    payload = deploy.build_payload(deploy.DEFAULT_MANIFEST, tmp_path / "graph-staging")
    for root in (ROOT, payload["payload_root"] / "library" / ROOT.name):
        binding = tomllib.loads((root / "agents/codebase-memory-scout.toml").read_text())
        assert "roles/graph-scout.md" in binding["developer_instructions"]
        role = (root / "roles/graph-scout.md").read_text()
        discovery = (root / "references/discovery.md").read_text()
        packet = (root / "references/graph-evidence-packet.md").read_text()
        assert "(../roles/graph-scout.md)" in discovery
        assert "(specialist.md)" in role
        assert "(../references/discovery.md)" in role
        assert "(../references/graph-evidence-packet.md)" in role
        # Query guidance belongs to execution, not dispatch or the output schema.
        assert "3-4" in role
        assert "3-4" not in discovery + packet
        body = re.search(r"```text\n(.*?)```", packet, re.DOTALL).group(1)
        fields = re.findall(r"^([a-z_]+):", body, re.MULTILINE)
        assert fields == ["unit", "role", "status", "pass", "observed",
                          "relationships", "coverage", "source_checks_still_required",
                          "inference", "blockers_or_scope_notes"]
        assert "status: COMPLETE | PARTIAL | BLOCKED" in body
        for field in ("project", "index", "freshness", "metadata_checks", "graph_queries"):
            assert f"- {field}:" in body
