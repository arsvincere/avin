# Primary rule

Используется самое короткое имя, сохраняющее однозначный смысл в текущем контексте. Не добавлять в имя информацию, уже очевидную из module, type. Более длинное имя используется только для устранения реальной неоднозначности.

# Уточнение имён по мере углубления

Стараться сохранять простые предметные имена на верхнем уровне API и добавлять техническую конкретику только по мере углубления во внутренние слои системы. Пример:

```text
Service -> DataService -> DataDownloadResult
Storage -> WatchlistStorage
Terminal -> TerminalActor
```

# Ranges

Использовать установленную семантику пар имен, не переопределяя ее локально.

```text
[begin, end)    - полуоткрытый диапазон
[from, till]    - закрытый диапазон
[start, finish] - закрытый диапазон
[low, high]     - закрытый диапазон
```

# Abbreviations

Устоявшиеся в ходе разработки сокращения:

```text
iid  - Instrument ID
i    - Instrument info
dt   - datetime
ts   - timestamp
tf   - timeframe
tr   - time range
md   - market data
fp   - footprint
wl   - watchlist
wsp  - workspace
svc  - service
```
