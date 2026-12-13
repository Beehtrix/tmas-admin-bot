"""
FileName : task.py
FileInfo : This file contains the command for viewing the details
           of a specific task in the TMAS Academy Admin Bot.

           This command retrieves and displays information for one
           task identified by its ID.
"""

import discord
from discord import app_commands
from discord.ext import commands

from database import get_pool
from formatting import detail_embed, format_hours, format_timestamp, send_chunked


class Task(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @app_commands.guild_only()
    @app_commands.command(
        name="task",
        description="View a specific task's details.",
    )
    @app_commands.describe(
        task_id="The ID of the task to view.",
    )
    async def task(
        self,
        interaction: discord.Interaction,
        task_id: int,
    ):
        pool = get_pool()

        async with pool.acquire() as db:
            task = await db.fetchrow(
                """
                SELECT
                    tasks.id,
                    tasks.title,
                    tasks.description,
                    tasks.assignee_id,
                    projects.name,
                    tasks.status,
                    tasks.priority,
                    tasks.deadline,
                    tasks.estimated_hours,
                    tasks.created_by,
                    tasks.created_at,
                    tasks.completed_at
                FROM tasks
                JOIN projects
                    ON tasks.project_id = projects.id
                WHERE tasks.id = $1
                """,
                task_id,
            )

        if task is None:
            await interaction.response.send_message(
                f"❌ Task #{task_id} does not exist.",
                ephemeral=True,
            )
            return

        estimated = (
            format_hours(task["estimated_hours"])
            if task["estimated_hours"] is not None
            else "None"
        )
        completed = (
            format_timestamp(task["completed_at"])
            if task["completed_at"] is not None
            else "Not completed"
        )

        embed = detail_embed(
            f"Task #{task['id']}: {task['title']}",
            [
                ("Project", task["name"], True),
                ("Assignee", f"<@{task['assignee_id']}>", True),
                ("Status", task["status"], True),
                ("Priority", task["priority"], True),
                ("Deadline", task["deadline"] or "None", True),
                ("Estimated Hours", estimated, True),
                ("Completed At", completed, True),
                ("Description", task["description"] or "None", False),
                ("Created By", f"<@{task['created_by']}>", True),
                ("Created At", format_timestamp(task["created_at"]), True),
            ],
        )

        await send_chunked(interaction, [], embed=embed)


async def setup(bot):
    await bot.add_cog(Task(bot))
