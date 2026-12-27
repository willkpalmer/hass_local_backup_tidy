"""Tests for what goes into an esphome backup."""
import pytest

from local_backup_tidy.backup import _do_backup_sync

EXCLUDED = [
    "CLAUDE.md",
    "claude.md.bak-2026-12-27-preaudit",
    "common/Claude.MD",
    "common/packages/CLAUDE.md",
    "common/packages/CLAUDE.md.bak-2026-12-27-preaudit",
]
KEPT = [
    "device.yaml",
    "README.md",
    "CLAUDE.mdx",
    "NOT-CLAUDE.md",
    "common/packages/wifi.yaml",
    # Only files are excluded, not a folder that happens to share the name.
    "docs/claude.md/notes.txt",
]


def _write(path, text="x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _files(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


@pytest.fixture
def config_dir(tmp_path):
    for name in EXCLUDED + KEPT:
        _write(tmp_path / "esphome" / name)
    return tmp_path


def test_full_backup_excludes_claude_md(config_dir):
    dest = _do_backup_sync(config_dir, retain=5, incremental=False)

    assert _files(dest) == sorted(KEPT)


@pytest.mark.parametrize("has_previous", [False, True])
def test_incremental_backup_excludes_claude_md(config_dir, has_previous):
    if has_previous:
        _do_backup_sync(config_dir, retain=5, incremental=False)

    dest = _do_backup_sync(config_dir, retain=5, incremental=True)

    assert _files(dest) == sorted(KEPT)


@pytest.mark.parametrize("incremental", [False, True])
def test_source_and_existing_backups_are_left_alone(config_dir, incremental):
    old = config_dir / "local_backup_tidy" / "2026-01-01" / "0200"
    _write(old / "CLAUDE.md")

    _do_backup_sync(config_dir, retain=5, incremental=incremental)

    assert (old / "CLAUDE.md").is_file()
    assert _files(config_dir / "esphome") == sorted(EXCLUDED + KEPT)
