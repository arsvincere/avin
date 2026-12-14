# AVIN Architecture

```text
avin        - public package interface (re-exports only)

app         - main CLI entry point, modular GUI applications, shared widgets

platform    - headless trading toolkit & online/offline nodes
runtime     - stateful execution environment: host, kernel, state, engines
service     - stateless internal operations and storage orchestration

storage     - persistence backends, storage layout and data access
transport   - broker/exchange ports, historical market data providers
workspace   - workspace dirs, configuration, secrets and logging

feature     - custom market models, factors, metrics, TA indicators
domain      - pure market and trading models, commands, events, contracts
core        - foundational primitives: bus, cache, id, math, formats
```

# Dependency rules

```text
avin
 
app
 
platform
 
runtime
 
service
 
workspace | transport | storage
 
feature
 
domain
 
core
```

# Flows

```text
User commands   Inbox   Kernel   Bus   Engine   State   Port     net

Market events   Port    Kernel   Bus   Engine   State   Outbox   app
```

# Asset

```text
Symbol                - exchange listing key 'Exchange.Category.Ticker'
                       paired with Venue in orders, fills, and positions
InstrumentId          - provider-scoped identity 'Provider:Symbol'
                       needed because market data and specs differ by provider
InstrumentInfo        - InstrumentId + reference metadata: name, currency,
                       price/quantity steps, and raw provider payload
Spot, Perpetual, ...  - concrete asset types, mutable runtime containers
                       for loaded market data (charts, ticks, etc.)
AnyAsset              - type union of all tradable asset classes
```
