from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator

import pathspec


DEFAULT_EXCLUDES = {
    ".git",
    "bin",
    "obj",
    "packages",
    ".vs",
    ".idea",
    ".vscode",
}

INCLUDE_EXTENSIONS = {".sln", ".csproj", ".cs"}


@dataclass(frozen=True)
class DiscoverySettings:
    root: Path
    include_globs: tuple[str, ...] = ()
    exclude_globs: tuple[str, ...] = ()


def _load_ignore_file(path: Path) -> list[str]:
    if not path.exists():
        return []
    return [line.strip("\n") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def build_pathspec(root: Path, include_globs: Iterable[str], exclude_globs: Iterable[str]) -> pathspec.PathSpec:
    patterns: list[str] = []
    patterns.extend(_load_ignore_file(root / ".gitignore"))
    patterns.extend(_load_ignore_file(root / ".codesumignore"))
    patterns.extend(exclude_globs)
    return pathspec.PathSpec.from_lines("gitwildmatch", patterns)


def should_include(path: Path, root: Path, includes: Iterable[str], ignores: pathspec.PathSpec) -> bool:
    rel = path.relative_to(root)
    rel_posix = rel.as_posix()
    if any(part in DEFAULT_EXCLUDES for part in rel.parts):
        return False
    if ignores.match_file(rel_posix):
        return False
    if path.is_dir():
        return False
    if path.suffix.lower() not in INCLUDE_EXTENSIONS:
        return False
    if includes:
        include_spec = pathspec.PathSpec.from_lines("gitwildmatch", includes)
        return include_spec.match_file(rel_posix)
    return True


def discover_files(settings: DiscoverySettings) -> list[Path]:
    ignores = build_pathspec(settings.root, settings.include_globs, settings.exclude_globs)
    matches: list[Path] = []
    for current_root, dirs, files in os.walk(settings.root):
        current_path = Path(current_root)
        dirs[:] = [
            d for d in dirs if d not in DEFAULT_EXCLUDES and not ignores.match_file((current_path / d).relative_to(settings.root).as_posix())
        ]
        for file_name in files:
            candidate = current_path / file_name
            if should_include(candidate, settings.root, settings.include_globs, ignores):
                matches.append(candidate)
    return sorted(matches)


def build_tree(root: Path, files: Iterable[Path]) -> list[str]:
    paths = sorted({path.relative_to(root).as_posix() for path in files})
    return paths

