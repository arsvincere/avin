# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import subprocess
from pathlib import Path

import msgspec
import tomli as tomllib

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
VENV_BIN = VENV / "bin"
VENV_PYTHON = VENV_BIN / "python"
CACHE = ROOT / ".cache"
PYPROJECT = ROOT / "pyproject.toml"

GREEN = "\033[32m"
RED = "\033[31m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"


def main() -> int:
    checks = [
        directory_check(".cache", CACHE),
        directory_check(".venv", VENV),
        pyproject_check(),
        system_command_check("system python", ["python3", "--version"]),
        system_command_check("venv python", [str(VENV_PYTHON), "--version"]),
        system_command_check("uv", ["uv", "--version"]),
        system_command_check("just", ["just", "--version"]),
        system_command_check("git", ["git", "--version"]),
        venv_command_check("ruff"),
        venv_command_check("import-linter"),
        venv_command_check("deptry"),
        venv_command_check("typos"),
        venv_command_check("basedpyright"),
        venv_command_check("mypy"),
        venv_command_check("pytest"),
        venv_import_check("avin"),
        venv_import_check("polars"),
        venv_import_check("t_tech"),
        venv_import_check("PySide6"),
    ]

    print_header()

    for check in checks:
        print_check(check)

    print()

    failed = [check for check in checks if not check.ok]

    if failed:
        print(f"{RED}{BOLD}AVIN environment is broken.{RESET}")
        print("Margin call on your .venv!")
        return 1

    print(f"{GREEN}{BOLD}AVIN environment is ready.{RESET}")
    print("Bullish .venv — go long on code, no stop-loss needed!")
    return 0


class Check(msgspec.Struct):
    name: str
    ok: bool
    detail: str


def print_header() -> None:
    print()
    print(f"{BOLD}AVIN DOCTOR{RESET}")
    print("Debug your environment before debugging your code.")
    print()


def print_check(check: Check) -> None:
    mark = f"{GREEN}✓{RESET}" if check.ok else f"{RED}✗{RESET}"
    detail = f"{DIM}{check.detail}{RESET}" if check.detail else ""

    print(f"  {mark} {check.name:<18} {detail}")


def directory_check(name: str, path: Path) -> Check:
    if path.is_dir():
        return Check(name=name, ok=True, detail="directory exists")

    return Check(name=name, ok=False, detail="missing")


def pyproject_check() -> Check:
    if not PYPROJECT.exists():
        return Check(name="pyproject.toml", ok=False, detail="missing")

    try:
        _ = tomllib.loads(PYPROJECT.read_text())
    except tomllib.TOMLDecodeError as e:
        return Check(name="pyproject.toml", ok=False, detail=str(e))

    return Check(name="pyproject.toml", ok=True, detail="valid TOML")


def system_command_check(name: str, cmd: list[str]) -> Check:
    ok, detail = run(cmd)
    return Check(name=name, ok=ok, detail=detail)


def venv_command_check(
    name: str,
    args: list[str] | None = None,
) -> Check:
    bin_path = VENV_BIN / name
    if not bin_path.exists():
        return Check(
            name=name,
            ok=False,
            detail=f"{name} missing in .venv/bin",
        )

    ok, detail = run([str(bin_path), *(args or ["--version"])])
    return Check(name=name, ok=ok, detail=detail)


def venv_import_check(module: str) -> Check:
    if not VENV_PYTHON.exists():
        return Check(
            name=module,
            ok=False,
            detail=".venv python missing",
        )

    code = (
        "import importlib.util; "
        f"raise SystemExit(0 if importlib.util.find_spec({module!r}) else 1)"
    )

    ok, _ = run([str(VENV_PYTHON), "-c", code])

    return Check(
        name=module,
        ok=ok,
        detail="import ok" if ok else "import failed",
    )


def run(cmd: list[str]) -> tuple[bool, str]:
    try:
        result = subprocess.run(  # noqa
            cmd,
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except FileNotFoundError:
        return False, "not found"

    output = result.stdout.strip() or result.stderr.strip()
    first_line = output.splitlines()[0] if output else ""

    return result.returncode == 0, first_line


if __name__ == "__main__":
    raise SystemExit(main())
