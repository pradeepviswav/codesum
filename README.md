# codesum

`codesum` generates an “LLM context pack” for large C# (.NET) codebases. It scans the repository, extracts project metadata, builds a compact syntax-aware skeleton for `.cs` files, and emits a deterministic XML summary.

## Install

```bash
python -m pip install -e .
```

## Usage

Generate the XML pack (default output is `code-summary.xml`):

```bash
python -m codesum pack --root . --out code-summary.xml --budget 8000
```

### Options

* `--include-glob` / `--exclude-glob`: Additional include/exclude patterns (gitwildmatch).
* `--format xml|md`: XML is implemented; `md` is stubbed in this MVP.
* `--no-rank`: Skip PageRank and include all skeletons.

## What it outputs

The XML format is:

```xml
<repo>
  <meta>...</meta>
  <tree>...</tree>
  <projects>...</projects>
  <rankings>...</rankings>
  <files>
    <file path="...">
      <usings>...</usings>
      <skeleton>...</skeleton>
    </file>
  </files>
</repo>
```

## Tree-sitter setup

`codesum` uses `tree_sitter_languages` to load the C# grammar, which avoids manual compilation in most environments. If your environment cannot load prebuilt languages, install the C# grammar and configure `tree_sitter` accordingly.

## Development

Run tests:

```bash
pytest
```

