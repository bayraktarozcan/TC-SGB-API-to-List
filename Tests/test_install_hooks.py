"""Tests for the tracked hook installer."""

from __future__ import annotations

from pathlib import Path

import pytest

from Scripts import install_hooks


class TestHooksDirectory:
    def test_default_directory(self, tmp_path: Path, monkeypatch):
        (tmp_path / ".git").mkdir()
        (tmp_path / ".git" / "config").write_text("[core]\n", encoding="utf-8")
        monkeypatch.setattr(install_hooks, "ROOT", tmp_path)
        assert install_hooks.hooks_directory() == tmp_path / ".git" / "hooks"

    def test_configured_directory(self, tmp_path: Path, monkeypatch):
        (tmp_path / ".git").mkdir()
        (tmp_path / ".git" / "config").write_text(
            "[core]\n\thooksPath = custom/hooks\n", encoding="utf-8"
        )
        monkeypatch.setattr(install_hooks, "ROOT", tmp_path)
        assert install_hooks.hooks_directory() == tmp_path / "custom" / "hooks"

    def test_absolute_directory(self, tmp_path: Path, monkeypatch):
        (tmp_path / ".git").mkdir()
        absolute = tmp_path.parent / "absolute-hooks"
        (tmp_path / ".git" / "config").write_text(
            f"[core]\n\thooksPath = {absolute}\n", encoding="utf-8"
        )
        monkeypatch.setattr(install_hooks, "ROOT", tmp_path)
        assert install_hooks.hooks_directory() == absolute

    def test_config_with_duplicate_pushurl(self, tmp_path: Path, monkeypatch):
        (tmp_path / ".git").mkdir()
        (tmp_path / ".git" / "config").write_text(
            '[core]\n\thooksPath = hooks\n[remote "origin"]\n\tpushurl = a\n\tpushurl = b\n',
            encoding="utf-8",
        )
        monkeypatch.setattr(install_hooks, "ROOT", tmp_path)
        assert install_hooks.hooks_directory() == tmp_path / "hooks"


def _seed_sources(tmp_path: Path) -> None:
    githooks = tmp_path / ".githooks"
    githooks.mkdir()
    (githooks / "pre-commit").write_text("#!/bin/sh\ntrue\n", encoding="utf-8")
    scripts_dir = tmp_path / "Scripts"
    scripts_dir.mkdir()
    (scripts_dir / "pre-push").write_text("#!/bin/sh\ntrue\n", encoding="utf-8")
    (tmp_path / ".git").mkdir(exist_ok=True)
    (tmp_path / ".git" / "config").write_text("[core]\n", encoding="utf-8")


class TestInstall:
    def test_install_copies_both_hooks(self, tmp_path: Path, monkeypatch):
        _seed_sources(tmp_path)
        monkeypatch.setattr(install_hooks, "ROOT", tmp_path)
        monkeypatch.setattr("sys.argv", ["install_hooks.py"])
        install_hooks.main()
        hooks = tmp_path / ".git" / "hooks"
        assert (hooks / "pre-commit").read_text(encoding="utf-8") == "#!/bin/sh\ntrue\n"
        assert (hooks / "pre-push").read_text(encoding="utf-8") == "#!/bin/sh\ntrue\n"

    def test_install_backs_up_existing_hooks(self, tmp_path: Path, monkeypatch):
        _seed_sources(tmp_path)
        hooks = tmp_path / ".git" / "hooks"
        hooks.mkdir(parents=True)
        (hooks / "pre-commit").write_text("old-commit\n", encoding="utf-8")
        (hooks / "pre-push").write_text("old-push\n", encoding="utf-8")
        monkeypatch.setattr(install_hooks, "ROOT", tmp_path)
        monkeypatch.setattr("sys.argv", ["install_hooks.py"])
        install_hooks.main()
        commit_backups = list(hooks.glob("pre-commit.*.bak"))
        push_backups = list(hooks.glob("pre-push.*.bak"))
        assert len(commit_backups) == 1
        assert commit_backups[0].read_text(encoding="utf-8") == "old-commit\n"
        assert len(push_backups) == 1
        assert push_backups[0].read_text(encoding="utf-8") == "old-push\n"
        assert (hooks / "pre-commit").read_text(encoding="utf-8") == "#!/bin/sh\ntrue\n"
        assert (hooks / "pre-push").read_text(encoding="utf-8") == "#!/bin/sh\ntrue\n"

    def test_uninstall_removes_both_hooks(self, tmp_path: Path, monkeypatch):
        _seed_sources(tmp_path)
        hooks = tmp_path / ".git" / "hooks"
        hooks.mkdir(parents=True)
        (hooks / "pre-commit").write_text("x\n", encoding="utf-8")
        (hooks / "pre-push").write_text("x\n", encoding="utf-8")
        monkeypatch.setattr(install_hooks, "ROOT", tmp_path)
        monkeypatch.setattr("sys.argv", ["install_hooks.py", "--uninstall"])
        install_hooks.main()
        assert not (hooks / "pre-commit").exists()
        assert not (hooks / "pre-push").exists()

    def test_install_rejects_missing_source(self, tmp_path: Path, monkeypatch):
        (tmp_path / ".git").mkdir()
        (tmp_path / ".git" / "config").write_text("[core]\n", encoding="utf-8")
        monkeypatch.setattr(install_hooks, "ROOT", tmp_path)
        monkeypatch.setattr("sys.argv", ["install_hooks.py"])
        with pytest.raises(SystemExit, match="missing tracked hook"):
            install_hooks.main()
        hooks = tmp_path / ".git" / "hooks"
        assert not (hooks / "pre-commit").exists()
        assert not (hooks / "pre-push").exists()
