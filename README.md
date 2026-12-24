# Time-Series VaR Forecasting Model Validation and Backtesting 
---

## Overview

Market risk VaR models backtesting on an in-process DuckDB pipeline. Built to demonstrate the backtesting workflow used in regulatory model validation: estimate VaR → count exceptions → apply statistical tests → classify under Basel traffic light.

**Champion:** Historical Simulation (HS) 

**Challengers:** GARCH(1,1), EWMA

Each challenger is assessed for effective challenge via the following statistical tests: Kupiec POF (unconditional coverage), Christoffersen independence, Christoffersen conditional coverage, and Basel traffic-light zones.

**Results:** Out-of-sample daily VaR forecasts are performed on S&P 500 returns.  The **GARCH** model passed the Christoffersen Independence test at the 99% confidence level, while the HS model failed the Christoffersen Independence test at the same confidence level. Passing this test shows that the GARCH model's breaches are statistically consistent with the assumption that breach events should be independent from one another. This demonstrates the following feature:

> The Historical Simulation (HS) model is slow to react to sudden surges in market volatility because it assigns equal weight to every observation in the lookback window, hence incapable of capturing volatility clustering during a stress period. Models that dynamically adjust to recent volatility, such as GARCH, scale up risk forecasts much faster after the initial shock, resulting in fewer breaches through a stress period.

## VaR Models
**Conventions**
VaR is stored with raw sign, which is usually negative, i.e. `breach = true` when `log_return < var`.

We use a confidence level of 99% to estimate daily VaR values.

- **Historical Simulation** is a nonparametric VaR model that estimates VaR from historical log-returns.  Under a 99% confidence level and a 250-days lookback window, VaR of the next day is predicted as the 1st percentile of the past 250 day log-returns.

- **EWMA** is a parametric volatility forecasting model that applies the variance time-series model $$\sigma_n^2 = \sum^n_{i=1} (1-\lambda) \lambda^{i-1} u_{n-i}^2 = (1-\lambda) u_{n-1}^2 + \lambda \sigma_{n-1}^2$$ and a distribution assumption of daily log-returns to estimate daily VaR values.  In this model, $u$ denotes the daily log-returns, and we choose the parameter $\lambda$ to be 0.94. We assume that daily log-returns follow a zero-mean normal distribution with the predicted variances, so daily VaR is predicted as $z_{0.99} \sigma^2_n.$

- **GARCH(1,1)** is a parametric volatility forecasting model that applies the variance time-series model $$\sigma_n^2 = \omega + \alpha u_{n-1}^2 + \beta \sigma_{n-1}^2$$ and a distribution assumption of daily log-returns to estimate daily VaR values.  In this model, $u$ denotes the daily log-returns. We assume that daily log-returns follow a t-distribution with the predicted variances, so daily VaR is predicted as $t_{0.99} \sigma^2_n.$ We use the Python arch library to fit returns to the GARCH model to find parameters $\omega$, $\alpha$, $\beta$, and the degree of freedom of t-distribution.


##  Tech Stack
- **Analytics & Modeling:** Python, Pandas, Jupyter Notebook
- **Database & Storage:** DuckDB, SQL

The data pipeline is decoupled into two key components to ensure data integrity and auditability:
1. **Storage & Archival Layer (DuckDB / SQL):** 
   SQL manages ingestion, initial data cleaning, and raw archival and serves as the single source of truth for checkpoint storage and persist intermediate datasets at each stage of the pipeline.
2. **Computational Layer (Python & Pandas):** 
   Python is used for analytical operations across processing phases: volatility modeling, forecasting, and backtesting. 
After each computational stage, processed outputs are written back to the SQL database. This modular approach preserves the raw history, enables auditability, and prevents data contamination.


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
        BT[backtest_stats] -->|range join with basel_zones| TL[result]
    end
    FC -->|"backtest.sql breach counting, statistical tests"| BT
    style top fill:none,stroke:none
    style bottom fill:none,stroke:none
```



## Results

![forecasts](images/forecasts.png)
This graph shows the VaR forecasts of the models HS, EWMA, and GARCH, along with the actual log-return data of S&P 500 over ten years. It shows parametric models EWMA and GARCH are more sensitive to  sudden surges in market volatility compared to HS.
 
 ---


![breaches](images/breaches.png)
This graph zooms in on the stress period Feb 16 - Mar 20, 2020. During this period, clustered model breaches occurred for HS and EWMA, but the GARCH model has only one breach event, which occurred when volatility first surged.  The GARCH model quickly adapted its forecasts to the stressed regime, sufficiently increasing risk thresholds to prevent further breaches.

---

### Backtest results

| Model   |  Exceptions |   Forecast days | Basel zone   |    Kupiec p |     Christoffersen Independence p |   Christoffersen Conditional Coverage p |   Kupiec stat |   Christoffersen Independence stat |   Christoffersen Conditional Coverage stat |
|:--------|-------------:|--------:|:-------|------------:|------------:|------------:|--------------:|-------------:|----------:|
| EWMA    |           47 |    2773 | yellow ⚠️ | 0.0008 ❌ | 0.0010  ❌ | < 0.0001 ❌ |      11.1931  |     10.7541  |  21.9471  |
| GARCH   |           40 |    2524 | green ✅  | 0.0065 ❌  | 0.1616 ✅  | 0.0093  ❌ |       7.4033 |      1.9594 |   9.3627 |
| HS (champion)      |           43 |    2524 | yellow ⚠️ | 0.0012 ❌  | 0.0007 ❌ | < 0.0001 ❌ |      10.4248  |     11.5677  |  21.9925  |
  
The **GARCH** model passed the Christoffersen Independence test at the 99% confidence level and showed its breach events were consistent with the independence assumption. It also remained in the Basel Green Zone ✅ based on its exception count, outperforming the other models in the Yellow Zone ⚠️.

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
