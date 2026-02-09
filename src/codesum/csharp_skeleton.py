from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable
import re

def _get_parser():
    from tree_sitter_languages import get_parser

    return get_parser("c_sharp")


@dataclass
class MemberSymbol:
    name: str
    kind: str
    signature: str
    attributes: list[str] = field(default_factory=list)


@dataclass
class TypeSymbol:
    name: str
    kind: str
    namespace: str
    full_name: str
    attributes: list[str] = field(default_factory=list)
    members: list[MemberSymbol] = field(default_factory=list)
    bases: list[str] = field(default_factory=list)
    partial: bool = False


@dataclass
class FileSkeleton:
    path: Path
    namespace: str | None
    usings: list[str]
    types: list[TypeSymbol]
    skeleton_text: str


_COMMENT_BLOCK_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_COMMENT_LINE_RE = re.compile(r"^\s*//.*$", re.MULTILINE)


def _node_text(source: bytes, node) -> str:
    return source[node.start_byte : node.end_byte].decode("utf-8", errors="ignore")


def _clean_text(text: str) -> str:
    text = _COMMENT_BLOCK_RE.sub("", text)
    text = _COMMENT_LINE_RE.sub("", text)
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)


def _collect_attributes(node, source: bytes) -> list[str]:
    attributes: list[str] = []
    for child in node.children:
        if child.type == "attribute_list":
            attributes.append(_node_text(source, child).strip())
    return attributes


def _find_identifier(node, source: bytes) -> str:
    for child in node.children:
        if child.type == "identifier":
            return _node_text(source, child).strip()
    return ""


def _find_base_list(node, source: bytes) -> list[str]:
    for child in node.children:
        if child.type == "base_list":
            text = _node_text(source, child)
            parts = [part.strip() for part in text.lstrip(":").split(",")]
            return [part for part in parts if part]
    return []


def _signature_without_body(node, source: bytes) -> str:
    body_nodes = {"block", "arrow_expression_clause", "accessor_list"}
    cut_byte = None
    for child in node.children:
        if child.type in body_nodes:
            cut_byte = child.start_byte
            break
    if cut_byte is None:
        return _node_text(source, node).strip()
    head = source[node.start_byte : cut_byte].decode("utf-8", errors="ignore").strip()
    return f"{head} {{ … }}"


def _walk_types(node, source: bytes, namespace: str, types: list[TypeSymbol]) -> None:
    type_nodes = {
        "class_declaration": "class",
        "struct_declaration": "struct",
        "record_declaration": "record",
        "interface_declaration": "interface",
        "enum_declaration": "enum",
    }
    member_nodes = {
        "method_declaration": "method",
        "constructor_declaration": "constructor",
        "property_declaration": "property",
    }

    if node.type in type_nodes:
        name = _find_identifier(node, source)
        bases = _find_base_list(node, source)
        attrs = _collect_attributes(node, source)
        partial = any(child.type == "partial" for child in node.children)
        full_name = f"{namespace}.{name}" if namespace else name
        type_symbol = TypeSymbol(
            name=name,
            kind=type_nodes[node.type],
            namespace=namespace,
            full_name=full_name,
            attributes=attrs,
            bases=bases,
            partial=partial,
        )
        for child in node.children:
            if child.type in member_nodes:
                member_name = _find_identifier(child, source)
                signature = _signature_without_body(child, source)
                member_attrs = _collect_attributes(child, source)
                type_symbol.members.append(
                    MemberSymbol(
                        name=member_name,
                        kind=member_nodes[child.type],
                        signature=signature,
                        attributes=member_attrs,
                    )
                )
        types.append(type_symbol)

    for child in node.children:
        _walk_types(child, source, namespace, types)


def _find_namespaces(root, source: bytes) -> list[tuple[str, list]]:
    namespaces: list[tuple[str, list]] = []
    for child in root.children:
        if child.type == "namespace_declaration":
            name_node = child.child_by_field_name("name")
            name = _node_text(source, name_node).strip() if name_node else ""
            namespaces.append((name, child.children))
        elif child.type == "file_scoped_namespace_declaration":
            name_node = child.child_by_field_name("name")
            name = _node_text(source, name_node).strip() if name_node else ""
            namespaces.append((name, child.children))
    return namespaces


def extract_skeleton(path: Path) -> FileSkeleton:
    source = path.read_bytes()
    parser = _get_parser()
    tree = parser.parse(source)
    root = tree.root_node

    usings: list[str] = []
    for child in root.children:
        if child.type == "using_directive":
            usings.append(_node_text(source, child).strip())
    usings = sorted(set(usings))

    namespaces = _find_namespaces(root, source)
    types: list[TypeSymbol] = []
    skeleton_lines: list[str] = []

    if namespaces:
        for namespace, nodes in namespaces:
            skeleton_lines.append(f"namespace {namespace}")
            skeleton_lines.append("{")
            namespace_types: list[TypeSymbol] = []
            for node in nodes:
                _walk_types(node, source, namespace, namespace_types)
            for type_symbol in namespace_types:
                skeleton_lines.extend(_format_type(type_symbol, indent="  "))
            skeleton_lines.append("}")
            types.extend(namespace_types)
    else:
        namespace = ""
        _walk_types(root, source, namespace, types)
        for type_symbol in types:
            skeleton_lines.extend(_format_type(type_symbol, indent=""))

    skeleton_text = _clean_text("\n".join(skeleton_lines))
    return FileSkeleton(
        path=path,
        namespace=namespaces[0][0] if namespaces else None,
        usings=usings,
        types=types,
        skeleton_text=skeleton_text,
    )


def _format_type(type_symbol: TypeSymbol, indent: str) -> list[str]:
    lines: list[str] = []
    for attr in type_symbol.attributes:
        lines.append(f"{indent}{attr}")
    base_clause = f" : {', '.join(type_symbol.bases)}" if type_symbol.bases else ""
    lines.append(f"{indent}{type_symbol.kind} {type_symbol.name}{base_clause}")
    lines.append(f"{indent}{{")
    for member in type_symbol.members:
        for attr in member.attributes:
            lines.append(f"{indent}  {attr}")
        lines.append(f"{indent}  {member.signature}")
    lines.append(f"{indent}}}")
    return lines


def extract_skeletons(paths: Iterable[Path]) -> list[FileSkeleton]:
    return [extract_skeleton(path) for path in paths]
