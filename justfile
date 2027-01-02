# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

set shell := ["bash", "-uc"]
python_version := "3.14"
venv := ".venv"

# List of all commands
[private]
default:
    @just --list --unsorted \
        --list-heading $'{{BOLD+RED}}AVIN Dev commands:{{NORMAL}}\n\n' \
        --list-prefix '   '

# ── Prepare ─────────────────────────────────────────────────────────────────

# Create python venv if missing (.venv)
[group('Prepare')]
venv:
    mkdir -p .cache
    @if [ ! -d "{{venv}}" ]; then \
        uv venv --python {{python_version}} {{venv}}; \
    fi

# Install requirements
[group('Prepare')]
requirements: venv
    uv sync --group dev --inexact

# Install T-Bank SDK from custom registry
[group('Prepare')]
tbank: venv
    uv pip install t-tech-investments==1.49.2 \
        --allow-insecure-host opensource.tbank.ru \
        --extra-index-url \
        https://opensource.tbank.ru/api/v4/projects/238/packages/pypi/simple

# Install git hooks
[group('Prepare')]
hooks:
    chmod +x script/hooks/commit-msg
    git config core.hooksPath script/hooks

# Regenerate PySide6, PySide6QtAds and pyqtgraph stubs
[group('Prepare')]
stubs: venv
    mkdir -p .cache/typings
    uv run pyside6-genpyi QtCore QtGui QtWidgets QtSvg
    uv run python -c "import builtins, importlib.util, logging, PySide6; \
        from pathlib import Path; \
        from types import SimpleNamespace; \
        from PySide6.support.signature.lib.pyi_generator import generate_pyi; \
        builtins.PySide6 = PySide6; \
        spec = importlib.util.find_spec('PySide6QtAds.PySide6QtAds'); \
        assert spec and spec.origin; \
        p = Path(spec.origin); \
        opts = SimpleNamespace(logger=logging.getLogger('generate_pyi'), \
        is_ci=False, _pyside_call=False, quiet=False); \
        generate_pyi(str(p), p.parent, opts); \
        (p.parent / '__init__.pyi').write_text( \
        (p.parent / '__init__.py').read_text())"
    uv run basedpyright --createstub pyqtgraph

# Check development environment
[group('Prepare')]
doctor:
    python script/doctor.py

# ── Code ────────────────────────────────────────────────────────────────────

# Sort imports (ruff)
[group('Code')]
imports:
    uv run ruff check --select I --fix avin tests

# Format code (ruff)
[group('Code')]
fmt:
    uv run ruff format avin tests

# Check code style (ruff)
[group('Code')]
lint:
    uv run ruff check avin tests

# Check layers contracts (import-linter)
[group('Code')]
layers:
    uv run lint-imports --show-timings

# Check dependencies (deptry)
[group('Code')]
deps:
    uv run deptry .

# Check spelling (typos)
[group('Code')]
spell:
    uv run typos

# Check types (basedpyright)
[group('Code')]
type:
    uv run basedpyright avin

# ── Tests ───────────────────────────────────────────────────────────────────

# Run unit tests
[group('Tests')]
test:
    uv run pytest -m "not slow"

# Run slow tests
[group('Tests')]
test-slow:
    uv run pytest -m slow

# Run all tests
[group('Tests')]
test-all:
    uv run pytest tests

# Run test coverage for a specific submodule (e.g. just cov domain)
[group('Tests')]
cov module:
    uv run pytest "tests/{{module}}" --cov="avin.{{module}}" \
        --cov-report=term-missing

# Run full test coverage
[group('Tests')]
cov-all:
    uv run pytest --cov=avin --cov-report=term-missing

# ── Project ─────────────────────────────────────────────────────────────────

# Check all code quality
[group('Project')]
pre-commit:
    just imports
    just fmt
    just lint
    just layers
    just deps
    just spell
    just type
    just test

# Build package
[group('Project')]
build: pre-commit
    rm -rf dist/
    uv build

# Install AVIN with dev dependencies
[group('Project')]
install-dev: venv
    just requirements
    just tbank
    just stubs
    just doctor

# Install release in ~/.local/bin/avin & workspace
[group('Project')]
install: build
    uv tool install --from dist/*.whl arsvincere --force --reinstall
    uv pip install \
        --python "/home/alex/project/trading/.venv" \
        --force-reinstall dist/*.whl

# Publish package release on PyPI
[group('Project')]
publish: build
    uv publish --token "$(< ~/.pypi_token)"

# Remove caches
[group('Project')]
clean:
    rm -rf .cache
    rm -rf .grimp_cache
    rm -rf .import_linter_cache
    rm -rf .mypy_cache
    rm -rf .pytest_cache
    rm -rf .ruff_cache
    rm -rf dist
    rm -rf tmp/avin.zip
    rm -rf tmp/cov.txt
    rm -rf tmp/pre.txt

# Remove caches and .venv
[group('Project')]
clean-all:
    just clean
    rm -rf {{venv}}/

# Build code and stubs pack for Google Notebook
[group('Project')]
pack:
    rm -rf tmp/Google/*
    # uv run --with mypy stubgen avin -o tmp/Google/.stub_mypy
    uv run python script/google_pack.py
