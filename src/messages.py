import re

import discord

MESSAGE_LIMIT = 2000
# room to close a code block at the end of a chunk and reopen it in the next
FENCE_RESERVE = 12


def split_message(text: str, limit: int = MESSAGE_LIMIT) -> list:
    if len(text) <= limit:
        return [text]

    room = limit - FENCE_RESERVE if "```" in text else limit
    pieces = [
        line[i:i + room]
        for line in text.splitlines(keepends=True)
        for i in range(0, len(line), room)
    ]

    chunks, current = [], ""
    for piece in pieces:
        if len(current) + len(piece) > room:
            chunks.append(current)
            current = ""
        current += piece
    chunks.append(current)

    result, reopen = [], ""
    for chunk in chunks:
        chunk = reopen + chunk
        reopen = ""
        if chunk.count("```") % 2:
            language = re.findall(r"```(\w*)", chunk)[-1]
            reopen = f"```{language}\n"
            chunk = chunk.rstrip("\n") + "\n```"
        result.append(chunk)
    return result


async def respond_chunked(respond, content, **kwargs):
    """Send content through respond, split over several messages if needed."""
    if not isinstance(content, str):
        return await respond(content, **kwargs)

    chunks = split_message(content)
    result = await respond(chunks[0], **kwargs)
    for chunk in chunks[1:]:
        await respond(chunk, ephemeral=kwargs.get("ephemeral", False))
    return result


class ChunkedContext(discord.ApplicationContext):
    async def respond(self, content=None, **kwargs):
        return await respond_chunked(
            super().respond, content, **kwargs
        )


def install_chunked_responses(bot):
    """Make every slash command context split long responses."""
    original = bot.get_application_context

    async def get_application_context(interaction, cls=ChunkedContext):
        return await original(interaction, cls)

    bot.get_application_context = get_application_context
