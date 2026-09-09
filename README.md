# Market Risk VaR Model Validation and Basel Backtesting 
This is a Champion/challenger VaR backtesting project with an in-process DuckDB backed data pipeline.

**Champing**: Historical simulation (HS), vs
**Challengers**: GARCH, EWMA

## Data
- Source: yfinance ^GSPC
- Range: 2015-01-01 - 2026-01-01, which covers multiple stress periods including the 2020 COVID crash

## Conclusion

| Model   |  Exceptions |   Forecast days | Basel zone   |    Kupiec p |     Christoffersen Independence p |   Christoffersen Conditional Coverage p |   Kupiec stat |   Christoffersen Independence stat |   Christoffersen Conditional Coverage stat |
|:--------|-------------:|--------:|:-------|------------:|------------:|------------:|--------------:|-------------:|----------:|
| EWMA    |           47 |    2773 | yellow ⚠️ | 0.0008 ❌ | 0.0010  ❌ | < 0.0001 ❌ |      11.1931  |     10.7541  |  21.9471  |
| GARCH   |           40 |    2524 | green ✅  | 0.0065 ❌  | 0.1616 ✅  | 0.0093  ❌ |       7.4033 |      1.9594 |   9.3627 |
| HS (champion)      |           43 |    2524 | yellow ⚠️ | 0.0012 ❌  | 0.0007 ❌ | < 0.0001 ❌ |      10.4248  |     11.5677  |  21.9925  |
  
## Database
- File: data/var_backtest.duckdb
- Schema: defined in sql/schema.sql

### Conventions
VaR is stored with raw sign, which is usually negative. Then, `breach = true` when `log_return < var`.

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