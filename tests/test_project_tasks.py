import unittest

from commands.project_tasks import TaskRow, STATUSES, format_task_lines, sort_tasks


def row(task_id, title, status="In Progress", priority="Medium", deadline=None):
    return TaskRow(
        id=task_id,
        title=title,
        status=status,
        priority=priority,
        deadline=deadline,
        assignee_id=1,
    )


class SortTasksTests(unittest.TestCase):
    def test_completed_go_last(self) -> None:
        rows = [row(1, "done", status="Completed"), row(2, "open")]
        self.assertEqual([r.id for r in sort_tasks(rows)], [2, 1])

    def test_high_priority_before_medium_before_low(self) -> None:
        rows = [row(1, "low", priority="Low"), row(2, "high", priority="High"), row(3, "med")]
        self.assertEqual([r.id for r in sort_tasks(rows)], [2, 3, 1])

    def test_earlier_deadline_first_and_missing_deadline_last(self) -> None:
        rows = [
            row(1, "no date"),
            row(2, "later", deadline="2026-12-20"),
            row(3, "sooner", deadline="2026-12-01"),
        ]
        self.assertEqual([r.id for r in sort_tasks(rows)], [3, 2, 1])

    def test_statuses_are_the_four_supported_values(self) -> None:
        self.assertEqual(STATUSES, ("Not Started", "In Progress", "Blocked", "Completed"))


class FormatTaskLinesTests(unittest.TestCase):
    def test_each_task_gets_one_block_with_its_fields(self) -> None:
        lines = format_task_lines("Math Night", [row(4, "Set up tables", deadline="2026-12-01")])
        self.assertEqual(lines[0], "**Math Night — Tasks**")
        self.assertIn("**#4. Set up tables**", lines[1])
        self.assertIn("**Status:** In Progress", lines[1])
        self.assertIn("**Deadline:** 2026-12-01", lines[1])

    def test_a_missing_deadline_reads_none(self) -> None:
        lines = format_task_lines("Math Night", [row(4, "Set up tables")])
        self.assertIn("**Deadline:** None", lines[1])

    def test_an_empty_list_says_so(self) -> None:
        self.assertEqual(
            format_task_lines("Math Night", []),
            ["**Math Night — Tasks**", "No tasks match this filter."],
        )
