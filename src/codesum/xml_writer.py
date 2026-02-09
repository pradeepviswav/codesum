from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import xml.etree.ElementTree as ET

from codesum.csproj import CsprojMetadata
from codesum.csharp_skeleton import FileSkeleton
from codesum.ranking import RankingResult


@dataclass
class RepoMetadata:
    root: Path
    tool_version: str
    budget: int
    no_rank: bool


def _text_element(parent: ET.Element, tag: str, text: str | None) -> ET.Element:
    element = ET.SubElement(parent, tag)
    element.text = text or ""
    return element


def _append_tree(parent: ET.Element, paths: list[str]) -> None:
    tree_el = ET.SubElement(parent, "tree")
    for path in paths:
        entry = ET.SubElement(tree_el, "entry")
        entry.set("path", path)


def _append_projects(parent: ET.Element, sln_projects: dict[str, list[str]], csproj_metadata: list[CsprojMetadata]) -> None:
    projects_el = ET.SubElement(parent, "projects")
    for sln_path, projects in sln_projects.items():
        sln_el = ET.SubElement(projects_el, "solution")
        sln_el.set("path", sln_path)
        for project_path in projects:
            proj_el = ET.SubElement(sln_el, "project")
            proj_el.set("path", project_path)

    for metadata in csproj_metadata:
        csproj_el = ET.SubElement(projects_el, "csproj")
        csproj_el.set("path", metadata.path.as_posix())
        tf_el = ET.SubElement(csproj_el, "targetFrameworks")
        for tf in metadata.target_frameworks:
            _text_element(tf_el, "targetFramework", tf)
        packages_el = ET.SubElement(csproj_el, "packageReferences")
        for package in metadata.package_references:
            pkg_el = ET.SubElement(packages_el, "package")
            pkg_el.set("name", package.name)
            if package.version:
                pkg_el.set("version", package.version)
        refs_el = ET.SubElement(csproj_el, "projectReferences")
        for project_ref in metadata.project_references:
            ref_el = ET.SubElement(refs_el, "project")
            ref_el.set("path", project_ref.path)


def _append_rankings(parent: ET.Element, ranking: RankingResult) -> None:
    rankings_el = ET.SubElement(parent, "rankings")
    files_el = ET.SubElement(rankings_el, "files")
    for path, score in sorted(ranking.file_scores.items(), key=lambda item: item[1], reverse=True):
        entry = ET.SubElement(files_el, "file")
        entry.set("path", path)
        entry.set("score", f"{score:.6f}")
    types_el = ET.SubElement(rankings_el, "types")
    for name, score in sorted(ranking.type_scores.items(), key=lambda item: item[1], reverse=True):
        entry = ET.SubElement(types_el, "type")
        entry.set("name", name)
        entry.set("score", f"{score:.6f}")


def _append_files(parent: ET.Element, skeletons: list[FileSkeleton], root: Path) -> None:
    files_el = ET.SubElement(parent, "files")
    for skeleton in skeletons:
        file_el = ET.SubElement(files_el, "file")
        file_el.set("path", skeleton.path.relative_to(root).as_posix())
        usings_el = ET.SubElement(file_el, "usings")
        for using in skeleton.usings:
            _text_element(usings_el, "using", using)
        skeleton_el = ET.SubElement(file_el, "skeleton")
        skeleton_el.text = skeleton.skeleton_text


def write_xml(
    out_path: Path,
    metadata: RepoMetadata,
    tree_paths: list[str],
    sln_projects: dict[str, list[str]],
    csproj_metadata: list[CsprojMetadata],
    ranking: RankingResult | None,
    skeletons: list[FileSkeleton],
) -> None:
    repo_el = ET.Element("repo")
    meta_el = ET.SubElement(repo_el, "meta")
    _text_element(meta_el, "generated_at", datetime.now(timezone.utc).isoformat())
    _text_element(meta_el, "tool_version", metadata.tool_version)
    _text_element(meta_el, "root", metadata.root.as_posix())
    _text_element(meta_el, "budget", str(metadata.budget))
    _text_element(meta_el, "ranking", "disabled" if metadata.no_rank else "enabled")

    _append_tree(repo_el, tree_paths)
    _append_projects(repo_el, sln_projects, csproj_metadata)
    if ranking is not None:
        _append_rankings(repo_el, ranking)
    _append_files(repo_el, skeletons, metadata.root)

    tree = ET.ElementTree(repo_el)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tree.write(out_path, encoding="utf-8", xml_declaration=True)

