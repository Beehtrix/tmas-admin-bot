"""
FileName : create_project.py
FileInfo : This file contains the command for creating a new
           project in the TMAS Academy Admin Bot.

           The /create-project command creates and stores a new
           project in the database.
"""

import discord
from discord import app_commands
from discord.ext import commands

from database import get_pool
from formatting import send_chunked


class CreateProject(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @app_commands.guild_only()
    @app_commands.command(
        name="create-project",
        description="Create a new project.",
    )
    @app_commands.describe(
        name="Name of the new project.",
        description="Optional summary of the project's purpose.",
    )
    async def create_project(
        self,
        interaction: discord.Interaction,
        name: str,
        description: str | None = None,
    ):
        cleaned_name = name.strip()
        if not cleaned_name:
            await interaction.response.send_message(
                "❌ Project name cannot be empty.",
                ephemeral=True,
            )
            return

        cleaned_description = (
            description.strip() or None if description is not None else None
        )

        pool = get_pool()

        async with pool.acquire() as db:
            project_id = await db.fetchval(
                """
                INSERT INTO projects (name, description, created_by)
                VALUES ($1, $2, $3)
                RETURNING id
                """,
                cleaned_name,
                cleaned_description,
                interaction.user.id,
            )

        message = (
            "**Project Created**\n"
            f"**ID:** {project_id}\n"
            f"**Name:** {cleaned_name}\n"
            f"**Description:** {cleaned_description or 'None'}"
        )

        await send_chunked(interaction, [message])


async def setup(bot):
    await bot.add_cog(CreateProject(bot))
