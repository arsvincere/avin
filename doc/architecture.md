# AVIN Architecture

```text
avin        - public package interface (only re-exports)

app         - main CLI entry point, modular GUI applications, shared widgets

tool        - autonomous headless trading tools: terminal, trader, tester, scanner
runtime     - stateful execution layout: kernel, state, engines
service     - stateless internal operations and storage orchestration

gateway     - historical market data, broker and crypto exchange adapters
storage     - persistence backends, storage layout and data access
workspace   - workspace dirs, configuration, secrets and logging

indicator   - custom technical & quantitative indicators
domain      - pure market and trading models, commands and events
core        - foundational primitives: message bus, data structures, math, formatting
```

# Dependency rules

## Simplified hierarchy

```text
avin
↓
app
↓
tool
↓
runtime
↓
service
↓
workspace / storage / gateway
↓
indicator
↓
domain
↓
core
```

## Permissible dependency directions

```text
avin        -> any

app         -> core domain indicator tool

tool        -> core domain indicator runtime
runtime     -> core domain indicator service
service     -> core domain indicator workspace storage gateway

gateway     -> core domain
storage     -> core domain
workspace   -> core domain

indicator   -> core domain
domain      -> core
core        ->
```

# Asset

```text
InstrumentId            - identity (Exchange + Category + Ticker)
↓
InstrumentInfo          - venue and reference data
↓
Share Future Spot ...   - concrete types, mutable runtime container for loaded data
↓
AnyAsset                - union for all tradable instrument kind
```
