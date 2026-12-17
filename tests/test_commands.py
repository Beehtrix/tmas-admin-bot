import unittest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from commands.complete_task import CompleteTask
from commands.create_project import CreateProject
from commands.create_task import CreateTask
from commands.log_hours import LogHours
from commands.my_hours import MyHours
from commands.my_tasks import MyTasks
from commands.project import Project
from commands.project_hours import ProjectHours
from commands.projects import Projects
from commands.task import Task
from commands.task_status import TaskStatus


class _FakeAcquireContext:
    def __init__(self, db: AsyncMock) -> None:
        self._db = db

    async def __aenter__(self) -> AsyncMock:
        return self._db

    async def __aexit__(self, exc_type, exc, tb) -> None:
        return None


class FakePool:
    """Test double whose synchronous acquire() returns an async context manager."""

    def __init__(self, db: AsyncMock) -> None:
        self._db = db

    def acquire(self) -> _FakeAcquireContext:
        return _FakeAcquireContext(self._db)


def make_interaction(
    *,
    user_id: int = 1001,
    manage_guild: bool = False,
    in_guild: bool = True,
) -> MagicMock:
    interaction = MagicMock()
    interaction.user = MagicMock()
    interaction.user.id = user_id
    interaction.user.mention = f"<@{user_id}>"
    interaction.user.guild_permissions = MagicMock()
    interaction.user.guild_permissions.manage_guild = manage_guild
    interaction.guild = MagicMock() if in_guild else None
    interaction.response = MagicMock()
    interaction.response.is_done.return_value = False
    interaction.response.send_message = AsyncMock()
    interaction.followup = MagicMock()
    interaction.followup.send = AsyncMock()
    return interaction


def make_pool_and_db() -> tuple[FakePool, AsyncMock]:
    db = AsyncMock()
    return FakePool(db), db


