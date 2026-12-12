"""
FileName : create_task.py
FileInfo : This file contains the task creation logic and
           management commands for the TMAS Academy Admin Bot.
"""

import math
from typing import Literal

import discord
from discord import app_commands
from discord.ext import commands

from database import get_pool
from formatting import format_hours, parse_iso_date, send_chunked

VALID_PRIORITIES = {"Low", "Medium", "High"}


class CreateTask(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @app_commands.guild_only()
    @app_commands.command(
        name="create-task",
        description="Create a new team task.",
    )
    @app_commands.describe(
        title="Short summary of the task.",
        description="Detailed notes for the task.",
        project_id="ID of the project this task belongs to.",
        assignee="Discord member assigned to complete the task.",
        priority="Task priority (Low, Medium, or High).",
        deadline="Optional due date in YYYY-MM-DD format.",
        estimated_hours="Optional estimated hours required.",
    )
    async def create_task(
        self,
        interaction: discord.Interaction,
        title: str,
        description: str,
        project_id: int,
        assignee: discord.Member,
        priority: Literal["Low", "Medium", "High"] = "Medium",
        deadline: str | None = None,
        estimated_hours: float | None = None,
    ):
        cleaned_title = title.strip()
        if not cleaned_title:
            await interaction.response.send_message(
                "❌ Task title cannot be empty.",
                ephemeral=True,
            )
            return

        cleaned_description = description.strip() or None

        if priority not in VALID_PRIORITIES:
            await interaction.response.send_message(
                "❌ Invalid priority. Choose one of: Low, Medium, High.",
                ephemeral=True,
            )
            return

        if deadline is not None:
            try:
                deadline = parse_iso_date(deadline)
            except ValueError as error:
                await interaction.response.send_message(
                    f"❌ {error}",
                    ephemeral=True,
                )
                return

        if estimated_hours is not None and (
            not math.isfinite(estimated_hours) or estimated_hours <= 0
        ):
            await interaction.response.send_message(
                "❌ Estimated hours must be a positive number.",
                ephemeral=True,
            )
            return

        pool = get_pool()

        async with pool.acquire() as db:
            project = await db.fetchrow(
                """
                SELECT id, name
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

            task_id = await db.fetchval(
                """
                INSERT INTO tasks (
                    title,
                    description,
                    assignee_id,
                    project_id,
                    priority,
                    deadline,
                    estimated_hours,
                    created_by
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                RETURNING id
                """,
                cleaned_title,
                cleaned_description,
                assignee.id,
                project_id,
                priority,
                deadline,
                estimated_hours,
                interaction.user.id,
            )

        estimated_text = (
            f"{format_hours(estimated_hours)} hours"
            if estimated_hours is not None
            else "None"
        )

        message = (
            "**Task Created**\n"
            f"**ID:** {task_id}\n"
            f"**Title:** {cleaned_title}\n"
            f"**Project:** {project['name']}\n"
            f"**Assignee:** {assignee.mention}\n"
            f"**Priority:** {priority}\n"
            f"**Deadline:** {deadline or 'None'}\n"
            f"**Estimated Hours:** {estimated_text}"
        )

        await send_chunked(interaction, [message])


async def setup(bot):
    await bot.add_cog(CreateTask(bot))
