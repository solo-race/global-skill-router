"""Host selection must agree across routes, deployed files and state."""

import json

import pytest

import deploy_skills as deploy


@pytest.mark.parametrize(
    "enabled, modules, scenarios, adapters",
    [
        (set(), set(), set(), set()),
        ({"office"}, {"runtime-ops"}, {"win-access-vba"}, {"vba-office"}),
        ({"android"}, {"runtime-ops", "kotlin-tooling"}, {"win-android"}, {"android-gradle"}),
        ({"photoshop", "wsl"}, {"photoshop-ops", "research-investigation"}, {"wsl-python"}, set()),
    ],
)
def test_host_selection(tmp_path, monkeypatch, enabled, modules, scenarios, adapters):
    hosts = {name: name in enabled for name in ("office", "photoshop", "android", "wsl", "illustrator")}
    monkeypatch.setattr(deploy, "_detect_hosts", lambda: hosts)
    payload = deploy.build_payload(staging_root=tmp_path, preflight=True)
    report = payload["preflight"]
    assert json.loads(json.dumps(report))["hosts"] == hosts
    assert {entry["name"] for entry in payload["index"]["scenarios"]} == scenarios
    assert {entry["name"] for entry in payload["state"]["modules"]} == modules | {"development-delegation"}
    library = payload["payload_root"] / "library"
    assert not any((library / name).exists() for name in report["skipped_modules"])
    runtime = library / "runtime-ops"
    assert {p.stem for p in (runtime / "adapters").glob("*.md")} == adapters
    for folder in ("references", "workflows", "scripts"):
        assert (runtime / folder / "vba-office").exists() == ("office" in enabled)
    assert deploy.verify_target(tmp_path, payload["state"])["ok"]


def test_sdk_detection_requires_actual_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(deploy, "_installed", lambda *args: False)
    monkeypatch.setattr(deploy.shutil, "which", lambda name: None)
    monkeypatch.setenv("ANDROID_HOME", str(tmp_path))
    monkeypatch.delenv("ANDROID_SDK_ROOT", raising=False)
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    assert not deploy._detect_hosts()["android"]
    (tmp_path / "platforms").mkdir()
    assert deploy._detect_hosts()["android"]
