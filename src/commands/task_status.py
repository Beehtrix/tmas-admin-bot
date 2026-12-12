"""
FileName : task_status.py
FileInfo : This file contains the command for updating the status
           of a specific task in the TMAS Academy Admin Bot.

           This command allows a user to change a task's status
           between the supported task statuses.
"""

from typing import Literal

import discord
from discord import app_commands
from discord.ext import commands

from database import get_pool

VALID_STATUSES = {
    "Not Started",
    "In Progress",
    "Blocked",
    "Completed",
}


class TaskStatus(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @app_commands.guild_only()
    @app_commands.command(
        name="task-status",
        description="Update the status of a specific task.",
    )
    @app_commands.describe(
        task_id="The ID of the task to update.",
        status="The new status for the task.",
    )
    async def task_status(
        self,
        interaction: discord.Interaction,
        task_id: int,
        status: Literal["Not Started", "In Progress", "Blocked", "Completed"],
    ):
        if status not in VALID_STATUSES:
            await interaction.response.send_message(
                "❌ Invalid status. Choose one of: "
                "Not Started, In Progress, Blocked, Completed.",
                ephemeral=True,
            )
            return

        pool = get_pool()

        async with pool.acquire() as db:
            task = await db.fetchrow(
                """
                SELECT title
                FROM tasks
                WHERE id = $1
                """,
                task_id,
            )

            if task is None:
                await interaction.response.send_message(
                    f"❌ Task #{task_id} does not exist.",
                    ephemeral=True,
                )
                return

            if status == "Completed":
                await db.execute(
                    """
                    UPDATE tasks
                    SET status = $1,
                        completed_at = COALESCE(completed_at, CURRENT_TIMESTAMP)
                    WHERE id = $2
                    """,
                    status,
                    task_id,
                )
            else:
                await db.execute(
                    """
                    UPDATE tasks
                    SET status = $1,
                        completed_at = NULL
                    WHERE id = $2
                    """,
                    status,
                    task_id,
                )

        await interaction.response.send_message(
            f"✅ Task #{task_id} **{task['title']}** status updated to "
            f"**{status}**."
        )


async def setup(bot):
    await bot.add_cog(TaskStatus(bot))
