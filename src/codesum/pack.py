from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codesum import __version__
from codesum.csproj import parse_csproj_files
from codesum.csharp_skeleton import extract_skeletons
from codesum.discovery import DiscoverySettings, build_tree, discover_files
from codesum.ranking import rank_skeletons, select_top_files
from codesum.sln import parse_sln
from codesum.xml_writer import RepoMetadata, write_xml


@dataclass
class PackResult:
    output_path: Path


def pack_repository(
    root: str,
    out_path: str,
    budget: int,
    include_globs: list[str] | None = None,
    exclude_globs: list[str] | None = None,
    fmt: str = "xml",
    no_rank: bool = False,
) -> PackResult:
    root_path = Path(root).resolve()
    out_path = Path(out_path).resolve()

    settings = DiscoverySettings(
        root=root_path,
        include_globs=tuple(include_globs or []),
        exclude_globs=tuple(exclude_globs or []),
    )
    files = discover_files(settings)
    tree_paths = build_tree(root_path, files)

    sln_files = [path for path in files if path.suffix.lower() == ".sln"]
    csproj_files = [path for path in files if path.suffix.lower() == ".csproj"]
    cs_files = [path for path in files if path.suffix.lower() == ".cs"]

    sln_projects: dict[str, list[str]] = {}
    for sln in sln_files:
        sln_projects[sln.relative_to(root_path).as_posix()] = [proj.path for proj in parse_sln(sln)]

    csproj_metadata = parse_csproj_files(csproj_files)
    skeletons = extract_skeletons(cs_files)

    ranking = None
    selected_skeletons = skeletons
    if not no_rank:
        ranking = rank_skeletons(skeletons)
        selected_skeletons = select_top_files(skeletons, ranking, budget)

    if fmt != "xml":
        raise ValueError("Only xml output is supported in this MVP.")

    write_xml(
        out_path=out_path,
        metadata=RepoMetadata(root=root_path, tool_version=__version__, budget=budget, no_rank=no_rank),
        tree_paths=tree_paths,
        sln_projects=sln_projects,
        csproj_metadata=csproj_metadata,
        ranking=ranking,
        skeletons=selected_skeletons,
    )
    return PackResult(output_path=out_path)