class CommandTests(unittest.IsolatedAsyncioTestCase):
    async def test_create_project_success_and_blank_name(self) -> None:
        pool, db = make_pool_and_db()
        db.fetchval.return_value = 7
        cog = CreateProject(MagicMock())

        bad_interaction = make_interaction()
        await cog.create_project.callback(cog, bad_interaction, "   ", None)
        bad_interaction.response.send_message.assert_awaited_once_with(
            "❌ Project name cannot be empty.",
            ephemeral=True,
        )
        db.fetchval.assert_not_awaited()

        interaction = make_interaction(user_id=42)
        with patch("commands.create_project.get_pool", return_value=pool):
            await cog.create_project.callback(
                cog,
                interaction,
                "  Outreach  ",
                "   ",
            )

        args = db.fetchval.call_args.args
        self.assertEqual(args[1], "Outreach")
        self.assertIsNone(args[2])
        self.assertEqual(args[3], 42)
        sent = interaction.response.send_message.call_args.args[0]
        self.assertIn("**ID:** 7", sent)
        self.assertIn("**Description:** None", sent)

    async def test_projects_empty_and_populated(self) -> None:
        pool, db = make_pool_and_db()
        cog = Projects(MagicMock())

        db.fetch.return_value = []
        empty_interaction = make_interaction()
        with patch("commands.projects.get_pool", return_value=pool):
            await cog.list_projects.callback(cog, empty_interaction)
        empty_interaction.response.send_message.assert_awaited_once_with(
            "There are no projects yet."
        )

        db.fetch.return_value = [
            (1, "Website", "Docs updates"),
            (2, "Bot", None),
        ]
        filled_interaction = make_interaction()
        with patch("commands.projects.get_pool", return_value=pool):
            await cog.list_projects.callback(cog, filled_interaction)
        sent = filled_interaction.response.send_message.call_args.args[0]
        self.assertIn("**1. Website**", sent)
        self.assertIn("No description", sent)

    async def test_project_details_and_missing(self) -> None:
        pool, db = make_pool_and_db()
        cog = Project(MagicMock())

        db.fetchrow.return_value = None
        missing_interaction = make_interaction()
        with patch("commands.project.get_pool", return_value=pool):
            await cog.project.callback(cog, missing_interaction, 99)
        missing_interaction.response.send_message.assert_awaited_once_with(
            "❌ Project #99 does not exist.",
            ephemeral=True,
        )

        db.fetchrow.return_value = {
            "id": 3,
            "name": "Reach",
            "description": "School outreach",
            "created_by": 1001,
            "created_at": datetime(2026, 5, 2, 12, 0),
            "task_count": 5,
            "completed_task_count": 2,
            "total_hours": 7.5,
        }
        interaction = make_interaction()
        with patch("commands.project.get_pool", return_value=pool):
            await cog.project.callback(cog, interaction, 3)
        embed = interaction.response.send_message.call_args.kwargs["embed"]
        self.assertEqual(embed.title, "Project #3")
        fields = {field.name: field.value for field in embed.fields}
        self.assertEqual(fields["Tasks"], "2/5 completed")
        self.assertEqual(fields["Logged Hours"], "7.5 hours")
        self.assertEqual(fields["Created At"], "2026-05-02 12:00 UTC")

    async def test_create_task_validation_and_creation(self) -> None:
        pool, db = make_pool_and_db()
        cog = CreateTask(MagicMock())
        assignee = MagicMock()
        assignee.id = 2002
        assignee.mention = "<@2002>"

        bad_cases = [
            ("empty title", "  ", "desc", "Medium", None, None),
            ("invalid priority", "Task", "desc", "Urgent", None, None),
            ("bad deadline", "Task", "desc", "High", "2026-2-9", None),
            ("non-positive est", "Task", "desc", "Low", None, 0.0),
            ("nan est", "Task", "desc", "Low", None, float("nan")),
        ]
        for label, title, desc, priority, deadline, est in bad_cases:
            with self.subTest(label=label):
                interaction = make_interaction()
                with patch("commands.create_task.get_pool", return_value=pool):
                    await cog.create_task.callback(
                        cog,
                        interaction,
                        title,
                        desc,
                        1,
                        assignee,
                        priority,
                        deadline,
                        est,
                    )
                _, kwargs = interaction.response.send_message.call_args
                self.assertTrue(kwargs["ephemeral"])
                db.fetchval.assert_not_awaited()

        db.fetchrow.return_value = None
        missing_proj = make_interaction()
        with patch("commands.create_task.get_pool", return_value=pool):
            await cog.create_task.callback(
                cog,
                missing_proj,
                "Title",
                "Details",
                88,
                assignee,
            )
        missing_proj.response.send_message.assert_awaited_once_with(
            "❌ Project #88 does not exist.",
            ephemeral=True,
        )

        db.fetchrow.return_value = {"id": 1, "name": "Ops"}
        db.fetchval.return_value = 14
        ok_interaction = make_interaction(user_id=1001)
        with patch("commands.create_task.get_pool", return_value=pool):
            await cog.create_task.callback(
                cog,
                ok_interaction,
                "  Update docs  ",
                "  ",
                1,
                assignee,
                "High",
                "2026-12-20",
                3.5,
            )

        args = db.fetchval.call_args.args
        self.assertEqual(args[1], "Update docs")
        self.assertIsNone(args[2])
        self.assertEqual(args[5], "High")
        self.assertEqual(args[6], "2026-12-20")
        self.assertEqual(args[7], 3.5)
        sent = ok_interaction.response.send_message.call_args.args[0]
        self.assertIn("**Priority:** High", sent)
        self.assertIn("**Estimated Hours:** 3.5 hours", sent)

    async def test_task_view_found_and_missing(self) -> None:
        pool, db = make_pool_and_db()
        cog = Task(MagicMock())

        db.fetchrow.return_value = None
        missing = make_interaction()
        with patch("commands.task.get_pool", return_value=pool):
            await cog.task.callback(cog, missing, 5)
        missing.response.send_message.assert_awaited_once_with(
            "❌ Task #5 does not exist.",
            ephemeral=True,
        )

        db.fetchrow.return_value = {
            "id": 5,
            "title": "Fix bug",
            "description": None,
            "assignee_id": 222,
            "name": "Bot",
            "status": "In Progress",
            "priority": "High",
            "deadline": "2026-12-31",
            "estimated_hours": 2.0,
            "created_by": 111,
            "created_at": datetime(2026, 12, 1, 9, 0),
            "completed_at": None,
        }
        found = make_interaction()
        with patch("commands.task.get_pool", return_value=pool):
            await cog.task.callback(cog, found, 5)
        embed = found.response.send_message.call_args.kwargs["embed"]
        self.assertEqual(embed.title, "Task #5: Fix bug")
        fields = {field.name: field.value for field in embed.fields}
        self.assertEqual(fields["Estimated Hours"], "2")
        self.assertEqual(fields["Completed At"], "Not completed")

    async def test_task_status_updates_completion_timestamp(self) -> None:
        pool, db = make_pool_and_db()
        cog = TaskStatus(MagicMock())

        bad_status = make_interaction()
        await cog.task_status.callback(cog, bad_status, 1, "Invalid")
        _, kwargs = bad_status.response.send_message.call_args
        self.assertTrue(kwargs["ephemeral"])

        db.fetchrow.return_value = None
        missing = make_interaction()
        with patch("commands.task_status.get_pool", return_value=pool):
            await cog.task_status.callback(cog, missing, 1, "Completed")
        missing.response.send_message.assert_awaited_once_with(
            "❌ Task #1 does not exist.",
            ephemeral=True,
        )

        db.fetchrow.return_value = {"title": "Ship release"}
        done_interaction = make_interaction()
        with patch("commands.task_status.get_pool", return_value=pool):
            await cog.task_status.callback(cog, done_interaction, 1, "Completed")
        complete_sql = db.execute.call_args.args[0]
        self.assertIn("COALESCE(completed_at, CURRENT_TIMESTAMP)", complete_sql)

        reopen_interaction = make_interaction()
        with patch("commands.task_status.get_pool", return_value=pool):
            await cog.task_status.callback(cog, reopen_interaction, 1, "In Progress")
        reopen_sql = db.execute.call_args.args[0]
        self.assertIn("completed_at = NULL", reopen_sql)

    async def test_complete_task_states(self) -> None:
        pool, db = make_pool_and_db()
        cog = CompleteTask(MagicMock())

        db.fetchrow.return_value = None
        missing = make_interaction()
        with patch("commands.complete_task.get_pool", return_value=pool):
            await cog.complete_task.callback(cog, missing, 4)
        missing.response.send_message.assert_awaited_once_with(
            "❌ Task #4 does not exist.",
            ephemeral=True,
        )

        db.fetchrow.return_value = {"title": "Docs", "status": "Completed"}
        already = make_interaction()
        with patch("commands.complete_task.get_pool", return_value=pool):
            await cog.complete_task.callback(cog, already, 4)
        _, kwargs = already.response.send_message.call_args
        self.assertTrue(kwargs["ephemeral"])
        db.execute.assert_not_awaited()

        db.fetchrow.return_value = {"title": "Docs", "status": "In Progress"}
        ok = make_interaction()
        with patch("commands.complete_task.get_pool", return_value=pool):
            await cog.complete_task.callback(cog, ok, 4)
        db.execute.assert_awaited_once()

    async def test_my_tasks_filtering_and_empty_messages(self) -> None:
        pool, db = make_pool_and_db()
        cog = MyTasks(MagicMock())

        db.fetch.return_value = []
        open_empty = make_interaction(user_id=55)
        with patch("commands.my_tasks.get_pool", return_value=pool):
            await cog.my_tasks.callback(cog, open_empty, False)
        self.assertEqual(db.fetch.call_args.args[2], False)
        self.assertIn(
            "include_completed to true",
            open_empty.response.send_message.call_args.args[0],
        )

        all_empty = make_interaction(user_id=55)
        with patch("commands.my_tasks.get_pool", return_value=pool):
            await cog.my_tasks.callback(cog, all_empty, True)
        self.assertEqual(db.fetch.call_args.args[2], True)
        all_empty.response.send_message.assert_awaited_once_with(
            "You have no assigned tasks."
        )

        db.fetch.return_value = [
            (2, "Write tests", "Bot", "In Progress", "High", "2026-12-15")
        ]
        populated = make_interaction(user_id=55)
        with patch("commands.my_tasks.get_pool", return_value=pool):
            await cog.my_tasks.callback(cog, populated, False)
        sent = populated.response.send_message.call_args.args[0]
        self.assertIn("**#2. Write tests**", sent)

    async def test_log_hours_validation_and_insert(self) -> None:
        pool, db = make_pool_and_db()
        cog = LogHours(MagicMock())

        bad_inputs = [
            ("zero hours", 0.0, "2026-12-10", "Work", 1, None),
            ("nan hours", float("nan"), "2026-12-10", "Work", 1, None),
            ("bad date", 1.5, "2026-02-30", "Work", 1, None),
            ("blank desc", 1.5, "2026-12-10", "   ", 1, None),
            ("no ids", 1.5, "2026-12-10", "Work", None, None),
        ]
        for label, hrs, date, desc, pid, tid in bad_inputs:
            with self.subTest(label=label):
                interaction = make_interaction()
                with patch("commands.log_hours.get_pool", return_value=pool):
                    await cog.log_hours.callback(
                        cog,
                        interaction,
                        hrs,
                        date,
                        desc,
                        pid,
                        tid,
                    )
                _, kwargs = interaction.response.send_message.call_args
                self.assertTrue(kwargs["ephemeral"])
                db.fetchval.assert_not_awaited()

        db.fetchrow.return_value = {
            "title": "Build CI",
            "project_id": 2,
            "name": "Infra",
        }
        mismatch = make_interaction()
        with patch("commands.log_hours.get_pool", return_value=pool):
            await cog.log_hours.callback(
                cog,
                mismatch,
                2.0,
                "2026-12-10",
                "Setup",
                9,
                4,
            )
        self.assertIn("belongs to project #2", mismatch.response.send_message.call_args.args[0])

        db.fetchval.return_value = 31
        task_log = make_interaction(user_id=77)
        with patch("commands.log_hours.get_pool", return_value=pool):
            await cog.log_hours.callback(
                cog,
                task_log,
                2.5,
                "2026-12-10",
                "  CI config  ",
                None,
                4,
            )
        insert_args = db.fetchval.call_args.args
        self.assertEqual(insert_args[1], 77)
        self.assertEqual(insert_args[2], 4)
        self.assertEqual(insert_args[3], 2)
        self.assertEqual(insert_args[5], "CI config")

        db.fetchrow.return_value = {"name": "Website"}
        db.fetchval.return_value = 32
        proj_log = make_interaction(user_id=77)
        with patch("commands.log_hours.get_pool", return_value=pool):
            await cog.log_hours.callback(
                cog,
                proj_log,
                1.0,
                "2026-12-11",
                "Copy edits",
                5,
                None,
            )
        sent = proj_log.response.send_message.call_args.args[0]
        self.assertIn("**Hours:** 1", sent)
        self.assertIn("**Project:** Website", sent)

    async def test_my_hours_and_project_hours(self) -> None:
        pool, db = make_pool_and_db()
        my_cog = MyHours(MagicMock())

        db.fetch.return_value = []
        empty_my = make_interaction()
        with patch("commands.my_hours.get_pool", return_value=pool):
            await my_cog.my_hours.callback(my_cog, empty_my)
        empty_my.response.send_message.assert_awaited_once_with(
            "You have not logged any volunteer hours."
        )

        db.fetch.return_value = [("Bot", 2.0), ("Website", 1.5)]
        full_my = make_interaction()
        with patch("commands.my_hours.get_pool", return_value=pool):
            await my_cog.my_hours.callback(my_cog, full_my)
        sent = full_my.response.send_message.call_args.args[0]
        self.assertIn("**Total:** 3.5 hours", sent)

        proj_cog = ProjectHours(MagicMock())

        no_perm = make_interaction(manage_guild=False, in_guild=True)
        await proj_cog.project_hours.callback(proj_cog, no_perm, 1)
        self.assertTrue(no_perm.response.send_message.call_args.kwargs["ephemeral"])

        dm_ctx = make_interaction(manage_guild=True, in_guild=False)
        await proj_cog.project_hours.callback(proj_cog, dm_ctx, 1)
        self.assertTrue(dm_ctx.response.send_message.call_args.kwargs["ephemeral"])

        db.fetchrow.return_value = None
        missing_proj = make_interaction(manage_guild=True, in_guild=True)
        with patch("commands.project_hours.get_pool", return_value=pool):
            await proj_cog.project_hours.callback(proj_cog, missing_proj, 10)
        missing_proj.response.send_message.assert_awaited_once_with(
            "❌ Project #10 does not exist.",
            ephemeral=True,
        )

        db.fetchrow.return_value = {"name": "Reach"}
        db.fetch.return_value = []
        zero_hours = make_interaction(manage_guild=True, in_guild=True)
        with patch("commands.project_hours.get_pool", return_value=pool):
            await proj_cog.project_hours.callback(proj_cog, zero_hours, 10)
        self.assertIn("no logged volunteer hours", zero_hours.response.send_message.call_args.args[0])

        db.fetch.return_value = [(1001, 4.0), (1002, 2.5)]
        with_hours = make_interaction(manage_guild=True, in_guild=True)
        with patch("commands.project_hours.get_pool", return_value=pool):
            await proj_cog.project_hours.callback(proj_cog, with_hours, 10)
        sent_proj = with_hours.response.send_message.call_args.args[0]
        self.assertIn("**Total:** 6.5 hours", sent_proj)
        self.assertIn("**<@1001>:** 4 hours", sent_proj)


if __name__ == "__main__":
    unittest.main()
