from pathlib import Path

from codesum.csproj import parse_csproj


def test_parse_csproj_metadata(tmp_path: Path) -> None:
    content = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFrameworks>net7.0;net8.0</TargetFrameworks>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Newtonsoft.Json" Version="13.0.3" />
    <ProjectReference Include="..\\Library\\Library.csproj" />
  </ItemGroup>
</Project>
"""
    path = tmp_path / "App.csproj"
    path.write_text(content, encoding="utf-8")

    metadata = parse_csproj(path)

    assert metadata.target_frameworks == ["net7.0", "net8.0"]
    assert metadata.package_references[0].name == "Newtonsoft.Json"
    assert metadata.package_references[0].version == "13.0.3"
    assert metadata.project_references[0].path == "..\\Library\\Library.csproj"

