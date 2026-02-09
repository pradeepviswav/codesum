from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class SlnProject:
    name: str
    path: str


def parse_sln(path: Path) -> list[SlnProject]:
    projects: list[SlnProject] = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line.startswith("Project("):
            continue
        parts = line.split("=", 1)
        if len(parts) < 2:
            continue
        body = parts[1].strip()
        segments = [segment.strip().strip('"') for segment in body.split(",")]
        if len(segments) < 2:
            continue
        name = segments[0]
        proj_path = segments[1].replace("\\", "/")
        projects.append(SlnProject(name=name, path=proj_path))
    return projects

