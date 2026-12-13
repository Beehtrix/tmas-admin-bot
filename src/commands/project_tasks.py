"""
FileName : project_tasks.py
FileInfo : This file contains the command that lists every task of a
           project, with an optional status filter.

           Leads use it to see the whole plan in one place, while
           /my-tasks stays the personal view.
"""

from dataclasses import dataclass

import discord
from discord import app_commands
from discord.ext import commands

from database import get_pool
from formatting import send_chunked

STATUSES = ("Not Started", "In Progress", "Blocked", "Completed")

PRIORITY_ORDER = {"High": 1, "Medium": 2, "Low": 3}


@dataclass(frozen=True)
class TaskRow:
    id: int
    title: str
    status: str
    priority: str
    deadline: object
    assignee_id: int | None


def sort_tasks(rows: list[TaskRow]) -> list[TaskRow]:
    """Open first, then High to Low priority, then deadline soonest, then id.

    A task without a deadline goes after the dated ones at the same priority,
    so a plan reads in the order the work is due.
    """
    return sorted(
        rows,
        key=lambda task: (
            1 if task.status == "Completed" else 0,
            PRIORITY_ORDER.get(task.priority, 4),
            task.deadline is None,
            str(task.deadline) if task.deadline is not None else "",
            task.id,
        ),
    )


def format_task_lines(project_name: str, rows: list[TaskRow]) -> list[str]:
    """One block per task, ready for send_chunked()."""
    lines = [f"**{project_name} — Tasks**"]
    if not rows:
        lines.append("No tasks match this filter.")
        return lines

    for task in rows:
        lines.append(
            f"**#{task.id}. {task.title}**\n"
            f"**Status:** {task.status}\n"
            f"**Priority:** {task.priority}\n"
            f"**Assignee:** {f'<@{task.assignee_id}>' if task.assignee_id else 'Unassigned'}\n"
            f"**Deadline:** {task.deadline or 'None'}"
        )
    return lines


class ProjectTasks(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @app_commands.guild_only()
    @app_commands.command(
        name="project-tasks",
        description="List every task of a project, with an optional status filter.",
    )
    @app_commands.describe(
        project_id="The ID of the project.",
        status="Optional: only tasks with this status.",
    )
    async def project_tasks(
        self,
        interaction: discord.Interaction,
        project_id: int,
        status: str | None = None,
    ):
        if status is not None and status not in STATUSES:
            await interaction.response.send_message(
                f"❌ Unknown status. Use one of: {', '.join(STATUSES)}.",
                ephemeral=True,
            )
            return

        pool = get_pool()

        async with pool.acquire() as db:
            project = await db.fetchrow(
                """
                SELECT name
                FROM projects
                WHERE id = $1
                """,
                project_id,
            )

            if project is None:
                await interaction.response.send_message(
                    f"❌ Project #{project_id} does not exist.",
                    ephemeral=True,
                )
                return

            records = await db.fetch(
                """
                SELECT
                    tasks.id,
                    tasks.title,
                    tasks.status,
                    tasks.priority,
                    tasks.deadline,
                    tasks.assignee_id
                FROM tasks
                WHERE tasks.project_id = $1
                  AND ($2::text IS NULL OR tasks.status = $2)
                """,
                project_id,
                status,
            )

        rows = [
            TaskRow(
                id=record["id"],
                title=record["title"],
                status=record["status"],
                priority=record["priority"],
                deadline=record["deadline"],
                assignee_id=record["assignee_id"],
            )
            for record in records
        ]

        await send_chunked(interaction, format_task_lines(project["name"], sort_tasks(rows)))


async def setup(bot):
    await bot.add_cog(ProjectTasks(bot))
