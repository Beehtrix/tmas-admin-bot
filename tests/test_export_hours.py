import unittest

from commands.export_hours import build_hours_csv, normalize_filters

ROWS = [
    {
        "date": "2026-11-02",
        "volunteer": "Elena Rostova",
        "project": "Math Night",
        "task": "Set up tables",
        "hours": 2.5,
        "description": "Two hours, plus setup, cleanup",
    },
    {
        "date": "2026-11-09",
        "volunteer": "Sam Lee",
        "project": "Math Night",
        "task": None,
        "hours": 3,
        "description": 'He said "done"',
    },
]


class ExportHoursCsvTests(unittest.TestCase):
    def test_header_and_rows(self) -> None:
        lines = build_hours_csv(ROWS).splitlines()
        self.assertEqual(lines[0], "Date,Volunteer,Project,Task,Hours,Description")
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[1].startswith("2026-11-02,Elena Rostova,Math Night,Set up tables,2.5,"))

    def test_commas_and_quotes_are_escaped(self) -> None:
        csv_text = build_hours_csv(ROWS)
        self.assertIn('"Two hours, plus setup, cleanup"', csv_text)
        self.assertIn('"He said ""done"""', csv_text)

    def test_a_missing_task_becomes_an_empty_cell(self) -> None:
        self.assertIn("2026-11-09,Sam Lee,Math Night,,3,", build_hours_csv(ROWS))

    def test_an_empty_export_still_has_a_header(self) -> None:
        self.assertEqual(build_hours_csv([]), "Date,Volunteer,Project,Task,Hours,Description\n")


class ExportHoursFilterTests(unittest.TestCase):
    def test_no_filters(self) -> None:
        self.assertEqual(normalize_filters(None, None, None), (None, None, None))

    def test_dates_are_checked(self) -> None:
        self.assertEqual(
            normalize_filters(4, "2026-11-01", "2026-11-30"),
            (4, "2026-11-01", "2026-11-30"),
        )
        with self.assertRaises(ValueError):
            normalize_filters(None, "2026-13-01", None)

    def test_end_before_start_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            normalize_filters(None, "2026-11-30", "2026-11-01")
