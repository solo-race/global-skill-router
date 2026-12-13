#!/usr/bin/env python3
"""Install delegation bindings without touching registries or unrelated agents."""

from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile


def _checked(path: Path) -> Path:
    path = path.expanduser().absolute()
    for part in (path, *path.parents):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"unsafe symlink or reparse point: {part}")
    return path.resolve()


def _roots(target_root: Path) -> dict[str, Path]:
    target = _checked(target_root)
    home = Path.home()
    root = home if target == home / ".agents" / "skills" else target
    return {"codex": root / ".codex/agents", "pi": root / ".pi/agent/agents"}


def _valid_name(runtime: str, name: str) -> bool:
    suffix = "toml" if runtime == "codex" else "md"
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9_-]*\." + suffix, name))


def role_paths(source_root: Path, target_root: Path) -> dict[Path, Path]:
    agents = _checked(source_root / "development-delegation/agents")
    paths = {}
    for runtime, root in _roots(target_root).items():
        source = agents if runtime == "codex" else _checked(agents / "pi")
        if not source.exists():
            continue
        for role in sorted(source.iterdir()):
            if _valid_name(runtime, role.name):
                paths[_checked(root / role.name)] = _checked(role)
    return paths


def _write(path: Path, data: bytes | None) -> None:
    if data is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def _commit(changes: dict[Path, tuple[bytes | None, bytes | None]]) -> int:
    written = []
    try:
        for path, (before, after) in changes.items():
            if (_checked(path).read_bytes() if path.exists() else None) != before:
                raise ValueError(f"role changed during deployment: {path}")
            _write(path, after)
            written.append(path)
    except Exception:
        for path in reversed(written):
            _write(path, changes[path][0])
        raise
    return len(written)


def apply_roles(paths: dict[Path, Path], backup: Path) -> int:
    """Save one snapshot per transaction, including an empty one for router-only changes."""
    snapshot = _checked(backup / "roles.json")
    records = {}
    changes = {}
    for dest, source in paths.items():
        dest = _checked(dest)
        after = _checked(source).read_bytes()
        before = dest.read_bytes() if dest.exists() else None
        if before == after:
            continue
        runtime = "codex" if dest.suffix == ".toml" else "pi"
        if not _valid_name(runtime, dest.name):
            raise ValueError(f"invalid role: {dest}")
        records[f"{runtime}/{dest.name}"] = {
            "before": None if before is None else base64.b64encode(before).decode("ascii"),
            "installed": hashlib.sha256(after).hexdigest(),
        }
        changes[dest] = before, after
    _write(snapshot, json.dumps(records, indent=2).encode())
    return _commit(changes)


def check_roles_rollback(target_root: Path, backup: Path) -> dict:
    """Validate the whole snapshot and check for local edits before restoring anything."""
    snapshot = _checked(backup / "roles.json")
    if not snapshot.exists():
        return {}
    records = json.loads(snapshot.read_text(encoding="utf-8"))
    if not isinstance(records, dict):
        raise ValueError(f"invalid role backup: {snapshot}")
    roots = _roots(target_root)
    changes = {}
    for key, record in records.items():
        runtime, _, name = key.partition("/")
        if runtime not in roots or not _valid_name(runtime, name):
            raise ValueError(f"invalid role backup path: {key}")
        if not isinstance(record, dict) or "before" not in record:
            raise ValueError(f"invalid role backup: {key}")
        dest = _checked(roots[runtime] / name)
        current = dest.read_bytes()
        if hashlib.sha256(current).hexdigest() != record.get("installed"):
            raise ValueError(f"role changed since deployment: {dest}")
        before = record["before"]
        if before is not None:
            if not isinstance(before, str):
                raise ValueError(f"invalid role backup: {key}")
            before = base64.b64decode(before, validate=True)
        changes[dest] = current, before
    return changes


def rollback_roles(target_root: Path, backup: Path) -> int:
    changes = check_roles_rollback(target_root, backup)
    count = _commit(changes)
    (backup / "roles.json").unlink(missing_ok=True)
    return count
