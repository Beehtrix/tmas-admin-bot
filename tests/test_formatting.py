import unittest
from datetime import datetime, timedelta, timezone

from formatting import (
    DISCORD_MESSAGE_LIMIT,
    format_hours,
    format_timestamp,
    parse_iso_date,
    split_message,
)


class FormattingTests(unittest.TestCase):
    def test_format_hours(self) -> None:
        self.assertEqual(format_hours(3.0), "3")
        self.assertEqual(format_hours(2.50), "2.5")
        self.assertEqual(format_hours(1.25), "1.25")
        self.assertEqual(format_hours(2.346), "2.35")

    def test_parse_iso_date_valid_and_invalid(self) -> None:
        self.assertEqual(parse_iso_date("2026-10-15"), "2026-10-15")
        self.assertEqual(parse_iso_date("  2026-01-05  "), "2026-01-05")

        for bad_date in ("2026-2-5", "2026-02-30", "10-15-2026", ""):
            with (
                self.subTest(bad_date=bad_date),
                self.assertRaises(ValueError),
            ):
                parse_iso_date(bad_date)

    def test_split_message_groups_within_limit(self) -> None:
        chunks = split_message(["alpha", "beta", "gamma"], limit=13)
        self.assertEqual(chunks, ["alpha\n\nbeta", "gamma"])

    def test_split_message_splits_oversized_blocks(self) -> None:
        long_word = "x" * (DISCORD_MESSAGE_LIMIT + 5)
        spaced = " ".join(["word"] * 600)

        for payload in ([long_word], ["Header", spaced, "Footer"]):
            chunks = split_message(payload)
            self.assertGreater(len(chunks), 1)
            for chunk in chunks:
                self.assertTrue(chunk)
                self.assertLessEqual(len(chunk), DISCORD_MESSAGE_LIMIT)

    def test_split_message_empty_input(self) -> None:
        self.assertEqual(split_message([]), [])
        self.assertEqual(split_message(["", ""]), [])

    def test_format_timestamp(self) -> None:
        self.assertEqual(format_timestamp(None), "None")

        naive = datetime(2026, 5, 1, 14, 30)
        self.assertEqual(format_timestamp(naive), "2026-05-01 14:30 UTC")

        plus_two = timezone(timedelta(hours=2))
        aware = datetime(2026, 5, 1, 16, 30, tzinfo=plus_two)
        self.assertEqual(format_timestamp(aware), "2026-05-01 14:30 UTC")

        self.assertEqual(format_timestamp("2026-05-01"), "2026-05-01")


if __name__ == "__main__":
    unittest.main()
