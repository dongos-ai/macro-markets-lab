"""Exercise archived publication dates without a network connection."""

import unittest
from collections import Counter
from datetime import date

from scripts.check_calendar import archive_dates, notebook_dates


def link(issue, published, ending):
    return (f'<tr><td><a href="/archive/{issue[:4]}/{issue}/report.php">{published}</a></td>'
            f'<td>{ending}</td></tr>')


class CalendarTests(unittest.TestCase):
    def test_snapshot_has_two_joint_issues(self):
        release = notebook_dates()
        duplicates = {day: n for day, n in Counter(release.values()).items() if n > 1}
        self.assertEqual(duplicates, {date(2022, 6, 29): 2, date(2023, 11, 15): 2})
        self.assertEqual(release[date(2021, 1, 15)], date(2021, 1, 22))

    def test_delayed_issue_year_boundary_and_report_correction(self):
        html = (link("2022_06_17_data", 29, 17) + link("2022_06_29", 29, 24)
                + link("2025_01_02", 2, "12/27") + link("2026_10_07", 7, "9/2"))
        self.assertEqual(archive_dates(html), {
            date(2022, 6, 17): date(2022, 6, 29),
            date(2022, 6, 24): date(2022, 6, 29),
            date(2024, 12, 27): date(2025, 1, 2),
            date(2026, 10, 2): date(2026, 10, 7),
        })

    def test_malformed_or_duplicated_release_is_not_inferred(self):
        row = link("2026_10_07", 7, "10/2")
        for html in ("", row + row, link("2026_10_07", 6, "10/2"), link("2026_10_07", 7, "10/1")):
            with self.assertRaises(ValueError):
                archive_dates(html)
