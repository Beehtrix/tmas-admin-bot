"""
FileName : my_tasks.py
FileInfo : This file contains the command for viewing tasks
           assigned to the current user in the TMAS Academy
           Admin Bot.

           The /my-tasks command retrieves and displays the tasks
           assigned to the user running the command.
"""

import discord
from discord import app_commands
from discord.ext import commands

from database import get_pool
from formatting import send_chunked


class MyTasks(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @app_commands.guild_only()
    @app_commands.command(
        name="my-tasks",
        description="Show tasks assigned to you.",
    )
    @app_commands.describe(
        include_completed="Whether to include completed tasks.",
    )
    async def my_tasks(
        self,
        interaction: discord.Interaction,
        include_completed: bool = False,
    ):
        pool = get_pool()

        async with pool.acquire() as db:
            tasks = await db.fetch(
                """
                SELECT
                    tasks.id,
                    tasks.title,
                    projects.name,
                    tasks.status,
                    tasks.priority,
                    tasks.deadline
                FROM tasks
                JOIN projects
                    ON tasks.project_id = projects.id
                WHERE tasks.assignee_id = $1
                  AND ($2::boolean OR tasks.status != 'Completed')
                ORDER BY
                    CASE WHEN tasks.status = 'Completed' THEN 1 ELSE 0 END,
                    CASE tasks.priority
                        WHEN 'High' THEN 1
                        WHEN 'Medium' THEN 2
                        WHEN 'Low' THEN 3
                        ELSE 4
                    END,
                    tasks.deadline IS NULL,
                    tasks.deadline,
                    tasks.id
                """,
                interaction.user.id,
                include_completed,
            )

        if not tasks:
            empty_message = (
                "You have no assigned tasks."
                if include_completed
                else (
                    "You have no open assigned tasks. "
                    "Set include_completed to true to include completed tasks."
                )
            )
            await interaction.response.send_message(empty_message)
            return

        lines = ["**Your Tasks**"]

        for task_id, title, project_name, status, priority, deadline in tasks:
            lines.append(
                f"**#{task_id}. {title}**\n"
                f"**Project:** {project_name}\n"
                f"**Status:** {status}\n"
                f"**Priority:** {priority}\n"
                f"**Deadline:** {deadline or 'None'}"
            )

        await send_chunked(interaction, lines)


async def setup(bot):
    await bot.add_cog(MyTasks(bot))
