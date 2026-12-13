"""Main entry point for the TMAS Academy Admin Bot."""

import logging

import discord
from discord import app_commands
from discord.ext import commands

from config import load_config
from database import close_database, initialize_database

logger = logging.getLogger("tmas_admin_bot")

EXTENSIONS: tuple[str, ...] = (
    "commands.create_project",
    "commands.projects",
    "commands.project",
    "commands.create_task",
    "commands.task",
    "commands.task_status",
    "commands.complete_task",
    "commands.my_tasks",
    "commands.log_hours",
    "commands.my_hours",
    "commands.project_hours",
    "commands.project_tasks",
)


class AdminBot(commands.Bot):
    """Discord bot client with lifecycle hooks for database and slash commands."""

    def __init__(self, guild_id: int, database_url: str):
        intents = discord.Intents.default()
        super().__init__(
            command_prefix="!",
            intents=intents,
        )
        self.guild_id = guild_id
        self.database_url = database_url
        self.tree.on_error = self.on_app_command_error

    async def setup_hook(self) -> None:
        """Initialize the database, load command extensions, and sync guild commands."""
        await initialize_database(self.database_url)

        for extension in EXTENSIONS:
            await self.load_extension(extension)

        guild = discord.Object(id=self.guild_id)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)

        logger.info("Loaded %d extensions and synced guild commands.", len(EXTENSIONS))

    async def close(self) -> None:
        """Close the database pool alongside Discord client shutdown."""
        try:
            await close_database()
        finally:
            await super().close()

    async def on_ready(self) -> None:
        logger.info("Logged in as %s", self.user)

    async def on_app_command_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError,
    ) -> None:
        """Send an ephemeral fallback response for slash command failures."""
        if isinstance(error, app_commands.MissingPermissions):
            message = "❌ You do not have permission to run this command."
        elif isinstance(error, app_commands.NoPrivateMessage):
            message = "❌ This command can only be used inside a server."
        else:
            logger.exception("Unhandled error in app command", exc_info=error)
            message = "❌ An unexpected error occurred while running this command."

        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)


def main() -> None:
    """Configure logging, validate settings, and run the bot."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = load_config()
    bot = AdminBot(
        guild_id=settings.guild_id,
        database_url=settings.database_url,
    )
    bot.run(settings.discord_token)


if __name__ == "__main__":
    main()
