"""
FileName : project.py
FileInfo : This file contains the command for viewing the details
           of a specific project in the TMAS Academy Admin Bot.

           This is separate from projects.py, which handles listing
           multiple projects. The /project command retrieves and
           displays information for one project identified by its ID.
"""

import discord
from discord import app_commands
from discord.ext import commands

from database import get_pool
from formatting import format_hours, format_timestamp, send_chunked


class Project(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @app_commands.guild_only()
    @app_commands.command(
        name="project",
        description="View the details of a specific project.",
    )
    @app_commands.describe(
        project_id="The ID of the project to view.",
    )
    async def project(
        self,
        interaction: discord.Interaction,
        project_id: int,
    ):
        pool = get_pool()

        async with pool.acquire() as db:
            project = await db.fetchrow(
                """
                SELECT
                    projects.id,
                    projects.name,
                    projects.description,
                    projects.created_by,
                    projects.created_at,
                    (
                        SELECT COUNT(*)
                        FROM tasks
                        WHERE tasks.project_id = projects.id
                    ) AS task_count,
                    (
                        SELECT COUNT(*)
                        FROM tasks
                        WHERE tasks.project_id = projects.id
                          AND tasks.status = 'Completed'
                    ) AS completed_task_count,
                    (
                        SELECT COALESCE(SUM(hours), 0)
                        FROM hour_entries
                        WHERE hour_entries.project_id = projects.id
                    ) AS total_hours
                FROM projects
                WHERE projects.id = $1
                """,
                project_id,
            )

        if project is None:
            await interaction.response.send_message(
                f"❌ Project #{project_id} does not exist.",
                ephemeral=True,
            )
            return

        message = (
            f"**Project #{project['id']}**\n"
            f"**Name:** {project['name']}\n"
            f"**Description:** {project['description'] or 'None'}\n"
            f"**Tasks:** {project['completed_task_count']}/"
            f"{project['task_count']} completed\n"
            f"**Logged Hours:** {format_hours(project['total_hours'])} hours\n"
            f"**Created By:** <@{project['created_by']}>\n"
            f"**Created At:** {format_timestamp(project['created_at'])}"
        )

        await send_chunked(interaction, [message])


async def setup(bot):
    await bot.add_cog(Project(bot))
