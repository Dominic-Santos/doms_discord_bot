import json
import uuid
import discord
from datetime import datetime, timedelta

from .core import DATA_FOLDER
from .helpers import CustomThread, MAINTENANCE_MODE_MESSAGE
from .pokemon import get_store_events

TOURNAMENT_SETTINGS_FILE = f"{DATA_FOLDER}/tournament_settings.json"

MODE_OFF = "off"
MODE_MANUAL = "manual"
MODE_AUTO = "automatic"
MODE_BOTH = "manual + automatic"
MANUAL_MODES = (MODE_MANUAL, MODE_BOTH)
AUTO_MODES = (MODE_AUTO, MODE_BOTH)

# sign-up cut off options and how many hours before the event they close
CUTOFFS = {
    "event start": 0,
    "1 hour before": 1,
    "12 hours before": 12,
    "the day before": 24,
}
DECKLIST_EVENT_TYPES = ("challenge", "cup")
FEATURE_OFF_MESSAGE = "This feature is turned off."
DATE_FORMAT = {"sep": " ", "timespec": "seconds"}


class TournamentModesBot:
    def load_tournament_settings(self):
        try:
            with open(TOURNAMENT_SETTINGS_FILE, "r") as f:
                self.tournament_settings = json.load(f)
        except Exception as e:
            self.logger.warning(
                f"Error loading {TOURNAMENT_SETTINGS_FILE}: {e}"
            )
            self.tournament_settings = {}

    def save_tournament_settings(self):
        try:
            with open(TOURNAMENT_SETTINGS_FILE, "w") as f:
                json.dump(self.tournament_settings, f, indent=4)
        except Exception as e:
            self.logger.error(f"Error saving {TOURNAMENT_SETTINGS_FILE}: {e}")

    def get_tournament_mode(self, guild_id) -> str:
        return self.tournament_settings.get(str(guild_id), {}).get(
            "mode", MODE_OFF
        )

    def guild_settings(self, guild_id) -> dict:
        return self.tournament_settings.setdefault(
            str(guild_id), {"mode": MODE_OFF, "updates": False, "stores": {}}
        )

    def add_tournament_mode_commands(self, group):  # pragma: no cover
        @group.command(
            name="set_mode",
            description="Choose how tournaments for sign-ups are created"
        )
        @discord.option(
            "mode",
            str,
            description="Tournament mode",
            choices=[
                discord.OptionChoice("Off", MODE_OFF),
                discord.OptionChoice("Manual", MODE_MANUAL),
                discord.OptionChoice("Automatic", MODE_AUTO),
                discord.OptionChoice("Manual + Automatic", MODE_BOTH),
            ]
        )
        async def set_mode(ctx, mode: str):
            await self.set_tournament_mode(ctx, mode)

        @group.command(
            name="set_updates",
            description="Post tournament updates in the store events channel"
        )
        @discord.option(
            "updates",
            str,
            description="Show updates",
            choices=[
                discord.OptionChoice("On", "on"),
                discord.OptionChoice("Off", "off"),
            ]
        )
        async def set_updates(ctx, updates: str):
            await self.set_tournament_updates(ctx, updates == "on")

        @group.command(
            name="add_store",
            description="Create tournaments automatically for a store"
        )
        @discord.option("guid", str, description="Store GUID")
        @discord.option(
            "cutoff",
            str,
            description="When sign-ups close",
            choices=list(CUTOFFS)
        )
        async def add_store(ctx, guid: str, cutoff: str):
            await self.add_tournament_store(ctx, guid, cutoff)

        @group.command(
            name="remove_store",
            description="Stop creating tournaments automatically for a store"
        )
        @discord.option("guid", str, description="Store GUID")
        async def remove_store(ctx, guid: str):
            await self.remove_tournament_store(ctx, guid)

        @group.command(
            name="sync",
            description="Create/update automatic tournaments now"
        )
        async def sync(ctx):
            await self.sync_tournaments(ctx)

    async def set_tournament_mode(self, ctx, mode: str):
        self.guild_settings(ctx.guild.id)["mode"] = mode
        self.save_tournament_settings()
        await ctx.respond(f"Tournament mode set to {mode}.", ephemeral=True)

    async def set_tournament_updates(self, ctx, updates: bool):
        self.guild_settings(ctx.guild.id)["updates"] = updates
        self.save_tournament_settings()
        status = "on" if updates else "off"
        await ctx.respond(f"Tournament updates are {status}.", ephemeral=True)

    async def add_tournament_store(self, ctx, guid: str, cutoff: str):
        guid = guid.strip()
        self.guild_settings(ctx.guild.id)["stores"][guid] = cutoff
        self.save_tournament_settings()
        await ctx.respond(
            f"Tournaments for {guid} will close sign-ups at: {cutoff}.",
            ephemeral=True
        )

    async def remove_tournament_store(self, ctx, guid: str):
        stores = self.guild_settings(ctx.guild.id)["stores"]
        if stores.pop(guid.strip(), None) is None:
            await ctx.respond(f"Not tracking {guid}.", ephemeral=True)
            return

        self.save_tournament_settings()
        await ctx.respond(
            f"Stopped creating tournaments for {guid}.", ephemeral=True
        )

    async def sync_tournaments(self, ctx):
        await ctx.defer(ephemeral=True)
        if self.maintenance:
            await ctx.respond(MAINTENANCE_MODE_MESSAGE, ephemeral=True)
            return

        message = await self.sync_guild_events(ctx.guild.id)
        if self.get_tournament_mode(ctx.guild.id) in AUTO_MODES:
            error = await self.sync_auto_tournaments(ctx.guild.id)
            message += (
                " Tournaments synced!" if error is None
                else f" Error fetching tournament events: {error}"
            )

        await ctx.respond(message, ephemeral=True)

    async def post_tournament_update(self, guild_id: str, text: str):
        if not self.guild_settings(guild_id)["updates"]:
            return

        channel = self.get_event_channel(int(guild_id), False)
        if channel is not None:
            await channel.send(text)

    def clear_tournament_signups_for(self, guild_id: str, tournament_id: str):
        self.tournament_signups[guild_id] = [
            signup for signup in self.tournament_signups.get(guild_id, [])
            if signup.get("tournament_id") != tournament_id
        ]

    async def sync_tournaments_task(self):
        self.logger.info("Syncing automatic tournaments...")
        if self.maintenance:
            self.logger.info(
                "Won't sync tournaments, Maintenance mode is active"
            )
            return

        error = await self.sync_auto_tournaments()
        if error is not None:
            self.logger.error(f"Error syncing tournaments: {error}")

    async def sync_auto_tournaments(self, guild_id=None):
        """Returns the fetch error, or None when the sync ran."""
        guilds = {
            gid: settings
            for gid, settings in self.tournament_settings.items()
            if settings["mode"] in AUTO_MODES and settings["stores"]
            and (guild_id is None or gid == str(guild_id))
        }
        guids = list({g for s in guilds.values() for g in s["stores"]})
        if not guids:
            return None

        t = CustomThread(get_store_events, kwargs={"guids": guids})
        t.start()
        events, error = t.join()
        if error is not None:
            return error

        for gid, settings in guilds.items():
            for guid, cutoff in settings["stores"].items():
                await self.sync_store_tournaments(
                    gid, guid, cutoff, events.get(guid, [])
                )

        self.save_tournaments()
        self.save_tournament_signups()
        return None

    async def sync_store_tournaments(
        self, gid: str, guid: str, cutoff: str, events: list
    ):
        now = datetime.now()
        upcoming = sorted(
            (
                e for e in events
                if e.start_date > now
                and not e.type.lower().strip().startswith("league")
            ),
            key=lambda e: e.start_date
        )
        mine = {
            tid: t for tid, t in self.tournaments.items()
            if t.get("source") == "auto" and t.get("guild_id") == gid
            and t.get("store_guid") == guid
            and datetime.fromisoformat(t["start"]) > now
        }

        current = {
            (e.name, e.start_date.isoformat(**DATE_FORMAT))
            for e in upcoming
        }
        known = {(t["event_name"], t["start"]) for t in mine.values()}
        fresh = [
            e for e in upcoming
            if (e.name, e.start_date.isoformat(**DATE_FORMAT)) not in known
        ]

        gone = sorted(
            (
                (tid, t) for tid, t in mine.items()
                if (t["event_name"], t["start"]) not in current
            ),
            key=lambda item: item[1]["start"]
        )
        for tid, tournament in gone:
            # same store and name on a new date means it was rescheduled
            moved = next(
                (e for e in fresh if e.name == tournament["event_name"]), None
            )
            self.clear_tournament_signups_for(gid, tid)
            if moved is None:
                del self.tournaments[tid]
                await self.post_tournament_update(
                    gid,
                    f"Tournament **{tournament['name']}** was canceled, "
                    "sign-ups were cleared."
                )
                continue

            fresh.remove(moved)
            tournament.update(self.auto_tournament_fields(moved, cutoff))
            tournament["reminded"] = False
            await self.post_tournament_update(
                gid,
                f"Tournament **{tournament['name']}** moved to "
                f"{tournament['start']}, sign-ups were cleared and now "
                f"close at {tournament['expires_at']}."
            )

        for event in fresh:
            fields = self.auto_tournament_fields(event, cutoff)
            if datetime.fromisoformat(fields["expires_at"]) <= now:
                continue

            self.tournaments[f"auto_{uuid.uuid4().hex[:8]}"] = {
                "name": f"{event.name} ({fields['start']})",
                "format": "standard",
                "created_at": now.isoformat(**DATE_FORMAT),
                "guild_id": gid,
                "source": "auto",
                "store_guid": guid,
                "event_name": event.name,
                "reminded": False,
                **fields,
            }
            await self.post_tournament_update(
                gid,
                f"Tournament **{event.name}** created, sign-ups close at "
                f"{fields['expires_at']}."
            )

    @staticmethod
    def auto_tournament_fields(event, cutoff: str) -> dict:
        closes = event.start_date - timedelta(hours=CUTOFFS[cutoff])
        return {
            "start": event.start_date.isoformat(**DATE_FORMAT),
            "expires_at": closes.isoformat(**DATE_FORMAT),
            "require_decklist": any(
                t in event.type.lower() for t in DECKLIST_EVENT_TYPES
            ),
        }

    async def tournament_reminders_task(self):
        if self.maintenance:
            return

        now = datetime.now()
        changed = False
        for tournament in self.tournaments.values():
            gid = tournament.get("guild_id")
            if not gid or tournament.get("reminded"):
                continue

            try:
                closes = datetime.fromisoformat(tournament["expires_at"])
            except (KeyError, ValueError):
                continue

            remaining = closes - now
            if timedelta(0) < remaining <= timedelta(hours=1):
                tournament["reminded"] = True
                changed = True
                minutes = int(remaining.total_seconds() // 60) + 1
                await self.post_tournament_update(
                    gid,
                    f"Sign-ups for **{tournament['name']}** close in "
                    f"{minutes} minute(s)!"
                )

        if changed:
            self.save_tournaments()
