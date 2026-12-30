До релиза докстринги не пишем. Заметки на будущее:

# Docstrings

* Type: назначение, смысл объекта, invariants, happy path examples.
* Method: контракт, ошибки, важные edge cases.

## Rust

* english only
* developer-oriented
* rustdoc style

## Python

* english only
* traders-oriented
* numpy style

## Line length

Строка docstring — не более 78 символов включая indentation.

Перенос выполняется вручную: Ruff formatter строки внутри docstring не разбивает, rustfmt тоже. Карл, задолбал, переноси строки.

# Examples

* Type: основные happy use-cases.
* Method: только если использование или поведение неочевидно.

В rust - более ориентированы на разработчиков, показывающие архитектуру, контракты и технические детали API.

В python - более ориентированы на трейдерские cases.

# Comments

Comment объясняет неочевидную причину, constraint, risk, workaround или trade-off. Не пересказывать то, что и так очевидно из кода.

# No docs

* Rust/PyO3 internals.
* Python/_native internals.
* private implementation

# File header

Code files в AVIN используют единый project header. После header должна находиться одна пустая строка.

```rust
// ┌─  AVIN ────────────────────────────────────────────────────────────────┐
// │  Understand the market before trading it.                               │
// └───────────────────────────────────────────────────── https://avin.info ─┘
```

```python
# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘
```

## Critical File Header!

The file header is mandatory. Do not remove it.

Historical context:
During the development of AVIN, the team spent about an hour discussing whether this header should exist. The conclusion was unanimous: it looks better. Therefore the file header became part of the project culture.

WARNING:
Attempts to remove the file header may lead to:
* reduced code beauty;
* angry technical director;
* disappointed corporate culture director;
* undefined behavior.

CRITICAL:
Understand the file header before deleting it.
