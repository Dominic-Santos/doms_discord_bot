import unittest
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock, AsyncMock, mock_open
from src.bot import Bot


class MockCtx():
    def __init__(self):
        self.guild = MagicMock(id=202)
        self.author = MagicMock(id=7, mention="@player")

    async def respond(self, message, ephemeral=False, **kwargs):
        self.last_response = message

    async def defer(self, ephemeral=False):
        return


def make_event(name, type_, start):
    e = MagicMock(type=type_, start_date=start)
    e.name = name
    return e


def settings(mode="manual", updates=False, stores=None):
    return {"202": {"mode": mode, "updates": updates, "stores": stores or {}}}


class TestTournamentModes(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        file_patch = patch("builtins.open", mock_open(read_data="{}"))
        file_patch.start()
        self.addCleanup(file_patch.stop)
        self.b = Bot("faketoken", False, "123")
        self.b.bot = MagicMock()
        self.channel = MagicMock(send=AsyncMock())
        self.b.bot.get_channel.return_value = self.channel
        self.b.event_channels = {"202": {"store": 5}}
        self.ctx = MockCtx()

    def test_settings_load_and_save(self):
        b = self.b
        with patch("builtins.open", mock_open(read_data='{"1": {}}')):
            b.load_tournament_settings()
        assert b.tournament_settings == {"1": {}}
        with patch("builtins.open", side_effect=OSError("nope")):
            b.load_tournament_settings()
            b.save_tournament_settings()
        assert b.tournament_settings == {}
        assert b.get_tournament_mode(202) == "off"

    async def test_admin_settings_commands(self):
        b, ctx = self.b, self.ctx
        await b.set_tournament_mode(ctx, "automatic")
        assert b.get_tournament_mode(202) == "automatic"
        await b.set_tournament_updates(ctx, True)
        assert "on" in ctx.last_response
        await b.set_tournament_updates(ctx, False)
        assert "off" in ctx.last_response
        await b.add_tournament_store(ctx, " abc ", "1 hour before")
        assert b.tournament_settings["202"]["stores"] == {
            "abc": "1 hour before"
        }
        await b.remove_tournament_store(ctx, "zzz")
        assert ctx.last_response == "Not tracking zzz."
        await b.remove_tournament_store(ctx, "abc")
        assert b.tournament_settings["202"]["stores"] == {}

    async def test_signup_and_create_gated_by_mode(self):
        b, ctx = self.b, self.ctx
        await b.create_tournament(ctx, "Cup", "2099-01-01 10:00:00", "standard")
        assert ctx.last_response == "This feature is turned off."
        await b.tournament_signup_url(ctx, "A", 1, 1990, "url")
        assert ctx.last_response == "This feature is turned off."
        await b.tournament_signup(ctx, "A", 1, 1990, "deck")
        assert ctx.last_response == "This feature is turned off."

        b.tournament_settings = settings("automatic")
        await b.create_tournament(ctx, "Cup", "2099-01-01 10:00:00", "standard")
        assert "automatic mode" in ctx.last_response

        b.tournament_settings = settings("manual + automatic")
        await b.create_tournament(
            ctx, "Cup", "2099-01-01 10:00:00", "standard", False
        )
        tournament = b.tournaments["cup"]
        assert tournament["require_decklist"] is False
        assert tournament["guild_id"] == "202"
        assert tournament["source"] == "manual"

    async def test_signup_without_decklist(self):
        b, ctx = self.b, self.ctx
        b.tournament_settings = settings()
        b.tournaments["cup"] = {
            "name": "Cup", "format": "expanded", "guild_id": "202",
            "expires_at": "2099-01-01 10:00:00", "require_decklist": False,
        }
        b.tournaments["other"] = {
            "name": "Other", "guild_id": "999",
            "expires_at": "2099-01-01 10:00:00",
        }
        assert list(b.get_open_tournaments(guild_id=202)) == ["cup"]

        await b.tournament_signup_url(ctx, "Ash", 12, 1990, None, "cup")
        assert ctx.last_response == (
            "Tournament output channel is not set for this server."
        )

        b.tournament_channels = {"202": 9}
        await b.tournament_signup_url(ctx, "Ash", 12, 1990, None, "cup")
        assert ctx.last_response == "Tournament signup has been processed!"
        assert "Tournament: Cup" in self.channel.send.await_args.args[0]
        signup = b.tournament_signups["202"][0]
        assert signup["limitless_url"] is None
        assert signup["tournament_id"] == "cup"

        await b.tournament_signup(ctx, "Ash", 12, 1990, "unused", "cup")
        assert len(b.tournament_signups["202"]) == 1

    def test_signup_modal_fields(self):
        with patch("src.bot_tournament.CommandModal") as modal:
            self.b.create_signup_modal("cup", require_deck=False)
            self.b.create_signup_modal("cup", "url")
        assert len(modal.call_args_list[0].args[1]) == 3
        assert len(modal.call_args_list[1].args[1]) == 4

    async def test_sync_command(self):
        b, ctx = self.b, self.ctx
        await b.sync_tournaments(ctx)
        assert ctx.last_response == "Nothing to sync"
        b.events_following = {"202": ["s1"]}
        b.update_guild_events = AsyncMock()
        with patch("src.bot_events.get_store_events") as fetch:
            fetch.return_value = {"s1": []}
            await b.sync_tournaments(ctx)
        assert ctx.last_response == "Events synced successfully!"
        b.update_guild_events.assert_awaited_once()
        b.events_following = {}

        b.tournament_settings = settings(
            "automatic", stores={"s1": "event start"}
        )
        with patch("src.bot_tournament_modes.get_store_events") as fetch:
            fetch.side_effect = Exception("boom")
            await b.sync_tournaments(ctx)
            assert "boom" in ctx.last_response
            fetch.side_effect = None
            fetch.return_value = {}
            await b.sync_tournaments(ctx)
            assert ctx.last_response == "Nothing to sync Tournaments synced!"

        b.tournament_settings = settings("automatic")
        assert await b.sync_auto_tournaments() is None

    async def test_sync_creates_moves_and_cancels(self):
        b = self.b
        b.tournament_settings = settings(
            "automatic", updates=True,
            stores={"s1": "1 hour before", "s2": "the day before"}
        )
        base = datetime.now() + timedelta(days=5)
        events = {
            "s1": [
                make_event("League Challenge", "Challenge", base),
                make_event("Weekly League", "League", base),
                make_event("Casual", "Casual Night", base),
            ],
            "s2": [make_event(
                "Soon", "Cup", datetime.now() + timedelta(hours=2)
            )],
        }
        with patch("src.bot_tournament_modes.get_store_events") as fetch:
            fetch.return_value = events
            await b.sync_tournaments_task()

            created = list(b.tournaments.values())
            assert sorted(t["event_name"] for t in created) == [
                "Casual", "League Challenge"
            ]
            by_name = {t["event_name"]: t for t in created}
            challenge = by_name["League Challenge"]
            assert challenge["require_decklist"] is True
            assert by_name["Casual"]["require_decklist"] is False
            assert challenge["expires_at"] == (
                base - timedelta(hours=1)
            ).isoformat(sep=" ", timespec="seconds")
            assert self.channel.send.await_count == 2

            # nothing changed: nothing happens
            self.channel.send.reset_mock()
            await b.sync_tournaments_task()
            assert self.channel.send.await_count == 0

            # reschedule one, cancel the other
            tid = next(
                t for t, v in b.tournaments.items()
                if v["event_name"] == "League Challenge"
            )
            b.tournament_signups = {"202": [
                {"tournament_id": tid}, {"tournament_id": "x"}
            ]}
            b.tournaments["manual"] = {"source": "manual", "guild_id": "202"}
            b.tournaments[tid]["reminded"] = True
            later = base + timedelta(days=1)
            events["s1"] = [make_event("League Challenge", "Challenge", later)]
            await b.sync_tournaments_task()

            assert b.tournament_signups["202"] == [{"tournament_id": "x"}]
            moved = b.tournaments[tid]
            assert moved["start"] == later.isoformat(sep=" ", timespec="seconds")
            assert moved["reminded"] is False
            assert not any(
                v.get("event_name") == "Casual" for v in b.tournaments.values()
            )
            assert "manual" in b.tournaments
            texts = [c.args[0] for c in self.channel.send.await_args_list]
            assert any("moved" in t for t in texts)
            assert any("canceled" in t for t in texts)

    async def test_sync_task_maintenance_and_error(self):
        b = self.b
        b.maintenance = True
        with patch("src.bot_tournament_modes.get_store_events") as fetch:
            await b.sync_tournaments_task()
            fetch.assert_not_called()

            b.maintenance = False
            b.tournament_settings = settings("automatic", stores={"s": "x"})
            fetch.side_effect = Exception("down")
            await b.sync_tournaments_task()

    async def test_updates_need_flag_and_channel(self):
        b = self.b
        await b.post_tournament_update("202", "hi")
        self.channel.send.assert_not_called()

        b.tournament_settings = settings(updates=True)
        b.event_channels = {}
        await b.post_tournament_update("202", "hi")
        self.channel.send.assert_not_called()

    async def test_reminders(self):
        b = self.b
        b.tournament_settings = settings(updates=True)

        def at(**delta):
            return (datetime.now() + timedelta(**delta)).isoformat(
                sep=" ", timespec="seconds"
            )

        b.tournaments = {
            "soon": {"name": "Soon", "guild_id": "202",
                     "expires_at": at(minutes=30)},
            "later": {"name": "Later", "guild_id": "202",
                      "expires_at": at(hours=3)},
            "closed": {"name": "Closed", "guild_id": "202",
                       "expires_at": at(minutes=-5)},
            "done": {"name": "Done", "guild_id": "202", "reminded": True,
                     "expires_at": at(minutes=10)},
            "legacy": {"name": "Legacy", "expires_at": at(minutes=10)},
            "broken": {"name": "Broken", "guild_id": "202",
                       "expires_at": "bad"},
            "missing": {"name": "Missing", "guild_id": "202"},
        }
        b.maintenance = True
        await b.tournament_reminders_task()
        self.channel.send.assert_not_called()

        b.maintenance = False
        await b.tournament_reminders_task()
        self.channel.send.assert_awaited_once()
        assert "Soon" in self.channel.send.await_args.args[0]
        assert b.tournaments["soon"]["reminded"] is True

        await b.tournament_reminders_task()
        self.channel.send.assert_awaited_once()

    async def test_remove_everything_keeps_other_servers(self):
        b, ctx = self.b, self.ctx
        ctx.guild.leave = AsyncMock()
        ctx.guild.fetch_scheduled_events = AsyncMock(return_value=[])
        b.tournament_settings = {**settings(), "999": {"mode": "manual"}}
        b.tournaments = {
            "mine": {"guild_id": "202"},
            "legacy": {},
            "theirs": {"guild_id": "999"},
        }
        await b.remove_everything(ctx, "123", "REMOVE")
        assert list(b.tournaments) == ["theirs"]
        assert list(b.tournament_settings) == ["999"]
