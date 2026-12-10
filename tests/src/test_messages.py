import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from src.messages import (
    ChunkedContext, install_chunked_responses, respond_chunked, split_message
)


class TestSplitMessage(unittest.TestCase):
    def test_short_message_is_untouched(self):
        self.assertEqual(split_message("hello"), ["hello"])

    def test_splits_on_lines_within_limit(self):
        text = "\n".join(f"line {i}" for i in range(50))
        chunks = split_message(text, limit=100)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(c) <= 100 for c in chunks))
        self.assertEqual("".join(chunks), text)

    def test_long_line_is_hard_split(self):
        chunks = split_message("a" * 250, limit=100)
        self.assertEqual([len(c) for c in chunks], [100, 100, 50])

    def test_code_block_is_closed_and_reopened(self):
        text = "```text\n" + "\n".join(f"row {i}" for i in range(40)) + "\n```"
        chunks = split_message(text, limit=120)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertLessEqual(len(chunk), 120)
            self.assertEqual(chunk.count("```") % 2, 0)
            self.assertTrue(chunk.startswith("```text"))


class TestRespondChunked(unittest.TestCase):
    def test_sends_every_chunk_and_keeps_ephemeral(self):
        respond = AsyncMock(return_value="first")
        result = asyncio.run(
            respond_chunked(respond, "x" * 4500, ephemeral=True, view="v")
        )
        self.assertEqual(result, "first")
        self.assertEqual(respond.await_count, 3)
        respond.assert_any_await("x" * 2000, ephemeral=True, view="v")
        respond.assert_any_await("x" * 2000, ephemeral=True)

    def test_non_text_is_passed_through(self):
        respond = AsyncMock()
        asyncio.run(respond_chunked(respond, None, embed="e"))
        respond.assert_awaited_once_with(None, embed="e")

    def test_context_respond_uses_chunking(self):
        ctx = ChunkedContext.__new__(ChunkedContext)
        with patch(
            "discord.ApplicationContext.respond", new=AsyncMock()
        ) as parent:
            asyncio.run(ctx.respond("y" * 2500, ephemeral=True))
        self.assertEqual(parent.await_count, 2)

    def test_install_uses_chunked_context(self):
        bot = MagicMock()
        original = AsyncMock(return_value="ctx")
        bot.get_application_context = original
        install_chunked_responses(bot)
        result = asyncio.run(bot.get_application_context("interaction"))
        self.assertEqual(result, "ctx")
        original.assert_awaited_once_with("interaction", ChunkedContext)
