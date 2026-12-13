"""Deployment checks for isolated Codex and Pi agent bindings."""

from pathlib import Path

import pytest

import deploy_roles as roles


SOURCE = Path(__file__).resolve().parents[1] / "skill"


def test_default_and_custom_roots(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    for target, root in [(tmp_path / ".agents/skills", tmp_path), (tmp_path / "custom", tmp_path / "custom")]:
        paths = roles.role_paths(SOURCE, target)
        assert root / ".codex/agents/reviewer.toml" in paths
        assert root / ".pi/agent/agents/tester.md" in paths
        assert not any("example" in dest.name or dest.suffix == ".yaml" for dest in paths)
        assert not target.exists()


def test_restore_only_changed_roles(tmp_path):
    backup = tmp_path / "backup"
    paths = roles.role_paths(SOURCE, tmp_path)
    old, same, new = list(paths)[:3]
    old.parent.mkdir(parents=True)
    old.write_bytes(b"local\r\n")
    same.write_bytes(paths[same].read_bytes())
    assert roles.apply_roles(paths, backup) == len(paths) - 1
    assert all(dest.read_bytes() == source.read_bytes() for dest, source in paths.items())
    same.write_bytes(b"updated independently")
    new.write_bytes(b"post-deployment edit")
    with pytest.raises(ValueError, match="changed since"):
        roles.rollback_roles(tmp_path, backup)
    assert old.read_bytes() == paths[old].read_bytes()
    new.write_bytes(paths[new].read_bytes())
    assert roles.rollback_roles(tmp_path, backup) == len(paths) - 1
    assert old.read_bytes() == b"local\r\n"
    assert same.read_bytes() == b"updated independently"
    assert not any(dest.exists() for dest in paths if dest not in (old, same))


def test_partial_write_recovered(tmp_path, monkeypatch):
    paths = roles.role_paths(SOURCE, tmp_path)
    first, second = list(paths)[:2]
    first.parent.mkdir(parents=True)
    first.write_bytes(b"original")
    write = roles._write

    def fail(path, data):
        if path == second:
            raise OSError("simulated failure")
        write(path, data)

    monkeypatch.setattr(roles, "_write", fail)
    with pytest.raises(OSError, match="simulated"):
        roles.apply_roles(paths, tmp_path / "backup")
    assert first.read_bytes() == b"original"
    assert not second.exists()


def test_reject_escape(tmp_path):
    (tmp_path / "roles.json").write_text('{"pi/../../outside.md": {}}')
    with pytest.raises(ValueError, match="invalid role backup path"):
        roles.rollback_roles(tmp_path, tmp_path)


def test_reject_link(tmp_path):
    try:
        (tmp_path / ".codex").symlink_to(tmp_path, target_is_directory=True)
    except OSError as exc:
        pytest.skip(str(exc))
    with pytest.raises(ValueError, match="unsafe"):
        roles.role_paths(SOURCE, tmp_path)
