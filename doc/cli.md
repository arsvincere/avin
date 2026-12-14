# CLI commands

## instruments

```bash
avin instruments info
avin instruments info -p tbank

avin instruments list -p tbank -e moex -c share

avin instruments search sber
avin instruments search Газпром

avin instruments cache
avin instruments cache -p tbank

avin instruments delete
avin instruments delete -p tbank

avin instruments sync

avin instruments prune
```

## data

```bash
avin data

avin data info
avin data info -p bybit

avin data download -p bybit -i bybit.perpetual.btcusdt -d bar_1m
avin data download -p bybit -i bybit.perpetual.btcusdt -d bar_1m -y 2024

avin data update

avin data delete
avin data delete -p tbank
avin data delete -p tbank -i moex.share.sber
avin data delete -p tbank -i moex.share.sber -d bar_1m
avin data delete -p tbank -i moex.share.sber -d bar_1m -y 2025

avin data sync
avin data sync --status

avin data prune
```

## lab

```bash
avin lab
```

## live

```bash
avin live
```
