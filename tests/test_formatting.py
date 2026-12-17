import unittest
from datetime import datetime, timedelta, timezone

from formatting import (
    DISCORD_EMBED_COLOR,
    DISCORD_EMBED_FIELD_LIMIT,
    DISCORD_EMBED_TITLE_LIMIT,
    DISCORD_MESSAGE_LIMIT,
    detail_embed,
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


class DetailEmbedTests(unittest.TestCase):
    def test_embed_carries_title_and_inline_fields(self) -> None:
        embed = detail_embed(
            "Project #7",
            [("Name", "Rocket", True), ("Tasks", "2/5 completed", True)],
        )
        self.assertEqual(embed.title, "Project #7")
        self.assertEqual([field.name for field in embed.fields], ["Name", "Tasks"])
        self.assertTrue(all(field.inline for field in embed.fields))
        self.assertEqual(embed.colour.value, DISCORD_EMBED_COLOR)

    def test_empty_value_becomes_placeholder_not_blank(self) -> None:
        embed = detail_embed("Task #3", [("Description", None, False)])
        self.assertEqual(embed.fields[0].value, "None")
        self.assertFalse(embed.fields[0].inline)

    def test_long_value_is_cut_to_the_field_limit(self) -> None:
        embed = detail_embed("Task #3", [("Description", "x" * 5000, False)])
        self.assertLessEqual(len(embed.fields[0].value), DISCORD_EMBED_FIELD_LIMIT)
        self.assertTrue(embed.fields[0].value.endswith("…"))

    def test_long_title_is_cut_to_the_title_limit(self) -> None:
        embed = detail_embed("t" * 300, [])
        self.assertLessEqual(len(embed.title), DISCORD_EMBED_TITLE_LIMIT)
