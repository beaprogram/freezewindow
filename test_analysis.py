import json
from pathlib import Path
from unittest import TestCase
from analyze import build


class AnalysisTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = build()

    def test_complete_calendar_and_threshold_monotonicity(self):
        rows = self.report["windows"]
        self.assertEqual(24, len(rows))
        zero_width = [r for r in rows if r["width"] == 0]
        self.assertGreater(sum(r["paired_known"] for r in zero_width), 1000)
        self.assertEqual(152, next(r["expected"] for r in rows if r["winter"] == 2020))
        for year in range(2019, 2027):
            a, b, c = [r for r in rows if r["winter"] == year]
            for metric in ("paired_airport", "paired_coastal"):
                self.assertGreaterEqual(a[metric], b[metric])
                self.assertGreaterEqual(b[metric], c[metric])
            self.assertEqual(a["paired_known"], c["paired_known"])

    def test_paired_denominators_and_disagreements(self):
        self.assertGreater(self.report["source_rows"], 5000)
        for row in self.report["windows"]:
            self.assertLessEqual(row["paired_known"], min(row["airport_known"], row["coastal_known"]))
            self.assertLessEqual(row["paired_disagree"], row["paired_known"])
            self.assertGreaterEqual(row["paired_disagree"], abs(row["paired_airport"] - row["paired_coastal"]))

    def test_checked_in_dashboard_report_matches_analysis(self):
        report = Path(__file__).parent / "site" / "report.json"
        self.assertEqual(self.report, json.loads(report.read_text()))
