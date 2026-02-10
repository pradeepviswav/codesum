from pathlib import Path

from codesum.discovery import DiscoverySettings, discover_files


def test_discovery_respects_codesumignore(tmp_path: Path) -> None:
    (tmp_path / ".codesumignore").write_text("ignored.cs\n", encoding="utf-8")
    (tmp_path / "Program.cs").write_text("class Program {}", encoding="utf-8")
    (tmp_path / "ignored.cs").write_text("class Ignored {}", encoding="utf-8")

    settings = DiscoverySettings(root=tmp_path)
    files = discover_files(settings)

    assert [path.name for path in files] == ["Program.cs"]

