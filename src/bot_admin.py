from datetime import datetime, timedelta
import discord

from .modals import CommandModal, ModalInteractionContext, choice_converter
from .bot_tournament_modes import (
    MODE_OFF, MANUAL_MODES, FEATURE_OFF_MESSAGE
)


class TournamentCloseSelectView(discord.ui.View):  # pragma: no cover
    def __init__(self, tournament_bot, tournaments):
        super().__init__(timeout=120)
        self.tournament_bot = tournament_bot

        options = [
            discord.SelectOption(
                label=data.get("name", tournament_id)[:100],
                value=tournament_id,
                description=f"Expires: {data.get('expires_at', 'Unknown')}"[:100],
            )
            for tournament_id, data in tournaments.items()
        ]
        select = discord.ui.Select(
            placeholder="Select a tournament to close",
            options=options,
        )

        async def select_callback(interaction):
            tournament_id = select.values[0]
            await self.tournament_bot.close_tournament(
                ModalInteractionContext(interaction),
                tournament_id,
            )
            self.stop()

        select.callback = select_callback
        self.add_item(select)


class TournamentClearSignupsSelectView(discord.ui.View):  # pragma: no cover
    def __init__(self, tournament_bot, tournaments):
        super().__init__(timeout=120)
        self.tournament_bot = tournament_bot

        options = [
            discord.SelectOption(
                label=data.get("name", tournament_id)[:100],
                value=tournament_id,
                description=f"Expires: {data.get('expires_at', 'Unknown')}"[:100],
            )
            for tournament_id, data in tournaments.items()
        ]
        select = discord.ui.Select(
            placeholder="Select a tournament to clear signups for",
            options=options,
        )

        async def select_callback(interaction):
            tournament_id = select.values[0]
            await self.tournament_bot.clear_tournament_signups(
                ModalInteractionContext(interaction),
                tournament_id,
            )
            self.stop()

        select.callback = select_callback
        self.add_item(select)


