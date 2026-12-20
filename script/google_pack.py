# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

SRC_DIR = Path("avin")
OUT_DIR = Path("tmp/Google")
HEADER_LINES = 3


def strip_banner(text: str) -> str:
    lines = text.splitlines()
    if len(lines) >= HEADER_LINES and lines[0].startswith("# ┌─"):
        lines = lines[HEADER_LINES:]
        while lines and not lines[0].strip():
            lines.pop(0)
    return "\n".join(lines).rstrip()


def collect_py_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(root.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        if path.stat().st_size == 0:
            continue
        files.append(path)
    return files


def render_markdown(files: list[Path]) -> str:
    chunks: list[str] = []
    for path in files:
        rel_path = path.as_posix()
        raw_text = path.read_text(encoding="utf-8")
        code = strip_banner(raw_text)
        if not code:
            continue
        chunks.append(f"# {rel_path}\n\n```python\n{code}\n```")
    return "\n\n".join(chunks) + "\n"


def main() -> None:
    if not SRC_DIR.is_dir():
        raise FileNotFoundError(f"Directory not found: {SRC_DIR}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old_md in OUT_DIR.glob("*.md"):
        old_md.unlink()

    root_init = SRC_DIR / "__init__.py"
    if root_init.is_file() and root_init.stat().st_size > 0:
        content = render_markdown([root_init])
        (OUT_DIR / "avin.md").write_text(content, encoding="utf-8")

    for entry in sorted(SRC_DIR.iterdir()):
        if not entry.is_dir() or entry.name.startswith("__"):
            continue

        py_files = collect_py_files(entry)
        if not py_files:
            continue

        content = render_markdown(py_files)
        out_file = OUT_DIR / f"{entry.name}.md"
        out_file.write_text(content, encoding="utf-8")
        print(f"Created {out_file} ({len(py_files)} files)")


if __name__ == "__main__":
    main()
