"""Trace next-open fills using exact fractions and no data provider or package."""

from argparse import ArgumentParser
from fractions import Fraction


def closing_values(sessions, signals, cost_bps):
    """Track cash and shares independently of the notebook's vectorized returns.

    sessions holds (open, close) pairs. signals holds the desired position at each
    close that has a following open. Start with one cash unit and zero interest.
    """
    if len(sessions) < 2 or len(signals) != len(sessions) - 1:
        raise ValueError("expected one signal for each following open")
    if not isinstance(cost_bps, int) or not 0 <= cost_bps < 10_000:
        raise ValueError("cost must be 0 to 9,999 whole basis points per order")
    keep = Fraction(10_000 - cost_bps, 10_000)
    cash, shares = Fraction(1), Fraction(0)
    values = []
    for target, (opening, closing) in zip(signals, sessions[1:]):
        if target not in (0, 1) or min(opening, closing) <= 0:
            raise ValueError("expected cash or long positions and positive prices")
        if target and not shares:
            shares, cash = cash * keep / Fraction(opening), Fraction(0)
        elif not target and shares:
            cash, shares = shares * Fraction(opening) * keep, Fraction(0)
        values.append(cash + shares * Fraction(closing))
    return values


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--cost-bps", type=int, default=5, help="one-way cost per order (default 5)")
    cost = parser.parse_args().cost_bps
    sessions = [(100, 100), (150, 165), (198, 99)]
    try:
        tue, wed = closing_values(sessions, [1, 0], cost)
    except ValueError as exc:
        parser.error(str(exc))
    print(f"Synthetic example | {cost} bps per order | initial cash 1 | zero interest")
    print(f"Buy at Tuesday's open of 150. At the close of 165: {float(tue):.8f}")
    print(f"Sell at Wednesday's open of 198. At the close of 99: {float(wed):.8f}")
    print("The buyer misses Monday night's jump and owns Tuesday night's move.")
    print("Before costs: 165/150 x 198/165 = 1.32. Each order pays one fee.")


if __name__ == "__main__":
    main()
