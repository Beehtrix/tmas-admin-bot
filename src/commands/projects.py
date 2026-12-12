"""
FileName : projects.py
FileInfo : This file contains the command for listing projects
           in the TMAS Academy Admin Bot.

           The /projects command retrieves and displays every
           project stored in the database.
"""

import discord
from discord import app_commands
from discord.ext import commands

from database import get_pool
from formatting import send_chunked


class Projects(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @app_commands.guild_only()
    @app_commands.command(
        name="projects",
        description="List all projects."
    )
    async def list_projects(
        self,
        interaction: discord.Interaction
    ):
        pool = get_pool()

        async with pool.acquire() as db:
            projects = await db.fetch(
                """
                SELECT id, name, description
                FROM projects
                ORDER BY id
                """
            )

        if not projects:
            await interaction.response.send_message(
                "There are no projects yet."
            )
            return

        lines = ["**Projects**"]

        for project_id, name, description in projects:
            lines.append(
                f"**{project_id}. {name}**\n"
                f"{description or 'No description'}"
            )

        await send_chunked(interaction, lines)

async def setup(bot):
    await bot.add_cog(Projects(bot))