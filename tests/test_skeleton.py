from pathlib import Path

import importlib.util
import pytest

if importlib.util.find_spec("tree_sitter_languages") is None:
    pytest.skip("tree_sitter_languages not installed", allow_module_level=True)

from codesum.csharp_skeleton import extract_skeleton


def test_extract_skeleton_basic(tmp_path: Path) -> None:
    content = """using System;
namespace Demo;
[Serializable]
public partial class Widget : IDisposable
{
    [Obsolete]
    public void Run(int count) { Console.WriteLine(count); }
    public int Size { get; set; }
}
"""
    path = tmp_path / "Widget.cs"
    path.write_text(content, encoding="utf-8")

    skeleton = extract_skeleton(path)

    assert "namespace Demo" in skeleton.skeleton_text
    assert "class Widget : IDisposable" in skeleton.skeleton_text
    assert "void Run(int count) { … }" in skeleton.skeleton_text
    assert "int Size { … }" in skeleton.skeleton_text
