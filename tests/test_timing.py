"""Check the notebook's vectorized fills against an independent cash and share ledger."""

import contextlib
import io
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.check_timing import closing_values

ROOT = Path(__file__).resolve().parents[1]


class TimingTests(unittest.TestCase):
    def test_terminal_example_needs_no_packages_or_working_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            run = subprocess.run(
                [sys.executable, "-IS", str(ROOT / "scripts/check_timing.py")],
                cwd=folder, capture_output=True, text=True, check=True,
            )
        self.assertIn("1.09945000", run.stdout)
        self.assertIn("1.31868033", run.stdout)

    def test_every_position_path_in_the_notebook(self):
        notebook = json.loads((ROOT / "Macro_and_Markets_Lab.ipynb").read_bytes())
        scope = {"prices": {}}
        with contextlib.redirect_stdout(io.StringIO()):
            exec("".join(notebook["cells"][14]["source"]), scope)
        sessions = [(100, 100), (150, 165), (198, 99), (91, 88), (70, 105), (123, 100)]
        px = pd.DataFrame(sessions, columns=["open", "close"])
        for path in itertools.product((0, 1), repeat=5):
            for bps in (0, 5, 25):
                with self.subTest(path=path, bps=bps):
                    expected = closing_values(sessions, path, bps)
                    # A final close cannot place an order inside the observed window.
                    actual = scope["backtest_next_open"](
                        px, pd.Series([*path, 1 - path[-1]]), bps, pd.Series(0.0, index=px.index)
                    )
                    self.assertEqual(actual["weight"].tolist(), list(path))
                    np.testing.assert_allclose(
                        (1 + actual["strategy"]).cumprod(), list(map(float, expected)),
                        rtol=1e-12, atol=1e-12,
                    )

    def test_hold_charges_only_the_entry_and_exit(self):
        sessions = [(10, 10), (20, 25), (30, 40), (50, 200)]
        result = closing_values(sessions, [1, 1, 0], 25)
        self.assertEqual(result[-1], Fraction(50, 20) * Fraction(9975, 10000) ** 2)

    def test_rejects_invalid_paths_costs_and_prices(self):
        for path, bps, price in (([], 0, 1), ([2], 0, 1), ([0], -1, 1), ([1], 10000, 1), ([1], 5, 0)):
            with self.subTest(path=path, cost=bps, price=price), self.assertRaises(ValueError):
                closing_values([(1, 1), (price, 2)], path, bps)
