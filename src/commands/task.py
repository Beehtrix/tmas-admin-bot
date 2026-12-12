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
from formatting import format_hours, format_timestamp, send_chunked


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

        message = (
            f"**Task #{task['id']}**\n"
            f"**Title:** {task['title']}\n"
            f"**Description:** {task['description'] or 'None'}\n"
            f"**Project:** {task['name']}\n"
            f"**Assignee:** <@{task['assignee_id']}>\n"
            f"**Status:** {task['status']}\n"
            f"**Priority:** {task['priority']}\n"
            f"**Deadline:** {task['deadline'] or 'None'}\n"
            f"**Estimated Hours:** {estimated}\n"
            f"**Created By:** <@{task['created_by']}>\n"
            f"**Created At:** {format_timestamp(task['created_at'])}\n"
            f"**Completed At:** {completed}"
        )

        await send_chunked(interaction, [message])


async def setup(bot):
    await bot.add_cog(Task(bot))
