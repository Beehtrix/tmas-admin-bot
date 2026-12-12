import os
import unittest
from unittest.mock import patch

import config


class ConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base_env = {
            "DISCORD_TOKEN": "token-value",
            "GUILD_ID": "123456789",
            "DATABASE_URL": "postgresql://user:pass@localhost:5432/tmas",
        }

    def test_load_config_valid(self) -> None:
        env = {
            "DISCORD_TOKEN": "  token-value  ",
            "GUILD_ID": " 987654321 ",
            "DATABASE_URL": " postgresql://localhost/db ",
        }
        with (
            patch.object(config, "load_dotenv"),
            patch.dict(os.environ, env, clear=True),
        ):
            settings = config.load_config()

        self.assertEqual(settings.discord_token, "token-value")
        self.assertEqual(settings.guild_id, 987654321)
        self.assertEqual(settings.database_url, "postgresql://localhost/db")

    def test_missing_required_variables_raise_runtime_error(self) -> None:
        for missing_key in ("DISCORD_TOKEN", "GUILD_ID", "DATABASE_URL"):
            env = {k: v for k, v in self.base_env.items() if k != missing_key}
            with (
                self.subTest(missing_key=missing_key),
                patch.object(config, "load_dotenv"),
                patch.dict(os.environ, env, clear=True),
                self.assertRaises(RuntimeError) as context,
            ):
                config.load_config()

            self.assertIn(missing_key, str(context.exception))

    def test_whitespace_discord_token_raises_runtime_error(self) -> None:
        env = {**self.base_env, "DISCORD_TOKEN": "   "}
        with (
            patch.object(config, "load_dotenv"),
            patch.dict(os.environ, env, clear=True),
            self.assertRaises(RuntimeError) as context,
        ):
            config.load_config()

        self.assertIn("DISCORD_TOKEN", str(context.exception))

    def test_invalid_guild_id_raises_runtime_error(self) -> None:
        for bad_guild_id in ("not-an-int", "0", "-42"):
            env = {**self.base_env, "GUILD_ID": bad_guild_id}
            with (
                self.subTest(bad_guild_id=bad_guild_id),
                patch.object(config, "load_dotenv"),
                patch.dict(os.environ, env, clear=True),
                self.assertRaises(RuntimeError) as context,
            ):
                config.load_config()

            self.assertIn("GUILD_ID", str(context.exception))

    def test_get_database_url(self) -> None:
        with (
            patch.object(config, "load_dotenv"),
            patch.dict(os.environ, {"DATABASE_URL": "postgresql://db"}, clear=True),
        ):
            self.assertEqual(config.get_database_url(), "postgresql://db")

        with (
            patch.object(config, "load_dotenv"),
            patch.dict(os.environ, {}, clear=True),
            self.assertRaises(RuntimeError) as context,
        ):
            config.get_database_url()

        self.assertIn("DATABASE_URL", str(context.exception))


if __name__ == "__main__":
    unittest.main()
