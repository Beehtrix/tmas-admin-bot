"""Shared formatting, date parsing, and Discord message chunking helpers."""

from datetime import datetime, timedelta, timezone

import discord

DISCORD_MESSAGE_LIMIT = 2000
UTC_TZ = timezone(timedelta(0))


def format_hours(hours: float) -> str:
    """Format a float hour count without unnecessary trailing decimals."""
    rounded = round(float(hours), 2)

    if rounded == int(rounded):
        return str(int(rounded))

    return f"{rounded:.2f}".rstrip("0").rstrip(".")


def format_timestamp(value: object) -> str:
    """Format a database timestamp value consistently for Discord output."""
    if value is None:
        return "None"

    if isinstance(value, datetime):
        if value.tzinfo is not None:
            value = value.astimezone(UTC_TZ)
        return value.strftime("%Y-%m-%d %H:%M UTC")

    return str(value)


def parse_iso_date(value: str) -> str:
    """Validate and return an exact YYYY-MM-DD date string."""
    cleaned = value.strip()

    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d")
    except ValueError as error:
        raise ValueError("Invalid date. Use the format YYYY-MM-DD.") from error

    if parsed.strftime("%Y-%m-%d") != cleaned:
        raise ValueError("Invalid date. Use the format YYYY-MM-DD.")

    return cleaned


def _split_long_block(text: str, limit: int) -> list[str]:
    """Split a single block exceeding the message limit into bounded slices."""
    parts: list[str] = []
    remaining = text

    while len(remaining) > limit:
        split_at = remaining.rfind("\n", 0, limit + 1)
        if split_at <= 0:
            split_at = remaining.rfind(" ", 0, limit + 1)

        if split_at > 0:
            head = remaining[:split_at].rstrip()
            tail = remaining[split_at + 1 :].lstrip()
            if head:
                parts.append(head)
                remaining = tail
                continue

        parts.append(remaining[:limit])
        remaining = remaining[limit:]

    if remaining:
        parts.append(remaining)

    return parts


def split_message(
    lines: list[str],
    limit: int = DISCORD_MESSAGE_LIMIT,
) -> list[str]:
    """Group non-empty lines into Discord-sized chunks under the character limit."""
    if limit <= 0:
        raise ValueError("Message limit must be positive.")

    chunks: list[str] = []
    current = ""

    for line in lines:
        if not line:
            continue

        if len(line) > limit:
            if current:
                chunks.append(current)
                current = ""
            parts = _split_long_block(line, limit)
            chunks.extend(parts[:-1])
            current = parts[-1]
            continue

        candidate = line if not current else f"{current}\n\n{line}"
        if len(candidate) > limit:
            chunks.append(current)
            current = line
        else:
            current = candidate

    if current:
        chunks.append(current)

    return chunks


async def send_chunked(
    interaction: discord.Interaction,
    lines: list[str],
    *,
    ephemeral: bool = False,
) -> None:
    """Send lines as one or more Discord messages within the character limit."""
    chunks = split_message(lines)
    if not chunks:
        return

    if interaction.response.is_done():
        await interaction.followup.send(chunks[0], ephemeral=ephemeral)
    else:
        await interaction.response.send_message(chunks[0], ephemeral=ephemeral)

    for chunk in chunks[1:]:
        await interaction.followup.send(chunk, ephemeral=ephemeral)
