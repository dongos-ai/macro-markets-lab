# Macro & Markets Lab · December 14, 2026

[Notebook](../Macro_and_Markets_Lab.ipynb) · [Run instructions](../README.md#run-it) · [Offline checks](../tests/test_notebook.py)

> This is a historical run with an estimated holiday calendar. The [December 18 rerun](december-rerun.md) uses archived EIA publication dates for the inventory test. The October inventory figure also predates that change.

A Python 3.12 Jupyter run completed all six modules without API keys. It used public endpoints and same-day cached responses. Results can change with the end date, revisions and provider availability. The October charts in the repository use an earlier data window.

## How much did trading costs matter?

Cell 15 tests the same 50/200-day signal at different one-way costs, charged when the position changes. Over October 17, 2000 through December 11, 2026 there were 13 closed trades and one open trade.

| Cost per trade | Annualized growth | Annualized growth minus buy and hold |
|---|---:|---:|
| 0 basis points | 8.6% | +0.2 pp |
| 5 basis points | 8.5% | +0.2 pp |
| 10 basis points | 8.5% | +0.1 pp |
| 25 basis points | 8.3% | Approximately 0 pp |
| 50 basis points | 8.0% | −0.3 pp |

Differences are calculated before rounding. The model approximates cash accrual from the realized monthly average federal funds rate. When the series is unavailable, cash earns zero and the final summary flags that assumption. Neither assumption changes the moving-average signal.

## What did the inventory test find?

Cell 24 compared weekly changes in commercial crude inventories with their prior seasonal norm. The five-session window started after the estimated release date. Across 1,405 events, the relationship between a surprise and XLE’s following-week return was inconclusive (t = 1.13, p = 0.258). A same-day reaction would answer a different question.

## Output from Cell 32

```text
Current run
Sources used — BLS API v1 (keyless), CoinGecko keyless public API, EIA history file (keyless), FRED fredgraph.csv (keyless), yfinance (auto-adjusted)
SPY backtest — 2000-10-17 to 2026-12-11, strategy vs buy and hold. CAGR 8.5% vs 8.3%, max drawdown -33.7% vs -55.2%. Cash return assumption: monthly FEDFUNDS proxy
Macro dashboard — 10Y minus 2Y spread +0.14 pp on 2026-12-11
Crypto screen — 29 assets passed the filters at 2026-12-14T12:33:49.000Z
Energy correlations — daily XLE correlation with oil 0.51, with natural gas 0.04
Inventory test — 1405 releases, XLE next-week t = 1.13, p = 0.258
Labor score — -0.39 for 2026-11
Regime study — 313 months, latest label expansion for 2026-12
```

The latest month’s label is provisional. The performance comparison used completed months through November 2026. Provider responses, cache files and local execution paths are excluded from this report.
