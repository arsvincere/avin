# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

set shell := ["bash", "-uc"]
python_version := "3.13"
venv := ".venv"

# List of all commands
default:
    @just --list --unsorted \
        --list-heading $'\033[1mAVIN DEV COMMANDS\033[0m\n\n' \
        --list-prefix '  → '

# ----------------------------------------------------------------------------
# Prepare
# ----------------------------------------------------------------------------

# Create local cache dir
[group('Prepare')]
cache:
    mkdir -p .cache

# Create python venv if missing (.venv)
[group('Prepare')]
venv:
    @if [ ! -d "{{venv}}" ]; then \
        uv venv --python {{python_version}} {{venv}}; \
    fi

# Install git hooks
[group('Prepare')]
install-hooks:
    chmod +x script/hooks/commit-msg
    git config core.hooksPath script/hooks

# Install T-Bank SDK from custom registry
[group('Prepare')]
install-tbank: venv
    uv pip install t-tech-investments==1.49.2 \
        --allow-insecure-host opensource.tbank.ru \
        --extra-index-url \
        https://opensource.tbank.ru/api/v4/projects/238/packages/pypi/simple

# Regenerate PySide6 stubs with snake_case support
[group('Prepare')]
gen-stubs: venv
    uv run pyside6-genpyi QtCore QtGui QtWidgets --feature snake_case

# Install AVIN in editable mode
[group('Prepare')]
install: venv cache
    uv sync --no-dev --inexact

# Install AVIN with dev dependencies
[group('Prepare')]
install-dev: venv cache
    mkdir -p .cache
    @if [ -f /etc/NIXOS ]; then \
        nix-shell -p pkg-config cairo.dev gobject-introspection.dev glib.dev \
            libffi.dev fontconfig.dev freetype.dev libpng.dev pixman zlib.dev \
            libxcb.dev libX11.dev xorgproto \
            --run "uv sync --group dev --inexact"; \
    else \
        uv sync --group dev --inexact; \
    fi
    just install-tbank
    just get-stubs


# ----------------------------------------------------------------------------
# Code quality
# ----------------------------------------------------------------------------

# Fix imports
[group('Code quality')]
imports:
    uv run ruff check --select I --fix avin tests

# Format code
[group('Code quality')]
fmt:
    uv run ruff format avin tests

# Run ruff linter
[group('Code quality')]
lint:
    uv run ruff check avin tests

# Check spelling
[group('Code quality')]
spell:
    uv run typos

# Run basedpyright type check
[group('Code quality')]
type:
    uv run basedpyright avin

# Check private workspace
[group('Code quality')]
check-ws:
    uv run ruff check --select I --fix ws
    uv run ruff format ws
    uv run ruff check ws
    uv run basedpyright ws

# Check pytests
[group('Code quality')]
check-tests:
    uv run ruff check --select I --fix tests
    uv run ruff format tests
    uv run ruff check tests
    uv run basedpyright tests

# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------

# Run unit tests
[group('Tests')]
test:
    uv run pytest -m "not integration and not slow"

# Run one test file with stdout
[group('Tests')]
test-file file:
    uv run pytest "{{file}}" -s

# Run integration tests
[group('Tests')]
test-integration:
    uv run pytest -m integration

# Run slow tests
[group('Tests')]
test-slow:
    uv run pytest -m slow

# Run smoke tests
[group('Tests')]
test-smoke:
    uv run pytest -m smoke -q

# Run all tests
[group('Tests')]
test-all:
    uv run pytest tests

# ----------------------------------------------------------------------------
# Coverage
# ----------------------------------------------------------------------------

# Run test coverage for a specific submodule (e.g. just cov domain)
[group('Coverage')]
cov module:
    uv run pytest "tests/{{module}}" --cov="avin.{{module}}" \
        --cov-report=term-missing

# Run full test coverage
[group('Coverage')]
cov-all:
    uv run pytest --cov=avin --cov-report=term-missing


# ----------------------------------------------------------------------------
# Benchmarks
# ----------------------------------------------------------------------------

# Bench build footprint from ticks
[group('Benchmarks')]
bench-footprint:
    uv run python bench/footprint_builder.py

# ----------------------------------------------------------------------------
# Project
# ----------------------------------------------------------------------------

# Fix imports, format, lint, typecheck and test
[group('Project')]
pre-commit:
    just imports
    just fmt
    just lint
    just spell
    just type
    just test

# Remove caches
[group('Project')]
clean:
    uv run ruff clean || true
    rm -rf *.egg-info
    rm -rf .cache
    rm -rf .coverage
    rm -rf .mypy_cache
    rm -rf .pytest_cache
    rm -rf .ruff_cache
    rm -rf avin.zip
    rm -rf coverage.xml
    rm -rf htmlcov
    rm -rf build
    rm -rf dist

# Remove caches and .venv
[group('Project')]
clean-all:
    just clean
    rm -rf {{venv}}/

# Create avin.zip from HEAD
[group('Project')]
archive:
    git archive --format zip HEAD -o tmp/avin.zip

# Check development environment
[group('Project')]
doctor:
    python3 script/doctor.py
