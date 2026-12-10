# doms_discord_bot

<p align="center">
  <img src="images/logo.gif" alt="Project logo" width="114" height="96">
</p>

A Discord bot that provides TCG news, decklist validation, and tournament
sign-ups, primarily focused on the Pokemon TCG.

[![Python 3.11](https://img.shields.io/badge/python-3.11-blue)](https://github.com/Dominic-Santos/doms_discord_bot)
[![Tests Passing](https://img.shields.io/badge/tests-passing-brightgreen)](https://github.com/Dominic-Santos/doms_discord_bot)
[![Coverage 100%](https://img.shields.io/badge/coverage-100%25-brightgreen)](https://github.com/Dominic-Santos/doms_discord_bot)
[![License MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

## Table of Contents

- [About The Project](#about-the-project)
- [Quick Start](#quick-start)
- [How to Use the Bot](#how-to-use-the-bot)
- [Role-Based Commands](#role-based-commands)
- [Commands](#commands)
- [Tournament Management](#tournament-management)
- [Timed Tasks](#timed-tasks)
- [Configuration Reference](#configuration-reference)
- [Operational Notes](#operational-notes)
- [Troubleshooting](#troubleshooting)
- [Architecture](#architecture)
- [Create Your Own Bot](#create-your-own-bot)
- [Documentation](#documentation)

## About The Project

This passion project was created to provide better tools and automation for my
local game store. As a Pokemon Professor (Judge), I found the official tools
to be severely lacking. To help address those shortcomings, I developed this
bot to keep the community informed and streamline everyday operations, from
deck checks to tournament sign-ups and more.

Who this is for:

- Store organizers and staff managing local events
- Judges validating decklists quickly
- Players submitting tournament sign-ups with saved decks or URLs

## Quick Start

1. Install requirements:

```sh
pip install -r requirements.txt
```

1. Create your config:

```json
{
    "app_token": "your_discord_app_token",
    "admin_password": "your_admin_password",
    "maintenance_mode": false
}
```

1. Run the bot:

```sh
python main.py
```

1. Quick verification commands:

- `/about`
- `/admin maintenance check`
- `/admin pokemon set_tournament_channel`
- `/organizer create` then complete the form with the requested values

Commands with fields open a Pycord form after the command is selected. Submit
the form to run the command; fields are no longer entered inline in the slash
command.

## How to Use the Bot

### Installation

Click
[this install link](https://discord.com/oauth2/authorize?client_id=1398430497947779182)
to install DomsBot on your server.

Or create your own bot and add it to your server by following the
[Create Your Own Bot](#create-your-own-bot) section.

## Role-Based Commands

Some commands are intended for server administrators only. It is recommended to
restrict command access based on server roles through your server integration
settings.

Admin command groups:

- `/admin`
- `/newsfeed`
- `/events`

User command groups:

- `/help`
- `/about`
- `/deck`
- `/tournament`

## Commands

### General

| Command | Required Role | Form fields | Description |
| --- | --- | --- | --- |
| `/help` | User | - | Opens the documentation link. |
| `/about` | User | - | Shows bot info and creator details. |

### Admin - Maintenance

| Command | Required Role | Form fields | Description |
| --- | --- | --- | --- |
| `/admin maintenance check` | Admin | - | Check whether maintenance mode is on or off. |
| `/admin maintenance toggle` | Admin | `password` | Toggle maintenance mode. |

### Tournament Management (`/organizer` and `/admin tournament`)

`/organizer` commands are for tournament organizers; set who can use them in Discord (Server Settings → Integrations). `/admin tournament` commands set up the bot.

| Command | Required Role | Parameters | Description |
| --- | --- | --- | --- |
| `/organizer create` | Organizer | `name`, `expire_datetime`, `format`, `require_decklist` | Open a form to create a new named tournament (needs mode `manual` or `manual + automatic`). `require_decklist` is `yes` or `no`; with `no`, players sign up without a deck. |
| `/admin tournament set_mode` | Admin | `mode` | `off` (default, sign-ups say the feature is turned off), `manual`, `automatic` or `manual + automatic`. |
| `/admin tournament add_store` | Admin | `guid`, `cutoff` | Automatically create tournaments from a store's events. `cutoff` is when sign-ups close: `event start`, `1 hour before`, `12 hours before` or `the day before`. Challenges and cups require a decklist, other events don't; leagues are skipped. |
| `/admin tournament remove_store` | Admin | `guid` | Stop creating tournaments for a store. |
| `/admin tournament set_updates` | Admin | `updates` | `on`/`off`: post created, canceled and moved tournaments in the store events channel (`/events pokemon set_store_channel`). Moved or canceled tournaments have their sign-ups cleared. |
| `/admin tournament sync` | Admin | - | Create/update automatic tournaments now (also runs daily at 09:30). |
| `/organizer list` | Organizer | - | List all tournaments with their status (OPEN/CLOSED). |
| `/organizer signups` | Organizer | - | List every tournament and its players as compact name, ID, and DOB entries. |
| `/organizer clear_signups` | Organizer | Select a tournament | Clear sign-ups for one specific tournament while leaving other tournaments alone. |
| `/organizer delete` | Organizer | `tournament_id` | Open a form to delete a tournament. |
| `/organizer close` | Organizer | Select a tournament | Select an open tournament and close only that tournament. |
| `/organizer delete_closed` | Organizer | - | Delete every tournament whose expiration has passed. |

### Admin - Pokemon

| Command | Required Role | Form fields | Description |
| --- | --- | --- | --- |
| `/admin pokemon set_tournament_channel` | Admin | - | Set current channel as tournament output channel. |
| `/admin pokemon test_tournament_channel` | Admin | - | Send a test message to the tournament output channel. |
| `/admin pokemon refresh_card_data` | Admin | - | Refresh legal cards, set codes and the full card database used for validation. |
| `/admin pokemon update_banned_cards` | Admin | - | Refresh banned cards (Limitless `bans:` search) used for validation. |
| `/admin pokemon update_signup_sheet` | Admin | - | Refresh tournament sign-up sheet image from the Play! Pokémon deck list PDF. |

### Events - Pokemon

| Command | Required Role | Form fields | Description |
| --- | --- | --- | --- |
| `/events pokemon follow_premier` | Admin | - | Follow premier events. |
| `/events pokemon unfollow_premier` | Admin | - | Stop following premier events. |
| `/events pokemon follow_store` | Admin | `guid` | Open a form to follow events for a store GUID. |
| `/events pokemon unfollow_store` | Admin | `guid` | Open a form to stop following events for a store GUID. |
| `/events pokemon unfollow_all` | Admin | - | Stop following all events. |
| `/events pokemon sync` | Admin | - | Sync followed events into Discord scheduled events. |
| `/events pokemon delete_all` | Admin | - | Cancel bot-created Discord events in the server. |
| `/events pokemon set_premier_channel` | Admin | - | Set the channel where premier event updates are announced. |
| `/events pokemon set_store_channel` | Admin | - | Set the channel where followed store event updates are announced. |
| `/events pokemon set_mode` | Admin | `source`, `mode` | Choose for premier or followed store events whether to create Discord events, post in the channel, or both (default). |
| `/events pokemon remove_channel` | Admin | - | Remove both event update notification channels. |

To find a store's GUID, open the store on [events.pokemon.com/EventLocator](https://events.pokemon.com/EventLocator) and copy the `LocationGuid` value from the page URL. League events are skipped when syncing, and a store's League events are not created in Discord.

With `set_mode`, an event source set to channel only is announced in its channel without creating a Discord event. It posts "An event was created!" once per event and "An event was canceled!" if an upcoming event disappears. Switching a source to channel only announces all of its current upcoming events once. Messages need the matching channel set with `set_premier_channel` or `set_store_channel`.
### Newsfeed - Pokemon

| Command | Required Role | Form fields | Description |
| --- | --- | --- | --- |
| `/newsfeed pokemon set_channel` | Admin | - | Set channel for newsfeed updates. |
| `/newsfeed pokemon update` | Admin | - | Fetch latest newsfeed posts now. |
| `/newsfeed pokemon disable` | Admin | - | Disable newsfeed updates for this server. |

### Deck - Pokemon

| Command | Required Role | Form fields | Description |
| --- | --- | --- | --- |
| `/deck pokemon check_url` | User | `limitless_url` | Open a form to validate a Limitless deck URL. |
| `/deck pokemon check` | User | - | Select a saved deck to validate. |
| `/deck pokemon create` | User | `name`, `limitless_url` | Open a form to save a deck and run validation. |
| `/deck pokemon delete` | User | `name` | Open a form to delete a saved deck. |
| `/deck pokemon list` | User | - | List saved decks. |

### Tournament Signup

| Command | Required Role | Form fields | Description |
| --- | --- | --- | --- |
| `/signup` | User | `name`, `pokemon_id`, `year_of_birth`, `limitless_url` | Select an open tournament and a saved deck or enter a Limitless URL. The tournament format is selected automatically. Tournaments that don't require a decklist skip the deck and Limitless URL. Sign-ups reply that the feature is turned off while the tournament mode is `off`. An hourly check posts in the store events channel (when updates are on) once a tournament has 1 hour or less left to sign up. |

## Tournament Management

The bot now supports multiple tournaments running simultaneously, each with their own expiration dates and names.

### Tournament Creation and Management

Organizers use `/organizer` commands to manage tournaments:

```
/organizer create  # complete the form
/organizer list
/organizer clear_signups  # select a tournament
/organizer delete   # complete the form
/organizer close    # select a tournament
/organizer delete_closed
```

### Tournament Storage

Tournaments are persisted in `data/tournaments.json` and automatically loaded when the bot restarts. Each tournament stores:

- `name`: Display name for the tournament
- `expires_at`: Expiration datetime (ISO format: `YYYY-MM-DD HH:MM:SS`)
- `created_at`: Creation timestamp

Example tournament data:
```json
{
    "tournaments": {
        "regional_championship": {
            "name": "Regional Championship",
            "expires_at": "2026-05-21 18:30:00",
            "created_at": "2026-05-01 10:00:00"
        },
        "local_qualifier": {
            "name": "Local Qualifier",
            "expires_at": "2026-05-15 14:00:00",
            "created_at": "2026-05-01 10:00:00"
        }
    }
}
```

### Tournament Signup Flow

When a user signs up for a tournament:

1. **Single Tournament Open**: Automatically selected, user signs up directly
2. **Multiple Tournaments Open**: User shown dropdown menu to select tournament
3. **No Tournaments Open**: Error message returned - "No tournaments are open at this moment."

Each signup records:
- Tournament ID (for tracking which tournament the signup is for)
- Standard tournament fields (name, Pokemon ID, year of birth, decklist)

Signup listing with `/admin pokemon list_signups` includes tournament_id in the CSV export.

### Datetime Format

Tournament expiration dates use Python ISO parsing:

- Format: `YYYY-MM-DD HH:MM:SS` (example: `2026-05-21 18:30:00`)
- Timezone-aware ISO datetimes are accepted and converted to local server time
- Date comparison uses current server local time

## Timed Tasks

The bot includes scheduled tasks that run automatically.

| Task | Schedule | Purpose |
| --- | --- | --- |
| Refresh card data | Daily at 7:30 | Refresh legal card data and set codes, then sync the card database newest set first, stopping at the first set whose stored card count matches the listing. The manual command syncs every set. |
| Update banned cards | Daily at 8:00 | Refresh banned card data from Limitless for validation. |
| Update sign-up sheet | Daily at 8:30 | Refresh tournament sign-up sheet image from the Play! Pokémon deck list PDF. |
| Update events | Daily at 9:00 | Sync latest followed event data. |
| Check newsfeed | Every 6 hours | Fetch latest Pokemon newsfeed posts from the PokéBeach Front Page News RSS feed. |

## Configuration Reference

| Key | Required | Type | Default | Description |
| --- | --- | --- | --- | --- |
| `app_token` | Yes | string | none | Discord bot token from Discord Developer Portal. |
| `admin_password` | Yes | string | `abc123` | Password for `/admin maintenance toggle`. |
| `maintenance_mode` | No | boolean | `true` | Whether the bot starts in maintenance mode. |

Config example:

```json
{
    "app_token": "app_token_placeholder",
    "admin_password": "123abc",
    "maintenance_mode": true
}
```

## Deck Validation

Decklists are decoded directly from the Limitless builder URL, the bot never opens the Limitless site.

- The URL has the form `my.limitlesstcg.com/builder?i=1` followed by one entry per card, each starting with a `0` separator: `0` + quantity + 2 discarded digits + set code (2-5 letters or digits, e.g. `TWM`, `30C`, `M23`, `FUT20`) + card number (1-3 digits, no leading zeroes).
- The quantity is a single character: `1-9`, `a-z` (10-35) and `A-Z` (36-61).
- Card numbers can end in `0` and set codes can end in digits, so the entries are read from the end of the URL backwards and the split between set code and number is resolved using the set codes in the card database.
- Each set code and card number is looked up in `data/card_database.json`. Unknown cards are rejected with `Unknown card <set code> <number>`.
- Basic energies are named `Basic Grass Energy` in newer sets and `Grass Energy` in older ones. They are normalised to the latter so both count as the same card.

### Card data files

| File | Source | Purpose |
| --- | --- | --- |
| `data/legal_cards.json` | limitlesstcg.com/cards search `f:standard` | Cards legal in standard, ACE SPECs flagged with `ace_spec`. |
| `data/legal_expanded_cards.json` | limitlesstcg.com/cards search `f:expanded` | Cards legal in expanded. |
| `data/card_sets.json` | limitlesstcg.com/cards | Set names mapped to set codes. |
| `data/banned_cards.json` | limitlesstcg.com/cards search `bans:standard` / `bans:expanded` | Banned cards per format: Pokémon by set code and number, trainers and energies by name. |
| `data/card_database.json` | limitlesstcg.com/cards/<set code>?display=list | Every card in every set, refetched in full on each update, used to resolve cards from the URL. |

Each refresh re-downloads every set (one request per set, about 5 minutes in total) because the per-set card counts shown on the site are not always accurate. Progress is saved after each set, and the legal lists are only re-downloaded when their card count changes.

## Operational Notes

- Maintenance mode affects multiple command groups and scheduled jobs.
- Tournament data is persisted to `data/tournaments.json` and automatically loaded on bot startup.
- Tournament expiration is checked in real-time when users attempt to sign up.
- When multiple tournaments are open, users see a dropdown selector (pycord View component).
- Event and newsfeed features rely on configured output channels.
- Pokémon events are read from the event locator's JSON data (not page layout). A headless Chrome (seleniumbase) is only used to pass the site's bot check, so Chrome must be installed on the host.
- Schedule times are based on server runtime local time.
- Signups in memory are cleared only when manually removed; they persist across bot restarts with tournament data.

## Troubleshooting

Common issues and quick fixes:

- Invalid admin password
  - Verify `admin_password` in `config.json` when using `/admin maintenance toggle`.
- Tournament output channel is not set for this server
  - Run `/admin pokemon set_tournament_channel` in the desired channel.
- Tournament output channel not found. Please set it again.
  - Channel may have been deleted or permissions changed. Re-run set command.
- Sign-up sheet is not available. Please try again later.
  - Run `/admin pokemon update_signup_sheet`.
- Legal cards are not loaded. Please try again later.
  - Run `/admin pokemon refresh_card_data`.
- No tournaments are open at this moment.
  - Create tournaments using `/organizer create` with a future expiration date.
- No tournament selected (when dropdown is shown).
  - User must select a tournament from the dropdown menu. Timeout is 30 seconds.

## Architecture

```mermaid
flowchart TD
    A[Discord Slash Commands] --> B[Bot Core]
    B --> C[Deck Module]
    B --> D[Tournament Module]
    B --> E[Events Module]
    B --> F[Newsfeed Module]
    B --> G[Legal Cards Module]
    B --> H[Admin Module]

    D --> I[Tournaments DB<br/>tournaments.json]
    D --> J[Signup Data<br/>In-Memory]
    D --> K[Tournament Output Channel]
    D --> L[Dropdown Selector<br/>Select View]

    B --> M[Scheduled Tasks]
    M --> G
    M --> D
    M --> E
    M --> F

    C --> N[Limitless URL Parsing]
    E --> O[Pokemon Event Data]
    F --> P[Pokebeach Data]
```

## Create Your Own Bot

If you would like to run your own version of the bot, feel free to fork or
copy the code from this repository.

### Discord App

Create a Discord application by following the
[official Discord developer guide](https://discord.com/developers/docs/intro).

The bot needs permissions to post messages and manage scheduled events.

### Configure the App

Create a `config.json` file in the project root using the configuration
reference above.

### Install Requirements

```sh
pip install -r requirements.txt
```

### Run the Bot

```sh
python main.py
```

## Documentation

For detailed guides on specific features:

- **[Tournament System Guide](TOURNAMENTS.md)** - Comprehensive documentation on creating, managing, and running tournaments, including user sign-up flow and best practices.
