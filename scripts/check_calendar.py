"""Compare the notebook's frozen weekly calendar with the EIA archive index."""

import argparse
import ast
import json
import re
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen

ARCHIVE = "https://www.eia.gov/petroleum/supply/weekly/archive/"
NOTEBOOK = Path(__file__).resolve().parents[1] / "Macro_and_Markets_Lab.ipynb"


class ArchiveRows(HTMLParser):
    """Each report links the release day. Its next table cell gives the reference day."""

    def __init__(self):
        super().__init__()
        self.rows = []
        self.cells = []
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.cells = []
        elif tag == "td":
            self.cell = ["", ""]
        elif tag == "a" and self.cell is not None:
            self.cell[0] = dict(attrs).get("href", "")

    def handle_data(self, data):
        if self.cell is not None:
            self.cell[1] += data

    def handle_endtag(self, tag):
        if tag == "td" and self.cell is not None:
            self.cells.append(self.cell)
            self.cell = None
        elif tag == "tr":
            self.rows.append(self.cells)
            self.cells = []


def archive_dates(html):
    parser = ArchiveRows()
    parser.feed(html)
    result = {}
    for row in parser.rows:
        for (href, day), (_, ending) in zip(row, row[1:]):
            match = re.search(r"/archive/\d{4}/(\d{4}_\d{2}_\d{2})(_data)?/", href)
            if not match:
                continue
            issue = date.fromisoformat(match[1].replace("_", "-"))
            published = issue
            if match[2]:
                # A delayed data-only issue names the reference Friday in its URL.
                candidates = [issue + timedelta(days=i) for i in range(1, 32)]
                published = next((d for d in candidates if d.day == int(day)), None)
            if published is None or published.day != int(day):
                raise ValueError(f"Release does not agree with the archive link for {issue}")
            # The individual report says Oct 2. The index originally printed 9/2.
            # https://www.eia.gov/petroleum/supply/weekly/archive/2026/2026_10_07/wpsr_2026_10_07.php
            if published == date(2026, 10, 7) and ending.strip() == "9/2":
                ending = "10/2"
            parts = tuple(map(int, ending.strip().split("/")))
            fridays = [published - timedelta(days=i) for i in range(1, 22)]
            matches = [d for d in fridays if d.weekday() == 4
                       and parts in ((d.day,), (d.month, d.day))]
            if len(matches) != 1 or (match[2] and matches[0] != issue):
                raise ValueError(f"Ambiguous reference week for {published}")
            friday, = matches
            if friday in result:
                raise ValueError(f"Duplicate reference week {friday}")
            result[friday] = published
    if not result:
        raise ValueError("No EIA report links found")
    return result


def notebook_dates():
    """Read the literal settings without executing any cells."""
    settings = {}
    cells = json.loads(NOTEBOOK.read_bytes())["cells"]
    for node in ast.parse("".join(cells[2]["source"])).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            key = node.targets[0].id
            if key in {"WPSR_FIRST", "WPSR_LAST", "WPSR_LAGS"}:
                settings[key] = ast.literal_eval(node.value)
    first, last = (date.fromisoformat(settings[k]) for k in ("WPSR_FIRST", "WPSR_LAST"))
    if first.weekday() != 4 or last.weekday() != 4 or last < first:
        raise ValueError("Expected a range of week-ending Fridays")
    dates = {}
    current = first
    while current <= last:
        dates[current] = current + timedelta(days=5)
        current += timedelta(weeks=1)
    seen = set()
    for delay, group in settings["WPSR_LAGS"].items():
        for token in group.split():
            friday = date.fromisoformat(token)
            if friday not in dates or friday in seen:
                raise ValueError(f"Invalid calendar override for {friday}")
            seen.add(friday)
            dates[friday] = friday + timedelta(days=delay)
    return dates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="use a downloaded EIA archive HTML file")
    args = parser.parse_args()
    if args.archive:
        content = args.archive.read_bytes()
    else:
        with urlopen(ARCHIVE, timeout=30) as response:
            content = response.read()
    source = archive_dates(content.decode("utf-8", errors="replace"))
    frozen = notebook_dates()
    differences = [day for day, issued in frozen.items() if source.get(day) != issued]
    if differences:
        raise SystemExit(f"{len(differences)} calendar discrepancies, first on {min(differences)}")
    print(f"Matched {len(frozen)} EIA reports from {min(frozen)} through {max(frozen)}.")
    print(f"Newer reports outside the notebook snapshot: {sum(d > max(frozen) for d in source)}")


if __name__ == "__main__":
    main()
