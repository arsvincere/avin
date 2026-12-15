# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

set shell := ["bash", "-uc"]
python_version := "3.14"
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
hooks:
    chmod +x script/hooks/commit-msg
    git config core.hooksPath script/hooks

# Install T-Bank SDK from custom registry
[group('Prepare')]
tbank: venv
    uv pip install t-tech-investments==1.49.2 \
        --allow-insecure-host opensource.tbank.ru \
        --extra-index-url \
        https://opensource.tbank.ru/api/v4/projects/238/packages/pypi/simple

# Regenerate PySide6 stubs with snake_case support
[group('Prepare')]
gen-stubs: venv
    uv run pyside6-genpyi QtCore QtGui QtWidgets --feature snake_case

# Install AVIN with dev dependencies
[group('Prepare')]
install-dev: venv cache
    mkdir -p .cache
    uv sync --group dev --inexact
    just tbank
    just gen-stubs

# Check development environment
[group('Prepare')]
doctor:
    python3 script/doctor.py

# ----------------------------------------------------------------------------
# Code
# ----------------------------------------------------------------------------

# Sort imports
[group('Code')]
imports:
    uv run ruff check --select I --fix avin tests

# Format code
[group('Code')]
fmt:
    uv run ruff format avin tests

# Ruff linter
[group('Code')]
lint:
    uv run ruff check avin tests

# Check spelling
[group('Code')]
spell:
    uv run typos

# Run basedpyright type check
[group('Code')]
type:
    uv run basedpyright avin tests

# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------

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
# Bench
# ----------------------------------------------------------------------------

# Bench build footprint from ticks
[group('Bench')]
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
    rm -rf *.egg-info
    rm -rf .cache
    rm -rf .coverage
    rm -rf .mypy_cache
    rm -rf .pytest_cache
    rm -rf .ruff_cache
    rm -rf build
    rm -rf coverage.xml
    rm -rf dist
    rm -rf htmlcov
    rm -rf tmp/avin.zip
    rm -rf tmp/cov.txt
    rm -rf tmp/pre.txt

# Remove caches and .venv
[group('Project')]
clean-all:
    just clean
    rm -rf {{venv}}/

# Create avin.zip from HEAD
[group('Project')]
archive:
    git archive --format zip HEAD -o tmp/avin.zip