class AdminBot:
    def add_admin_commands(self):  # pragma: no cover
        maintenance = self.domsbot.create_subgroup(
            "maintenance", "Manage bot maintenance"
        )
        self.add_tournament_mode_commands(self.domsbot_tournament)
        organizer = self.bot.create_group(
            "organizer", "Tournament organizer commands"
        ).create_subgroup("tournament", "Manage tournaments")

        @maintenance.command(
            description="Check if the bot is in maintenance mode"
        )
        async def check(ctx):
            await self.maintenance_status(ctx)  # pragma: no cover

        @maintenance.command(description="Toggle bot maintenance mode")
        async def toggle(ctx):  # pragma: no cover
            await ctx.send_modal(CommandModal(
                "Toggle Maintenance",
                [("password", "Bot admin password", "Password", str)],
                lambda modal_ctx, values: self.toggle_maintenance(
                    modal_ctx, values["password"]
                ),
                self.logger
            ))

        @self.domsbot_data.command(
            name="remove_everything",
            description="Delete ALL bot data and leave this server",
        )
        async def remove_everything(ctx):  # pragma: no cover
            await ctx.send_modal(CommandModal(
                "Remove Everything",
                [
                    ("password", "Bot admin password", "Password", str),
                    ("confirm", "Type REMOVE to confirm", "REMOVE", str),
                ],
                lambda modal_ctx, values: self.remove_everything(
                    modal_ctx, values["password"], values["confirm"]
                ),
                self.logger
            ))

        @organizer.command(
            description="Create a new tournament"
        )
        async def create(ctx):  # pragma: no cover
            await ctx.send_modal(CommandModal(
                "Create Tournament",
                [
                    ("name", "Tournament name", "League Cup", str),
                    (
                        "expire_datetime",
                        "Expiration datetime",
                        "2026-05-21 18:30:00",
                        str
                    ),
                    (
                        "format",
                        "Tournament format",
                        "standard or expanded",
                        choice_converter("standard", "expanded")
                    ),
                    (
                        "require_decklist",
                        "Require decklist submission",
                        "yes or no",
                        choice_converter("yes", "no")
                    ),
                ],
                lambda modal_ctx, values: self.create_tournament(
                    modal_ctx,
                    values["name"],
                    values["expire_datetime"],
                    values["format"],
                    values["require_decklist"] == "yes",
                ),
                self.logger
            ))

        @organizer.command(
            name="list",
            description="List all tournaments"
        )
        async def list_tournaments_command(ctx):
            await self.list_tournaments(ctx)  # pragma: no cover

        @organizer.command(
            name="signups",
            description="List tournament sign-ups by tournament",
        )
        async def signups(ctx):  # pragma: no cover
            await self.export_tournament_signups(ctx)

        @organizer.command(
            description="Delete a tournament"
        )
        async def delete(ctx):  # pragma: no cover
            await ctx.send_modal(CommandModal(
                "Delete Tournament",
                [
                    ("tournament_id", "Tournament ID", "league_cup", str),
                ],
                lambda modal_ctx, values: self.delete_tournament(
                    modal_ctx,
                    values["tournament_id"],
                ),
                self.logger
            ))

        @organizer.command(description="Close a tournament")
        async def close(ctx):  # pragma: no cover
            open_tournaments = self.get_open_tournaments(
                guild_id=ctx.guild.id
            )
            if not open_tournaments:
                await ctx.respond(
                    "No open tournaments to close.",
                    ephemeral=True,
                )
                return

            await ctx.respond(
                "Select a tournament to close:",
                view=TournamentCloseSelectView(self, open_tournaments),
                ephemeral=True,
            )

        @organizer.command(
            description="Delete all closed tournaments"
        )
        async def delete_closed(ctx):  # pragma: no cover
            await self.delete_closed_tournaments(ctx)

        @organizer.command(
            description="Clear tournament sign-ups for a specific tournament"
        )
        async def clear_signups(ctx):  # pragma: no cover
            guild_tournaments = self.get_guild_tournaments(ctx.guild.id)
            if not guild_tournaments:
                await ctx.respond(
                    "No tournaments created yet.",
                    ephemeral=True,
                )
                return

            await ctx.respond(
                "Select a tournament to clear sign-ups for:",
                view=TournamentClearSignupsSelectView(
                    self, guild_tournaments
                ),
                ephemeral=True,
            )

    async def maintenance_status(self, ctx):
        await ctx.defer(ephemeral=True)

        status = "on" if self.maintenance else "off"
        await ctx.respond(f"Maintenance mode: {status}", ephemeral=True)

    async def toggle_maintenance(self, ctx, password: str):
        await ctx.defer(ephemeral=True)

        if password != self.password:
            await ctx.respond("Invalid admin password", ephemeral=True)
            return

        self.maintenance = not self.maintenance

        status = "on" if self.maintenance else "off"
        await ctx.respond(f"Maintenance mode: {status}", ephemeral=True)

    async def remove_everything(self, ctx, password: str, confirm: str):
        await ctx.defer(ephemeral=True)

        if password != self.password:
            await ctx.respond("Invalid admin password", ephemeral=True)
            return
        if confirm.strip() != "REMOVE":
            await ctx.respond(
                "Confirmation failed, nothing was removed.", ephemeral=True
            )
            return

        guild_id = str(ctx.guild.id)
        # legacy tournaments have no server, so they are removed as well
        self.tournaments = {
            tid: t for tid, t in self.tournaments.items()
            if t.get("guild_id") not in (None, guild_id)
        }
        for data in (
            self.tournament_settings,
            self.tournament_signups, self.tournament_channels,
            self.newsfeed_channels, self.events_following,
            self.premier_following, self.event_channels,
            self.premier_event_ids, self.event_modes, self.announced_events,
        ):
            data.pop(guild_id, None)
        self.tournament_signup_expires_at = None

        self.save_tournaments()
        self.save_tournament_settings()
        self.save_tournament_signups()
        self.save_tournament_channels()
        self.save_newsfeed_channels()
        self.save_events_data()

        for event in await ctx.guild.fetch_scheduled_events():
            if event.creator_id == self.bot.user.id:
                try:
                    await event.delete()
                except discord.HTTPException as e:
                    self.logger.warning(f"Could not delete event: {e}")

        await ctx.respond(
            "All bot data removed. Leaving this server.", ephemeral=True
        )
        await ctx.guild.leave()

    async def open_tournament_signups(
        self,
        ctx,
        expire_datetime: str,
    ):
        await ctx.defer(ephemeral=True)

        try:
            expire = datetime.fromisoformat(expire_datetime.strip())
            if expire.tzinfo is not None:
                expire = expire.astimezone().replace(tzinfo=None)
        except ValueError:
            await ctx.respond(
                "Invalid datetime format. Use ISO format, for example: "
                "2026-05-21 18:30:00",
                ephemeral=True
            )
            return

        self.tournament_signup_expires_at = expire.isoformat(
            sep=" ", timespec="seconds"
        )
        guild_key = str(ctx.guild.id)
        self.tournament_signups[guild_key] = []
        self.save_tournament_signups()
        await ctx.respond(
            (
                "Tournament sign-ups are now open until "
                f"{self.tournament_signup_expires_at}"
            ),
            ephemeral=True
        )

    async def close_tournament_signups(self, ctx):
        await ctx.defer(ephemeral=True)

        self.tournament_signup_expires_at = None
        await ctx.respond(
            "Tournament sign-ups are now closed.",
            ephemeral=True
        )

    async def close_tournament(self, ctx, tournament_id: str):
        await ctx.defer(ephemeral=True)

        tournament = self.tournaments.get(tournament_id)
        if tournament is None:
            await ctx.respond(
                f"Tournament '{tournament_id}' not found.",
                ephemeral=True,
            )
            return

        tournament["expires_at"] = datetime.now().isoformat(
            sep=" ",
            timespec="seconds",
        )
        self.save_tournaments()
        await ctx.respond(
            f"Tournament '{tournament.get('name', tournament_id)}' is now closed.",
            ephemeral=True,
        )

    async def create_tournament(
        self,
        ctx,
        name: str,
        expire_datetime: str,
        format: str,
        require_decklist: bool = True,
    ):
        await ctx.defer(ephemeral=True)

        mode = self.get_tournament_mode(ctx.guild.id)
        if mode not in MANUAL_MODES:
            await ctx.respond(
                FEATURE_OFF_MESSAGE if mode == MODE_OFF
                else "Manual tournaments are disabled in automatic mode.",
                ephemeral=True
            )
            return

        try:
            expire = datetime.fromisoformat(expire_datetime.strip())
            if expire.tzinfo is not None:
                expire = expire.astimezone().replace(tzinfo=None)
        except ValueError:
            await ctx.respond(
                "Invalid datetime format. Use ISO format, for example: "
                "2026-05-21 18:30:00",
                ephemeral=True
            )
            return

        # Create tournament ID from name (lowercase, replace spaces with underscores)
        tournament_id = name.lower().replace(" ", "_")
        
        # Ensure unique ID
        if tournament_id in self.tournaments:
            counter = 1
            while f"{tournament_id}_{counter}" in self.tournaments:
                counter += 1
            tournament_id = f"{tournament_id}_{counter}"

        self.tournaments[tournament_id] = {
            "name": name,
            "format": format,
            "expires_at": expire.isoformat(sep=" ", timespec="seconds"),
            "created_at": datetime.now().isoformat(sep=" ", timespec="seconds"),
            "guild_id": str(ctx.guild.id),
            "source": "manual",
            "require_decklist": require_decklist,
            "reminded": False,
        }
        
        self.save_tournaments()
        await self.post_tournament_update(
            str(ctx.guild.id),
            f"Tournament **{name}** created, sign-ups close at "
            f"{self.tournaments[tournament_id]['expires_at']}."
        )
        
        await ctx.respond(
            (
                f"Tournament '{name}' created successfully!\n"
                f"ID: {tournament_id}\n"
                f"Expires at: {self.tournaments[tournament_id]['expires_at']}"
            ),
            ephemeral=True
        )

    async def list_tournaments(self, ctx):
        await ctx.defer(ephemeral=True)

        guild_tournaments = self.get_guild_tournaments(ctx.guild.id)
        if not guild_tournaments:
            await ctx.respond(
                "No tournaments created yet.",
                ephemeral=True
            )
            return

        tournament_list = "**Tournaments:**\n"
        now = datetime.now()
        
        for tournament_id, tournament_data in guild_tournaments.items():
            name = tournament_data.get("name", tournament_id)
            expires_at = tournament_data.get("expires_at", "Unknown")
            tournament_format = tournament_data.get("format", "Unknown")
            
            try:
                expire_datetime = datetime.fromisoformat(expires_at)
                status = "OPEN" if now <= expire_datetime else "CLOSED"
            except ValueError:
                status = "INVALID"
            
            tournament_list += (
                f"\n**{name}** (ID: `{tournament_id}`)\n"
                f"  Format: {tournament_format}\n"
                f"  Status: {status}\n"
                f"  Expires: {expires_at}\n"
            )

        await ctx.respond(tournament_list, ephemeral=True)

    async def delete_tournament(
        self,
        ctx,
        tournament_id: str,
    ):
        await ctx.defer(ephemeral=True)

        if tournament_id not in self.tournaments:
            await ctx.respond(
                f"Tournament '{tournament_id}' not found.",
                ephemeral=True
            )
            return

        tournament_name = self.tournaments[tournament_id].get("name", tournament_id)
        del self.tournaments[tournament_id]
        self.save_tournaments()
        self.clear_tournament_signups_for(str(ctx.guild.id), tournament_id)
        self.save_tournament_signups()
        await self.post_tournament_update(
            str(ctx.guild.id),
            f"Tournament **{tournament_name}** was canceled, "
            "sign-ups were cleared."
        )
        await ctx.respond(
            f"Tournament '{tournament_name}' has been deleted.",
            ephemeral=True
        )

    async def clear_tournament_signups(
        self,
        ctx,
        tournament_id: str,
    ):
        await ctx.defer(ephemeral=True)

        guild_id = str(ctx.guild.id)
        guild_signups = self.tournament_signups.get(guild_id, [])
        filtered_signups = [
            signup for signup in guild_signups
            if str(signup.get("tournament_id") or "") != str(tournament_id)
        ]

        self.tournament_signups[guild_id] = filtered_signups
        self.save_tournament_signups()

        tournament_name = self.tournaments.get(tournament_id, {}).get(
            "name", tournament_id
        )
        await ctx.respond(
            f"Cleared sign-ups for tournament '{tournament_name}'.",
            ephemeral=True,
        )

    async def delete_closed_tournaments(self, ctx):
        await ctx.defer(ephemeral=True)

        now = datetime.now()
        closed_ids = []
        for tournament_id, tournament_data in self.get_guild_tournaments(
            ctx.guild.id
        ).items():
            try:
                expires_at = datetime.fromisoformat(
                    tournament_data.get("expires_at", "")
                )
            except ValueError:
                continue

            if expires_at < now - timedelta(seconds=1):
                closed_ids.append(tournament_id)

        for tournament_id in closed_ids:
            del self.tournaments[tournament_id]

        if closed_ids:
            closed_id_set = set(closed_ids)
            for guild_id, guild_signups in self.tournament_signups.items():
                self.tournament_signups[guild_id] = [
                    signup for signup in guild_signups
                    if signup.get("tournament_id") not in closed_id_set
                ]
            self.save_tournaments()
            self.save_tournament_signups()

        await ctx.respond(
            f"Deleted {len(closed_ids)} closed tournament(s).",
            ephemeral=True,
        )
