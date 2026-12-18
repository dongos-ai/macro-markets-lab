"""Run the notebook code offline with deterministic inputs and no service credentials."""

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests

NOTEBOOK = Path(__file__).resolve().parents[1] / "Macro_and_Markets_Lab.ipynb"
CELLS = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
LOADERS = ("load_all_prices", "load_fred_series", "load_coingecko_markets",
           "load_excluded_coin_ids", "load_eia_series", "load_bls_panel")


def run_cells(scope, first, last):
    """Skip the two Colab install magics. Execute the actual Python in each code cell."""
    with contextlib.redirect_stdout(io.StringIO()) as output:
        for i in range(first, last + 1):
            cell = CELLS[i - 1]
            if cell["cell_type"] == "code":
                source = "".join(line for line in cell["source"] if not line.startswith("%pip "))
                exec(compile(source, f"{NOTEBOOK.name}:cell {i}", "exec"), scope)
    return output.getvalue()


def synthetic_inputs():
    rng = np.random.default_rng(7)
    days = pd.bdate_range("2000-01-03", "2025-12-31")
    months = pd.date_range("1993-01-31", "2025-12-31", freq="ME")
    weeks = pd.date_range(days[0], days[-1], freq="W-FRI")
    wave = np.sin(np.arange(len(months)) / 9)

    def daily():
        return pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0002, 0.01, len(days)))), index=days)

    def monthly(values):
        return pd.Series(values, index=months)

    def prices(tickers):
        frames = {}
        for ticker in tickers:
            close = daily()
            frames[ticker] = pd.DataFrame({"close": close, "open": close * rng.uniform(0.99, 1.01, len(days))})
        return frames

    spread = pd.Series(np.sin(np.arange(len(days)) / 300), index=days)
    fred = {"DGS10": 3 + spread, "DGS2": 3 + spread * 0, "T10Y2Y": spread,
            "CPIAUCSL": monthly(100 + 0.3 * np.arange(len(months)) + wave),
            "UNRATE": monthly(5 - wave), "FEDFUNDS": monthly(2 + wave),
            "USREC": monthly((wave < -0.8).astype(int))}
    labor = pd.DataFrame({"payrolls": monthly(10000 + np.cumsum(2 + 6 * wave)),
                          "wages": monthly(10 + 0.04 * np.arange(len(months)) + wave / 3),
                          "unemployment": fred["UNRATE"]})
    eia = {"wti": daily(), "henry_hub": daily(),
           "crude_stocks": pd.Series(rng.normal(400000, 9000, len(weeks)), index=weeks)}
    coins = pd.DataFrame([dict(id="example", name="Example", symbol="EX", current_price=1.0,
                               market_cap_rank=1, market_cap=2e9, total_volume=4e7, chg_24h=1,
                               chg_7d=2, last_updated="2025-12-31")])
    return dict(load_all_prices=prices, load_fred_series=fred.get, load_bls_panel=lambda: labor,
                load_eia_series=eia.get, load_coingecko_markets=lambda: coins,
                load_excluded_coin_ids=lambda: {})


class StandaloneTimingTests(unittest.TestCase):
    def test_cell_15_needs_no_setup_or_providers(self):
        scope = {}
        with patch.object(requests.Session, "request", side_effect=AssertionError("offline example")):
            output = run_cells(scope, 15, 15)
        self.assertIn("Synthetic timing example", output)
        self.assertNotIn("RESULTS", scope)
        demo = scope["timing_example"]
        self.assertEqual(demo()["weight"].tolist(), [1, 0])
        self.assertEqual(demo()["turnover"].tolist(), [1, 1])
        np.testing.assert_allclose(demo(0)["strategy"], [0.1, 0.2])
        self.assertAlmostEqual(demo()["growth"].iloc[-1], 1.1 * 1.2 * 0.9995 ** 2)
        self.assertAlmostEqual(demo(0)["growth"].iloc[-1], 1.32)

    def test_unavailable_spy_does_not_substitute_synthetic_data(self):
        scope = {"prices": {}, "RESULTS": {}}
        output = run_cells(scope, 15, 15)
        self.assertIn("Module A skipped", output)
        self.assertNotIn("Synthetic timing example", output)
        self.assertEqual(scope["RESULTS"], {})


class NotebookTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.scope = {}
        with contextlib.chdir(tmp.name), patch.dict(os.environ, {}, clear=True):
            run_cells(self.scope, 2, 12)
        self.scope.update(CACHE_DIR=Path(tmp.name), display=lambda *args: None)
        self.addCleanup(self.scope["SESSION"].close)
        self.enterContext(patch.object(go.Figure, "show"))
        self.enterContext(patch.object(requests.Session, "request", side_effect=AssertionError("offline test")))

    def test_complete_run_then_total_outage_has_no_stale_results(self):
        self.scope.update(synthetic_inputs())
        first = run_cells(self.scope, 13, 32)
        self.assertEqual(set(self.scope["RESULTS"]), {"A", "B", "C", "D_corr", "D_inv", "E", "F"})
        self.assertIn("Current run", first)
        self.assertNotIn("unavailable", first.split("Current run")[-1])
        self.scope.update({name: Mock(side_effect=RuntimeError("offline")) for name in LOADERS})
        second = run_cells(self.scope, 13, 32)
        self.assertEqual(self.scope["RESULTS"], {})
        self.assertIsNone(self.scope["regime"])
        self.assertEqual(second.split("Current run")[-1].count("unavailable"), 7)

    def test_missing_macro_inputs_are_reported_without_erasing_other_work(self):
        self.scope.update(synthetic_inputs())
        self.scope["load_fred_series"] = lambda series: None
        output = run_cells(self.scope, 13, 32).split("Current run")[-1]
        self.assertEqual(set(self.scope["RESULTS"]), {"A", "C", "D_corr", "D_inv", "E"})
        self.assertIn("Cash return assumption: zero", output)
        self.assertIn("Macro dashboard — unavailable", output)
        self.assertIn("Regime study — unavailable", output)

    def test_no_inversions_and_missing_recession_dates(self):
        self.scope.update(synthetic_inputs())
        run_cells(self.scope, 13, 13)
        self.scope["fred"]["T10Y2Y"] = self.scope["fred"]["T10Y2Y"].abs()
        run_cells(self.scope, 18, 18)
        self.assertEqual(self.scope["RESULTS"]["B"]["n_episodes"], 0)
        self.scope["fred"]["USREC"] = None
        self.assertIn("Skipping inversion lead times", run_cells(self.scope, 18, 18))

    def test_inventory_window_starts_after_archived_release(self):
        self.scope.update(synthetic_inputs())
        run_cells(self.scope, 13, 13)
        run_cells(self.scope, 24, 24)
        events = self.scope["events"]
        self.assertGreater(len(events), 100)
        self.assertTrue((events["entry_date"] > events["release"]).all())
        release_dates = self.scope["wpsr_release_dates"](["2025-01-17", "2025-12-19"])
        self.assertEqual(release_dates.tolist(), [pd.Timestamp("2025-01-23"), pd.Timestamp("2025-12-29")])

    def test_archive_excludes_joint_issues_even_when_only_one_week_is_requested(self):
        self.scope.update(synthetic_inputs())
        run_cells(self.scope, 13, 13)
        run_cells(self.scope, 24, 24)
        lookup = self.scope["wpsr_release_dates"]
        for week in ("2011-07-22", "2022-06-17", "2022-06-24", "2023-11-03", "2023-11-10", "2026-12-18"):
            self.assertTrue(pd.isna(lookup([week])[0]), week)
        self.assertEqual(lookup(["2021-01-15", "2026-10-02"]).tolist(),
                         [pd.Timestamp("2021-01-22"), pd.Timestamp("2026-10-07")])
        # Extend the synthetic price window past the full five-session holding period.
        close = self.scope["close"][["XLE", "XOM", "SPY"]]
        dates = pd.bdate_range(close.index[0], "2026-01-12")
        events = self.scope["inventory_events"](self.scope["eia"]["crude_stocks"],
                                                close.reindex(dates).ffill())
        self.assertTrue(events["release"].is_unique)
        self.assertTrue(pd.isna(events.loc["2025-12-19", "XLE release day"]))
        self.assertEqual(events.loc["2025-12-19", "entry_date"], pd.Timestamp("2025-12-30"))

    def test_inventory_rerun_outside_archive_clears_results(self):
        self.scope.update(synthetic_inputs())
        run_cells(self.scope, 13, 13)
        run_cells(self.scope, 24, 24)
        self.assertIn("D_inv", self.scope["RESULTS"])
        self.scope["eia"]["crude_stocks"] = self.scope["eia"]["crude_stocks"].loc[:"2010"]
        self.assertIn("skipped", run_cells(self.scope, 24, 24))
        self.assertNotIn("D_inv", self.scope["RESULTS"])
        self.assertTrue(self.scope["events"].empty)

    def test_errors_and_cache_names_hide_keys(self):
        key = "fake-test-key"
        self.scope["API_KEYS"]["FRED_API_KEY"] = key
        self.assertNotIn(key, self.scope["redact"](f"access denied for {key}"))
        paths = self.scope["_cache_paths"]("test", "https://example.invalid",
                                           {"api_key": key}, None, None, "json")
        self.assertTrue(all(key not in str(path) for path in paths))

    def test_no_coins_pass(self):
        self.scope.update(synthetic_inputs())
        self.scope["load_excluded_coin_ids"] = lambda: {"example": "stablecoin"}
        run_cells(self.scope, 13, 13)
        run_cells(self.scope, 21, 21)
        self.assertEqual(self.scope["RESULTS"]["C"]["n_universe"], 0)

    def test_entry_ignores_overnight_jump_and_exit_includes_it(self):
        self.scope.update(prices={}, fred={})
        run_cells(self.scope, 15, 15)
        days = pd.bdate_range("2025-01-06", periods=3)
        px = pd.DataFrame({"open": [100, 150, 198], "close": [100, 165, 99]}, index=days)
        signal = pd.Series([1, 0, 1], index=days)
        result = self.scope["backtest_next_open"](px, signal, 5, signal * 0)
        np.testing.assert_allclose(result["strategy"], np.array([1.10, 1.20]) * 0.9995 - 1)
        self.assertEqual(result["weight"].tolist(), [1, 0])
        cash = self.scope["backtest_next_open"](px, signal * 0, 5, signal * 0)
        self.assertTrue(self.scope["trade_log"](cash).empty)

    def test_future_prices_cannot_change_past_signals_or_scores(self):
        self.scope.update(prices={}, fred={})
        run_cells(self.scope, 15, 15)
        series = pd.Series(np.random.default_rng(42).normal(size=400))
        changed = series.copy()
        changed.iloc[250:] += 100
        for transform in (lambda x: self.scope["sma_crossover_signal"](x)[0], self.scope["expanding_robust_z"]):
            a, b = transform(series), transform(changed)
            pd.testing.assert_series_equal(a.iloc[:250], b.iloc[:250], check_exact=True)
            self.assertFalse(a.equals(b))

    def test_release_delays_and_same_month_publications(self):
        data = pd.Series([1, 2, 3, 4], index=pd.date_range("2025-08-01", periods=4, freq="MS"))
        tagged = self.scope["point_in_time"](data, 1, self.scope["RELEASE_DATE_OVERRIDES"]["labor"])
        self.assertEqual(tagged.tolist(), [1, 1, 2, 4])
        self.assertEqual(tagged.index[0], pd.Timestamp("2025-09-30"))

    def test_two_connection_errors_pause_only_that_endpoint_and_allow_cache(self):
        fetch = self.scope["fetch"]
        primary, other = "https://example.invalid/data", "https://example.invalid/other"
        ok = Mock(status_code=200)
        ok.json.return_value = {"value": 42}
        request = Mock(side_effect=[ok, requests.Timeout(), requests.ConnectionError(), ok])
        self.scope["SESSION"].request = request
        with patch("time.sleep"), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(fetch(primary, namespace="test"), {"value": 42})
            self.assertEqual(fetch(primary, namespace="test", ttl_hours=0), {"value": 42})
            with self.assertRaises(self.scope["TransientAPIError"]):
                fetch(primary, namespace="test", params={"series": "other"})
            self.assertEqual(request.call_count, 3)
            self.assertEqual(fetch(other, namespace="test"), {"value": 42})

    def test_rate_limits_do_not_disable_other_series(self):
        busy = Mock(status_code=429, headers={"Retry-After": "1"})
        ok = Mock(status_code=200)
        ok.json.return_value = [1]
        self.scope["SESSION"].request = Mock(side_effect=[busy, busy, ok])
        with patch("time.sleep"), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.scope["fetch"]("https://example.invalid/t", namespace="test"), [1])
        self.assertEqual(self.scope["_UNREACHABLE"], set())


if __name__ == "__main__":
    unittest.main()
