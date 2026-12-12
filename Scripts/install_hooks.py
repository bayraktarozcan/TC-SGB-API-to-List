"""Install the tracked pre-commit and pre-push hooks without clobbering.

Each tracked hook is copied to the active hooks directory reported by Git.
When a hook already exists it is backed up beside itself with a timestamp
before replacement, and the backup path is printed so the change is
reversible. Copying into the local hooks directory (rather than pointing
core.hooksPath at the tracked directory) keeps an outer hooksPath wrapper,
such as ggshield's, in the chain.
"""

from __future__ import annotations

import argparse
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def hook_sources() -> dict[str, Path]:
    """Tracked hook scripts by hook name, in install order."""
    return {
        "pre-commit": ROOT / ".githooks" / "pre-commit",
        "pre-push": ROOT / "Scripts" / "pre-push",
    }


def hooks_directory() -> Path:
    configured = ""
    section = ""
    for raw in (ROOT / ".git" / "config").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("["):
            section = line.strip("[]")
            continue
        if section != "core" or "=" not in line:
            continue
        key, value = (part.strip() for part in line.split("=", 1))
        if key == "hooksPath":
            configured = value.strip('"')
            break
    path = Path(configured) if configured else ROOT / ".git" / "hooks"
    return path if path.is_absolute() else ROOT / path


def _install(name: str, source: Path, hooks_dir: Path) -> None:
    target = hooks_dir / name
    if target.exists():
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = target.with_name(f"{target.name}.{stamp}.bak")
        shutil.copyfile(target, backup)
        print(f"backed up existing hook to {backup}")
    shutil.copyfile(source, target)
    target.chmod(0o755)
    print(f"installed {target}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uninstall", action="store_true")
    args = parser.parse_args()
    hooks_dir = hooks_directory()
    hooks_dir.mkdir(parents=True, exist_ok=True)
    sources = hook_sources()
    if args.uninstall:
        for name in sources:
            target = hooks_dir / name
            if target.exists():
                target.unlink()
                print(f"removed {target}")
        return
    for source in sources.values():
        if not source.is_file():
            raise SystemExit(f"missing tracked hook: {source}")
    for name, source in sources.items():
        _install(name, source, hooks_dir)


if __name__ == "__main__":
    main()
