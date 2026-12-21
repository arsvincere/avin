# AVIN Architecture

```text
avin        - public package interface (only re-exports)

app         - main CLI entry point, modular GUI applications, shared widgets

tool        - headless trading tools: terminal, trader, tester, scanner
runtime     - stateful execution layout: kernel, state, engines
service     - stateless internal operations and storage orchestration

gateway     - historical market data, broker/exchange adapters
storage     - persistence backends, storage layout and data access
workspace   - workspace dirs, configuration, secrets and logging

indicator   - custom technical & quantitative indicators
domain      - pure market and trading models, commands and events
core        - foundational primitives: message bus, data structures, math
```

# Dependency rules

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
