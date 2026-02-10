from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import networkx as nx

from codesum.csharp_skeleton import FileSkeleton


@dataclass
class RankingResult:
    file_scores: dict[str, float]
    type_scores: dict[str, float]


def build_graph(skeletons: Iterable[FileSkeleton]) -> nx.DiGraph:
    graph = nx.DiGraph()
    for skeleton in skeletons:
        file_node = f"file:{skeleton.path.as_posix()}"
        graph.add_node(file_node, kind="file", name=skeleton.path.as_posix())
        for type_symbol in skeleton.types:
            type_node = f"type:{type_symbol.full_name}"
            graph.add_node(type_node, kind="type", name=type_symbol.full_name)
            graph.add_edge(file_node, type_node, kind="contains")
            for member in type_symbol.members:
                member_node = f"member:{type_symbol.full_name}.{member.name}"
                graph.add_node(member_node, kind="member", name=member.name)
                graph.add_edge(type_node, member_node, kind="contains")
            for base in type_symbol.bases:
                base_node = f"type:{base}"
                graph.add_node(base_node, kind="type", name=base)
                graph.add_edge(type_node, base_node, kind="inherits")
        for using in skeleton.usings:
            using_node = f"using:{using}"
            graph.add_node(using_node, kind="using", name=using)
            graph.add_edge(file_node, using_node, kind="using")
    return graph


def rank_skeletons(skeletons: Iterable[FileSkeleton]) -> RankingResult:
    graph = build_graph(skeletons)
    if graph.number_of_nodes() == 0:
        return RankingResult(file_scores={}, type_scores={})

    scores = nx.pagerank(graph)
    file_scores: dict[str, float] = {}
    type_scores: dict[str, float] = {}
    for node, score in scores.items():
        if node.startswith("file:"):
            file_scores[node.replace("file:", "", 1)] = score
        elif node.startswith("type:"):
            type_scores[node.replace("type:", "", 1)] = score
    return RankingResult(file_scores=file_scores, type_scores=type_scores)


def select_top_files(
    skeletons: list[FileSkeleton],
    ranking: RankingResult,
    budget: int,
) -> list[FileSkeleton]:
    if not ranking.file_scores:
        return skeletons
    ranked = sorted(
        skeletons,
        key=lambda skel: ranking.file_scores.get(skel.path.as_posix(), 0.0),
        reverse=True,
    )
    selected: list[FileSkeleton] = []
    remaining = budget
    for skeleton in ranked:
        cost = len(skeleton.skeleton_text)
        if remaining - cost < 0 and selected:
            break
        selected.append(skeleton)
        remaining -= cost
    return selected

