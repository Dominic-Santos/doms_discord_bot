import datetime
import discord

from discord.ext import tasks

from .core import DATA_FOLDER
from .helpers import create_logger, check_dir
from .messages import install_chunked_responses
from .bot_decklist import DecklistBot
from .bot_legalcards import LegalCardsBot
from .bot_newsfeed import NewsfeedBot
from .bot_admin import AdminBot
from .bot_events import EventsBot
from .bot_tournament import TournamentBot
from .bot_tournament_modes import TournamentModesBot


class Bot(
    DecklistBot, LegalCardsBot, NewsfeedBot, AdminBot, EventsBot,
    TournamentBot, TournamentModesBot
):
    def __init__(
            self, token: str, maintenance_mode: bool, password: str,
            banned_sets: list = []
    ):
        self.bot = discord.Bot()
        install_chunked_responses(self.bot)
        self.token = token
        self.maintenance = maintenance_mode
        self.password = password
        self.banned_sets = banned_sets
        self.tournament_signup_expires_at = None
        self.tournaments = {}
        self.tournament_signups = {}
        self.logger = create_logger("decklist_bot", filename="logs/bot.log")
        check_dir(DATA_FOLDER)

        self.load_legal_cards()
        self.load_user_decklists()
        self.load_tournament_channels()
        self.load_tournaments()
        self.load_tournament_signups()
        self.load_tournament_settings()
        self.load_newsfeed_channels()
        self.load_events_data()
        self.load_banned_cards()
        self.load_card_sets()
        self.load_card_database()
        self.add_commands()

    def add_commands(self):
        self.domsbot = self.bot.create_group(
            "domsbot", "Dom's bot admin commands"
        )
        self.domsbot_tournament = self.domsbot.create_subgroup(
            "tournament", "Set up tournament sign-ups"
        )
        self.domsbot_newsfeed = self.domsbot.create_subgroup(
            "newsfeed", "Set up the newsfeed"
        )
        self.domsbot_cards = self.domsbot.create_subgroup(
            "cards", "Manage card legality data"
        )
        self.domsbot_data = self.domsbot.create_subgroup(
            "data", "Manage bot data"
        )
        self.add_event_commands()
        self.add_newsfeed_commands()
        self.add_legal_cards_commands()
        self.add_decklist_commands()
        self.add_tournament_commands()
        self.add_admin_commands()

        @self.bot.command(description="Credits for the bot")
        async def about(ctx):
            await ctx.respond(
                (
                    "DomsBot was created by Dominic Santos "
                    "(dominatordom8125 on Discord)."
                ),
                ephemeral=True
            )  # pragma: no cover

        @self.bot.command(description="Help Documentation")
        async def help(ctx):
            await ctx.respond(
                (
                    "DomsBot helps with Pokémon TCG events: it validates "
                    "decklists, manages tournament sign-ups and posts "
                    "news updates.\n\n"
                    "Documentation: "
                    "https://github.com/Dominic-Santos/doms_discord_bot"
                ),
                ephemeral=True
            )  # pragma: no cover

        @self.bot.listen(once=True)
        async def on_ready():
            self.logger.info(
                f"Bot is ready! Logged in as {self.bot.user.name} "
                f"({self.bot.user.id})"
            )  # pragma: no cover
            self.add_tasks()  # pragma: no cover

    def add_tasks(self):
        time_refresh_card_data = datetime.time(hour=7, minute=30)
        time_update_signup_sheet = datetime.time(hour=8, minute=30)
        time_update_events = datetime.time(hour=9)
        time_sync_tournaments = datetime.time(hour=9, minute=30)
        time_update_banned_cards = datetime.time(hour=8)
        interval_update_newsfeed = {"hours": 6}

        @tasks.loop(time=time_refresh_card_data)
        async def refresh_card_data():
            self.get_legal_cards_task()  # pragma: no cover

        @tasks.loop(time=time_update_banned_cards)
        async def update_banned_cards():
            self.get_banned_cards_task()  # pragma: no cover

        @tasks.loop(time=time_update_signup_sheet)
        async def update_signup_sheet():
            self.update_signup_sheet_task()  # pragma: no cover

        @tasks.loop(**interval_update_newsfeed)
        async def update_newsfeed():
            await self.get_newsfeed_task()  # pragma: no cover

        @tasks.loop(time=time_update_events)
        async def update_events():
            await self.sync_events_task()  # pragma: no cover

        @tasks.loop(time=time_sync_tournaments)
        async def sync_tournaments():
            await self.sync_tournaments_task()  # pragma: no cover

        @tasks.loop(hours=1)
        async def tournament_reminders():
            await self.tournament_reminders_task()  # pragma: no cover

        refresh_card_data.start()
        update_signup_sheet.start()
        update_newsfeed.start()
        update_events.start()
        update_banned_cards.start()
        sync_tournaments.start()
        tournament_reminders.start()
        self.logger.info("Scheduled tasks started.")

    def run(self):
        self.bot.run(self.token)
