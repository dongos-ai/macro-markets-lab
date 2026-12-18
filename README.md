# Macro & Markets Lab

How much of a backtest survives once you account for when data arrived and when a trade could fill? This Python notebook combines prices, economic releases, energy inventories and a crypto snapshot. It reports which sources responded and which analyses ran.

[Change the trading cost in the browser](https://dongos-ai.github.io/engineering-portfolio/#macro) · [Open in Colab](https://colab.research.google.com/github/dongos-ai/macro-markets-lab/blob/main/Macro_and_Markets_Lab.ipynb) · [Read the notebook](Macro_and_Markets_Lab.ipynb) · [December rerun](docs/december-rerun.md) · [Offline tests](tests/test_notebook.py) · [Engineering portfolio](https://github.com/dongos-ai/engineering-portfolio)

## Try the execution rule

Run the [cash and shares example](scripts/check_timing.py) from the project directory with Python 3.12 alone. It tracks one unit of cash through a buy and a sale using exact fractions. The three trading sessions below are invented.

```bash
python scripts/check_timing.py
python scripts/check_timing.py --cost-bps 0
```

In a **fresh** [Colab runtime](https://colab.research.google.com/github/dongos-ai/macro-markets-lab/blob/main/Macro_and_Markets_Lab.ipynb) or Jupyter kernel, run **Cell 15 alone**. It uses pandas and three invented sessions. No data-provider calls or keys are needed.

| Signal at the close | Fill at the next open | What the strategy earns before costs |
|---|---|---|
| Monday closes at 100. Buy. | Tuesday at 150 | The rise from 150 to 165 earns **10%**. The strategy missed the overnight jump. |
| Tuesday closes at 165. Sell. | Wednesday at 198 | The overnight move earns **20%**. The later drop to 99 happens after the sale. |

With five basis points per order, one unit of starting capital grows to **1.318680**. Run `timing_example(0)` in a new cell to see 1.32 without costs. The [cross-check](tests/test_timing.py) compares this cash and shares calculation with the notebook’s vectorized returns. It covers all 32 ways to switch between cash and stock over five opens at each of three costs. It checks every closing balance, so a timing error cannot hide behind the same ending value.

## One result and its limit

In the [December 18, 2026 run](docs/december-rerun.md), the 50/200-day moving-average strategy spent 73.3% of the time in SPY. Its largest drawdown was **33.7%**, compared with **55.2%** for buy and hold. The difference in annualized growth was small and sensitive to trading costs.

| October 17, 2000 through December 17, 2026 | Annualized growth | Annualized volatility | Max drawdown |
|---|---:|---:|---:|
| 50/200 crossover | 8.6% | 13.1% | −33.7% |
| Buy and hold | 8.4% | 19.1% | −55.2% |

The strategy completed only 13 round trips. At 25 basis points per trade, its annualized growth rounded to the same 8.4% as buy and hold. A single historical sample offers little evidence about future performance.

![Drawdowns of the SPY trend strategy and buy and hold in the October reference run](images/02_drawdowns.png)

*The chart and gallery come from the original October 19, 2026 run, with prices through October 16. The table above uses a later sample.*

## Explore the notebook

| Cells | Question | Data and reference charts |
|---|---|---|
| 2–13 | Which observations arrived, and where did they come from? | Provider selection, cache, retries and source log |
| 14–16 | How does a trend strategy behave after costs? | Alpha Vantage or yfinance · [Equity curve](images/01_equity_curve.png) |
| 17–19 | How long after a yield-curve inversion did a recession begin? | FRED · [Macro dashboard](images/03_macro_dashboard.png) |
| 20–21 | Which assets pass the liquidity and momentum filters today? | CoinGecko · [Snapshot](images/04_crypto_screener.png) |
| 22–24 | Do crude-inventory surprises predict next-week returns? | EIA, FRED and prices · [Energy correlations](images/05_energy_correlation.png) · [Dated inventory results](docs/december-rerun.md#when-was-the-inventory-report-available) |
| 25–26 | What do payrolls, unemployment and wages say together? | BLS · [Labor indicator](images/07_labor_score.png) |
| 27–29 | How did assets behave in the month after each economic label? | FRED, BLS, energy and prices · [Performance](images/08_regime_performance.png) · [Timeline](images/09_regime_timeline.png) |
| 30–32 | What changed since the historical run? | Reference findings, limitations and a fresh summary |

## Run it

In [Colab](https://colab.research.google.com/github/dongos-ai/macro-markets-lab/blob/main/Macro_and_Markets_Lab.ipynb), select **Runtime → Run all**. The notebook can run without API keys. It needs internet access for the initial installation and fresh data. If a provider is unavailable, check Cell 13 for fallbacks and Cell 32 for missing results.

For local use, start in a fresh Python 3.12 environment.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
jupyter lab Macro_and_Markets_Lab.ipynb
```

The tests use deterministic synthetic inputs. They exercise every module with working providers and with all sources offline, plus partial failures, delayed releases, cache behavior and the attribution of overnight price moves.

<details>
<summary>Optional data-provider settings</summary>

Use Colab Secrets or environment variables. Keep keys out of the notebook and clear outputs before sharing a saved copy.

| Variable | Keyless path |
|---|---|
| `ALPHAVANTAGE_API_KEY` | Adjusted prices through yfinance |
| `FRED_API_KEY` | FRED CSV downloads |
| `EIA_API_KEY` | FRED price mirrors and EIA historical inventory files |
| `BLS_API_KEY` | BLS v1, then FRED mirrors |
| `COINGECKO_API_KEY` | Public CoinGecko API |

The notebook stores responses in `macro_lab_cache/`. A failed refresh may use a stale response with a warning. Two consecutive transport failures pause that endpoint until you rerun Cell 13. Rate limits are handled separately.

</details>

## Timing and interpretation

- A close generates a signal. The next open changes the position. The old holding receives the overnight move. The new holding receives the intraday move.
- Monthly series use publication lags and selected delay overrides. The source histories contain revisions, so the notebook cannot reconstruct every value as originally published.
- The inventory study uses 803 [archived publication dates](https://www.eia.gov/petroleum/supply/weekly/archive/) and excludes four reports that share an issue date. Entry comes at the first close after publication. The seasonal comparison uses the prior five years. Run `python scripts/check_calendar.py` to compare the notebook with the archive. The script also accepts a downloaded index via `--archive`.
- NBER dates provide context after the fact. The regime rules use lagged features, and the performance comparison starts the next month. The latest partial month can change.
- The crypto ranking describes one snapshot. Historical membership and delistings would be needed for a backtest.

[MIT license](LICENSE). Educational research only. Data remain subject to provider terms. Nothing here is investment advice.
