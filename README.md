# Time Series VaR Model Validation and Backtesting 
---

## Overview

Market risk VaR backtesting on an in-process DuckDB pipeline. Built to demonstrate the backtesting workflow used in regulatory model validation: estimate VaR → count exceptions → apply statistical tests → classify under Basel traffic light.

**Champion:** Historical Simulation (HS)

**Challengers:** GARCH, EWMA

Each challenger is assessed for effective challenge via the following statistical tests: Kupiec POF (unconditional coverage), Christoffersen independence, Christoffersen conditional coverage, and Basel traffic-light zones.


## Data
- Source: yfinance ^GSPC: S&P 500 
- Range: 2015-01-01--2026-01-01, covering multiple stress periods including the 2020 COVID crash


## DuckDB Database
- File: data/var_backtest.duckdb
- Schema: defined in sql/schema.sql



## SQL Schema

| Layer | Table | Grain | Contents |
|---|---|---|---|
| raw | `raw` | date × asset | ingested prices, source-of-record |
| clean | `daily_returns` | date × asset | log returns |
| forecast | `var_forecasts` | date × model | out-of-sample VaR (HS / GARCH / EWMA) |
| backtest | `backtest_stats` |  model | breach counts, exception rate, test statistics |
| backtest | `result` | model | breach count → traffic-light zone,  test statistics|
| reference | `basel_zones` | zone | zone thresholds for the range join |



## Data Pipeline

```mermaid
%%{init: {'theme':'base','themeVariables':{'fontSize':'18px','primaryColor':'#ffffff','primaryTextColor':'#000000','primaryBorderColor':'#000000','lineColor':'#777777','edgeLabelBackground':'#ffffff'}}}%%
flowchart TB
    subgraph top[" "]
    direction LR
        SRC[source] -->|ingest| RAW[raw] -->|clean| CLEAN[daily_returns] -->|VaR models| FC[var_forecasts]
    end
    subgraph bottom[" "]
    direction LR
        BT[backtest_stats] -->|range join vs basel_zones| TL[result]
    end
    FC -->|"backtest.sql breach counting, statistical tests"| BT
    style top fill:none,stroke:none
    style bottom fill:none,stroke:none
```



## Result

| Model   |  Exceptions |   Forecast days | Basel zone   |    Kupiec p |     Christoffersen Independence p |   Christoffersen Conditional Coverage p |   Kupiec stat |   Christoffersen Independence stat |   Christoffersen Conditional Coverage stat |
|:--------|-------------:|--------:|:-------|------------:|------------:|------------:|--------------:|-------------:|----------:|
| EWMA    |           47 |    2773 | yellow ⚠️ | 0.0008 ❌ | 0.0010  ❌ | < 0.0001 ❌ |      11.1931  |     10.7541  |  21.9471  |
| GARCH   |           40 |    2524 | green ✅  | 0.0065 ❌  | 0.1616 ✅  | 0.0093  ❌ |       7.4033 |      1.9594 |   9.3627 |
| HS (champion)      |           43 |    2524 | yellow ⚠️ | 0.0012 ❌  | 0.0007 ❌ | < 0.0001 ❌ |      10.4248  |     11.5677  |  21.9925  |
  

## Conventions
VaR is stored with raw sign, which is usually negative, i.e. `breach = true` when `log_return < var`.

## Reproduce
```
mkdir -p data
python -m src.db
python -m src.ingest
python -m src.clean
python -m src.forecast
python -m src.backtest
python -m src.mapping
```

## Requirements
```
pip install -e .
```
