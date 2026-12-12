import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import discord
from discord import app_commands
from discord.ext import commands

import bot as admin_bot


class BotExtensionsTests(unittest.IsolatedAsyncioTestCase):
    def test_all_command_modules_are_registered(self) -> None:
        commands_dir = (
            Path(__file__).resolve().parent.parent / "src" / "commands"
        )
        discovered = sorted(
            f"commands.{path.stem}"
            for path in commands_dir.glob("*.py")
            if path.stem != "__init__"
        )

        self.assertEqual(sorted(admin_bot.EXTENSIONS), discovered)

    async def test_admin_bot_close_closes_database(self) -> None:
        client = admin_bot.AdminBot(
            guild_id=12345,
            database_url="postgresql://localhost/test",
        )
        with (
            patch.object(
                admin_bot,
                "close_database",
                new_callable=AsyncMock,
            ) as mock_close_db,
            patch.object(
                commands.Bot,
                "close",
                new_callable=AsyncMock,
            ) as mock_super_close,
        ):
            await client.close()

        mock_close_db.assert_awaited_once()
        mock_super_close.assert_awaited_once()

    async def test_on_app_command_error_sends_ephemeral_response(self) -> None:
        client = admin_bot.AdminBot(
            guild_id=12345,
            database_url="postgresql://localhost/test",
        )
        interaction = MagicMock(spec=discord.Interaction)
        interaction.response = MagicMock()
        interaction.response.is_done.return_value = False
        interaction.response.send_message = AsyncMock()
        interaction.followup = MagicMock()
        interaction.followup.send = AsyncMock()

        await client.on_app_command_error(
            interaction,
            app_commands.MissingPermissions(["manage_guild"]),
        )
        interaction.response.send_message.assert_awaited_once()
        _, kwargs = interaction.response.send_message.call_args
        self.assertTrue(kwargs["ephemeral"])


if __name__ == "__main__":
    unittest.main()
