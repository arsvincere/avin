# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

SRC_DIR = Path("avin")
MYPY_STUB_DIR = Path("tmp/Google/.stub_mypy/avin")
OUT_CODE_DIR = Path("tmp/Google/code")
OUT_STUB_DIR = Path("tmp/Google/stub")
HEADER_LINES = 3


def strip_banner(text: str) -> str:
    lines = text.splitlines()
    if len(lines) >= HEADER_LINES and lines[0].startswith("# ┌─"):
        lines = lines[HEADER_LINES:]
        while lines and not lines[0].strip():
            lines.pop(0)
    return "\n".join(lines).rstrip()


def collect_files(root: Path, suffix: str) -> list[Path]:
    files: list[Path] = []
    for path in sorted(root.rglob(f"*{suffix}")):
        if "__pycache__" in path.parts:
            continue
        if path.stat().st_size == 0:
            continue
        files.append(path)
    return files


def render_markdown(
    files: list[Path],
    strip_from: Path,
    replace_to: Path,
    display_suffix: str,
) -> str:
    chunks: list[str] = []
    for path in files:
        raw_text = path.read_text(encoding="utf-8")
        code = strip_banner(raw_text)
        if not code:
            continue
        rel = path.relative_to(strip_from)
        header_path = (
            (replace_to / rel).with_suffix(display_suffix).as_posix()
        )
        chunks.append(f"### {header_path}\n\n```python\n{code}\n```")
    return "\n\n".join(chunks) + "\n"


def pack_layer(
    src_root: Path,
    out_dir: Path,
    prefix: str,
    suffix: str,
) -> None:
    if not src_root.is_dir():
        raise FileNotFoundError(f"Directory not found: {src_root}")

    out_dir.mkdir(parents=True, exist_ok=True)

    for entry in sorted(src_root.iterdir()):
        if not entry.is_dir() or entry.name.startswith("__"):
            continue

        files = collect_files(entry, suffix)
        if not files:
            continue

        content = render_markdown(
            files=files,
            strip_from=src_root,
            replace_to=SRC_DIR,
            display_suffix=suffix,
        )
        out_file = out_dir / f"{prefix}{entry.name}.md"
        out_file.write_text(content, encoding="utf-8")
        print(f"Created {out_file} ({len(files)} files)")


def main() -> None:
    print(":: creating code packs")
    pack_layer(
        src_root=SRC_DIR,
        out_dir=OUT_CODE_DIR,
        prefix="",
        suffix=".py",
    )
    # print(":: creating stub packs")
    # pack_layer(
    #     src_root=MYPY_STUB_DIR,
    #     out_dir=OUT_STUB_DIR,
    #     prefix="_stub_",
    #     suffix=".pyi",
    # )
    # shutil.rmtree("tmp/Google/.stub_mypy", ignore_errors=True)


if __name__ == "__main__":
    main()
