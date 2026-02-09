from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable
import xml.etree.ElementTree as ET


@dataclass
class PackageReference:
    name: str
    version: str | None = None


@dataclass
class ProjectReference:
    path: str


@dataclass
class CsprojMetadata:
    path: Path
    target_frameworks: list[str] = field(default_factory=list)
    package_references: list[PackageReference] = field(default_factory=list)
    project_references: list[ProjectReference] = field(default_factory=list)


def _split_frameworks(value: str | None) -> list[str]:
    if not value:
        return []
    return [entry.strip() for entry in value.split(";") if entry.strip()]


def parse_csproj(path: Path) -> CsprojMetadata:
    tree = ET.parse(path)
    root = tree.getroot()

    target_frameworks: list[str] = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag == "TargetFramework":
            target_frameworks.extend(_split_frameworks(elem.text))
        elif tag == "TargetFrameworks":
            target_frameworks.extend(_split_frameworks(elem.text))

    package_references: list[PackageReference] = []
    project_references: list[ProjectReference] = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag == "PackageReference":
            name = elem.attrib.get("Include") or elem.attrib.get("Update")
            if not name:
                continue
            version = elem.attrib.get("Version")
            if version is None:
                version_elem = elem.find("./Version")
                version = version_elem.text if version_elem is not None else None
            package_references.append(PackageReference(name=name, version=version))
        elif tag == "ProjectReference":
            include = elem.attrib.get("Include")
            if include:
                project_references.append(ProjectReference(path=include))

    return CsprojMetadata(
        path=path,
        target_frameworks=sorted(set(target_frameworks)),
        package_references=sorted(package_references, key=lambda ref: ref.name.lower()),
        project_references=sorted(project_references, key=lambda ref: ref.path.lower()),
    )


def parse_csproj_files(paths: Iterable[Path]) -> list[CsprojMetadata]:
    return [parse_csproj(path) for path in paths]

