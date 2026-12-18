# Macro & Markets Lab · December 18, 2026

[Notebook](../Macro_and_Markets_Lab.ipynb) · [Run instructions](../README.md#run-it) · [Offline tests](../tests/test_notebook.py)

All six modules completed in a Python 3.12 Jupyter kernel with dependencies preinstalled. The run used the public BLS, CoinGecko, EIA, FRED and Yahoo Finance data paths. Input prices ended December 17. Prices and macro series may be revised, and the cryptocurrency screen changes throughout the day.

## Which price did the strategy get?

The 50/200-day moving-average signal uses the close. The first available fill comes at the next open. From October 17, 2000 through December 17, 2026 the strategy was invested in SPY 73.3% of the time. It completed 13 round trips and held one open position at the end. Uninvested cash used the monthly federal funds proxy.

| One-way cost | Annualized growth | Difference from buy and hold |
|---|---:|---:|
| 0 basis points | 8.6% | +0.2 pp |
| 5 basis points | 8.6% | +0.2 pp |
| 10 basis points | 8.5% | +0.1 pp |
| 25 basis points | 8.4% | 0.0 pp after rounding |
| 50 basis points | 8.1% | −0.3 pp |

At five basis points the largest drawdown was 33.7%, compared with 55.2% for buy and hold. The small historical growth difference is sensitive to assumed costs. The [independent cash ledger](../scripts/check_timing.py) and [five-open test](../tests/test_timing.py) check the timing arithmetic on invented prices.

## When was the inventory report available?

Cell 24 uses the [EIA weekly archive](https://www.eia.gov/petroleum/supply/weekly/archive/) to map 803 week-ending Fridays from July 29, 2011 through December 11, 2026 to publication dates. The archive index lists September 2 for the October 7, 2026 release. The [individual report](https://www.eia.gov/petroleum/supply/weekly/archive/2026/2026_10_07/wpsr_2026_10_07.php) gives October 2. The [calendar check](../scripts/check_calendar.py) handles that discrepancy explicitly.

- Two reports came out together on June 29, 2022 and two on November 15, 2023. The test excludes all four to avoid assigning one return to two separate surprises.
- The final issue lacked five complete trading sessions after entry. The forward sample therefore contained **798 distinct releases**. For each, the first eligible close was strictly later than publication. The last included release was December 9, with entry December 10.
- The same-day comparison also omits [December 29, 2025](https://www.eia.gov/petroleum/supply/weekly/archive/2025/2025_12_29/wpsr_2025_12_29.php) because of uncertain intraday timing. This leaves 797 observations. Daily closes cannot identify the effect of an individual announcement.

| XLE outcome per standard deviation of inventory surprise | Observations | Estimate | HAC t | Two-sided p |
|---|---:|---:|---:|---:|
| Same-date close-to-close return | 797 | −15.67 bp | −2.55 | 0.011 |
| Five sessions from the next trading close | 798 | +21.40 bp | +1.33 | 0.182 |

The forward estimate changed sign between sample halves. Surprise is a deviation from the preceding five years’ seasonal mean, using historical series that can contain revisions. These are exploratory associations. The [December 14 run](sample-run.md) used estimated dates and a longer sample, so its observations are unsuitable for a direct date-by-date comparison.

## What completed?

The macro dashboard, crypto screen, energy correlations, labor score and regime summary all returned results. The regime comparison covered 313 months and used completed returns through November 2026. December’s label was provisional. The notebook stores no API keys, cached responses or executed outputs in this repository.
