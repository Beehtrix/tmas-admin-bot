"""
FileName : export_hours.py
FileInfo : This file contains the command that exports volunteer
           hours as a CSV attachment.

           Leads download the records for volunteer verification
           outside Discord. The command is limited to members with
           Manage Server, like /project-hours.
"""

import csv
import io

import discord
from discord import app_commands
from discord.ext import commands

from database import get_pool
from formatting import format_hours, parse_iso_date

CSV_HEADER = ("Date", "Volunteer", "Project", "Task", "Hours", "Description")


def build_hours_csv(rows) -> str:
    """Return the export as CSV text.

    Each row is a mapping with date, volunteer, project, task, hours and
    description. The csv module does the quoting, so a comma or a quote in a
    description cannot break the file.
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_HEADER)
    for row in rows:
        writer.writerow(
            [
                row.get("date") or "",
                row.get("volunteer") or "",
                row.get("project") or "",
                row.get("task") or "",
                format_hours(row["hours"]) if row.get("hours") is not None else "",
                row.get("description") or "",
            ]
        )
    return buffer.getvalue()


def normalize_filters(project_id, start_date, end_date):
    """Check the optional filters and return them back.

    Dates go through parse_iso_date, so a bad date is a clear error rather than
    an empty export, and an end before the start is refused for the same reason.
    """
    start = parse_iso_date(start_date) if start_date else None
    end = parse_iso_date(end_date) if end_date else None
    if start and end and end < start:
        raise ValueError("The end date is before the start date.")
    return (project_id, start, end)


class ExportHours(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.command(
        name="export-hours",
        description="Download logged volunteer hours as a CSV file.",
    )
    @app_commands.describe(
        project_id="Optional: only hours for this project.",
        start_date="Optional: first day to include, YYYY-MM-DD.",
        end_date="Optional: last day to include, YYYY-MM-DD.",
    )
    async def export_hours(
        self,
        interaction: discord.Interaction,
        project_id: int | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ):
        guild_permissions = getattr(interaction.user, "guild_permissions", None)
        if interaction.guild is None or not getattr(
            guild_permissions,
            "manage_guild",
            False,
        ):
            await interaction.response.send_message(
                "❌ You do not have permission to export hours.",
                ephemeral=True,
            )
            return

        try:
            project_id, start_date, end_date = normalize_filters(
                project_id, start_date, end_date
            )
        except ValueError as error:
            await interaction.response.send_message(f"❌ {error}", ephemeral=True)
            return

        pool = get_pool()

        async with pool.acquire() as db:
            records = await db.fetch(
                """
                SELECT
                    hour_entries.date,
                    COALESCE(users.display_name, 'User ' || hour_entries.user_id) AS volunteer,
                    projects.name AS project,
                    tasks.title AS task,
                    hour_entries.hours,
                    hour_entries.description
                FROM hour_entries
                LEFT JOIN users ON users.id = hour_entries.user_id
                LEFT JOIN projects ON projects.id = hour_entries.project_id
                LEFT JOIN tasks ON tasks.id = hour_entries.task_id
                WHERE ($1::bigint IS NULL OR hour_entries.project_id = $1)
                  AND ($2::date IS NULL OR hour_entries.date >= $2)
                  AND ($3::date IS NULL OR hour_entries.date <= $3)
                ORDER BY hour_entries.date, volunteer
                """,
                project_id,
                start_date,
                end_date,
            )

        rows = [dict(record) for record in records]
        csv_text = build_hours_csv(rows)
        await interaction.response.send_message(
            f"📄 {len(rows)} hour entr{'y' if len(rows) == 1 else 'ies'} exported.",
            file=discord.File(io.BytesIO(csv_text.encode("utf-8")), filename="volunteer-hours.csv"),
            ephemeral=True,
        )


async def setup(bot):
    await bot.add_cog(ExportHours(bot))
