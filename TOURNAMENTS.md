# Tournament System Documentation

## Overview

The tournament system allows server admins and tournament organizers to create and manage multiple tournaments simultaneously. Each tournament has a unique name and expiration date, and persists across bot restarts via `data/tournaments.json`.

Commands are split by who should use them (see the Role-Based Commands section of the README):

- `/domsbot tournament ...` configures the bot (tournament mode, automatic stores, update posts). It changes how the bot behaves for the whole server, so it is for admins only.
- `/organizer tournament ...` runs individual tournaments (create, list, close, clear sign-ups, delete). It is separate so organizers can run events without admin rights. Choose who can use it in Discord (Server Settings → Integrations); the bot does not check roles itself.
- `/signup` and `/withdraw` are for players.

## Features

- **Multiple Concurrent Tournaments**: Run several tournaments at the same time
- **Tournament Modes**: Off, manual, automatic or both, per server
- **Optional Decklists**: Each tournament can require a deck or not
- **Data Persistence**: Tournaments and sign-ups are saved to JSON and survive bot restarts
- **User-Friendly Selection**: Dropdown menu when multiple tournaments are open
- **Tournament Tracking**: Each signup records which tournament it was for
- **Sign-up Listing**: List players per tournament

## Tournament Setup

Sign-ups are off until an admin picks a mode:

```
/domsbot tournament set_mode
```

| Mode | Behavior |
| --- | --- |
| `off` (default) | `/signup` says the feature is turned off. |
| `manual` | Organizers create tournaments themselves. |
| `automatic` | Tournaments are created from the events of added stores. |
| `manual + automatic` | Both. |

### Automatic Tournaments

```
/domsbot tournament add_store      # guid, cutoff
/domsbot tournament remove_store   # guid
/domsbot tournament set_updates    # on / off
/domsbot tournament sync
```

- `add_store` takes a store GUID (see the README for how to find it) and a `cutoff`, which is when sign-ups close: `event start`, `1 hour before`, `12 hours before` or `the day before` (24 hours).
- Challenges and cups require a decklist; other events don't. Leagues are skipped. The format is standard.
- Tournaments are synced daily at 09:30. `sync` runs on demand: it first syncs followed events into Discord scheduled events (whatever the mode), then creates or updates tournaments if the mode is automatic.
- If an event is canceled, its tournament is removed. If it is rescheduled, its sign-ups are cleared and the cutoff is recalculated.
- With `set_updates` on, created, canceled and moved tournaments are posted in the store events channel (`/events set_store_channel`) whether they are automatic or created and deleted by an organizer, and an hourly check posts a reminder when a tournament has 1 hour or less left.

### Other Setup Commands

```
/domsbot tournament set_channel          # sign-up output channel
/domsbot tournament test_channel
/domsbot tournament update_signup_sheet
```

## Tournament Commands

### Create a Tournament

```
/organizer tournament create
```

Needs mode `manual` or `manual + automatic`.

**Fields:**
- `name` (string): Display name for the tournament
- `expire_datetime` (string): Expiration date/time in ISO format: `YYYY-MM-DD HH:MM:SS`
- `format` (choice): `standard` or `expanded`
- `require_decklist` (choice): `yes` or `no`. With `no`, players sign up without a deck.

**Example:**
```
Name: Regional Championship
Expiration datetime: 2026-05-21 18:30:00
Tournament format: standard
Require decklist: yes
```

### List Tournaments

```
/organizer tournament list
```

Shows all tournaments with their format, status (OPEN/CLOSED), expiration times, and tournament IDs.

**Example Output:**
```
Tournaments:

Regional Championship (ID: `regional_championship`)
  Format: standard
  Status: OPEN
  Expires: 2026-05-21 18:30:00

Local Qualifier (ID: `local_qualifier`)
  Format: expanded
  Status: CLOSED
  Expires: 2026-05-15 14:00:00
```

### Close a Tournament

```
/organizer tournament close
```

Select an open tournament from the dropdown to close its sign-ups now.

### Clear Sign-ups

```
/organizer tournament clear_signups
```

Select a tournament from the dropdown to clear its sign-ups. Other tournaments are untouched.

### Delete a Tournament

```
/organizer tournament delete
```

**Fields:**
- `tournament_id` (string): The ID of the tournament to delete (shown in list command)

**Example:**
```
Tournament ID: local_qualifier
```

## User Sign-Up Flow

Users sign up with `/signup` and complete the form. If the selected tournament doesn't require a decklist, the deck and Limitless URL are skipped:

```
/signup
```

### Tournament Selection Behavior

0. **Mode Off**
   - Bot responds that sign-ups are turned off

1. **Zero Tournaments Open**
   - Bot responds: "No tournaments are open at this moment."
   - User cannot sign up

2. **One Tournament Open**
   - Tournament is auto-selected
   - User signs up immediately
   - No dropdown shown

3. **Multiple Tournaments Open**
   - Bot displays dropdown menu
   - User selects tournament from list
   - Dropdown times out after 30 seconds if no selection

**Example Dropdown Display:**
```
Please select a tournament to sign up for:

[Select a tournament ▼]
  • Regional Championship - Expires: 2026-05-21 18:30:00
  • Local Qualifier - Expires: 2026-05-15 14:00:00
```

## Withdrawing

Players withdraw with `/withdraw`. It lists their own sign-ups in tournaments that are still open and removes the one they pick. Closed tournaments can't be withdrawn from; ask an organizer to clear them.

## Tournament Data Storage

### File Structure

Tournaments are stored in `data/tournaments.json`:

```json
{
    "tournaments": {
        "regional_championship": {
            "name": "Regional Championship",
            "format": "standard",
            "expires_at": "2026-05-21 18:30:00",
            "created_at": "2026-05-01 10:00:00",
            "guild_id": "123456789012345678",
            "source": "manual",
            "require_decklist": true,
            "reminded": false
        },
        "local_qualifier": {
            "name": "Local Qualifier",
            "format": "expanded",
            "expires_at": "2026-05-15 14:00:00",
            "created_at": "2026-05-01 10:00:00",
            "guild_id": "123456789012345678",
            "source": "manual",
            "require_decklist": false,
            "reminded": false
        }
    }
}
```

Automatic tournaments (`"source": "auto"`) use IDs like `auto_1a2b3c4d` and also store `store_guid`, `event_name` and `start`. Sign-ups are in `data/tournament_signups.json` and mode settings in `data/tournament_settings.json`.

### Tournament ID Generation

Tournament IDs for manual tournaments are automatically generated from the tournament name:
- Name converted to lowercase
- Spaces replaced with underscores
- If a duplicate ID exists, a counter is appended (e.g., `regional_championship_1`)

**Examples:**
- "Regional Championship" → `regional_championship`
- "Local Qualifier" → `local_qualifier`
- "Local Qualifier" (second one) → `local_qualifier_1`

## Signup Tracking

### Storage

Sign-ups are stored by guild ID in `data/tournament_signups.json` and include:
- Tournament ID (which tournament the signup is for)
- Format (standard or expanded)
- Full name
- Pokemon ID
- Year of birth
- Limitless URL (empty for tournaments without a decklist)
- Discord user ID
- Timestamp

### List Sign-ups

List current sign-ups grouped by tournament:

```
/organizer tournament signups
```

**Example Output:**
```text
Tournament sign-ups:

Regional Championship | standard
John Doe | 123456789 | DOB: 1995
Jane Smith | 987654321 | DOB: 1998

Local Qualifier | expanded
Bob Jones | 555555555 | DOB: 2000
```

### Signup Replacement

If a user with the same `pokemon_id` signs up again for the same tournament:
- Their previous signup for it is replaced
- Timestamp is updated

Signing up for a different tournament adds a separate entry.

## Best Practices

### Tournament Naming

Use clear, descriptive names:
- ✅ "Regional Championship"
- ✅ "Friday Night Magic"
- ✅ "Local Qualifier Round 1"
- ❌ "t1" (unclear)
- ❌ "event" (too generic)

### Expiration Times

Set expiration times based on your needs:
- For a same-day event, set expiration to tournament start time or a few hours before
- For multi-day signups, set expiration to registration deadline
- Leave buffer time for late signups if desired

**Example Timeline:**
```
Monday 10:00 AM  - Tournament created, signups open
Friday 5:00 PM   - Signup deadline (expiration set to this time)
Saturday 10:00 AM - Tournament runs (everyone already checked in)
```

### Cleanup

Delete closed tournaments to keep the list manageable:

```
/organizer tournament delete_closed
```

This also removes signups associated with the deleted tournaments.

## Datetime Format Reference

All tournament datetime fields use ISO 8601 format:

```
YYYY-MM-DD HH:MM:SS
```

| Component | Format | Example | Valid Range |
| --- | --- | --- | --- |
| Year | YYYY | 2026 | 1900-9999 |
| Month | MM | 05 | 01-12 |
| Day | DD | 21 | 01-31 |
| Hour | HH | 18 | 00-23 |
| Minute | MM | 30 | 00-59 |
| Second | SS | 00 | 00-59 |

**Examples:**
- `2026-05-21 18:30:00` - May 21, 2026 at 6:30 PM
- `2026-12-25 09:00:00` - December 25, 2026 at 9:00 AM
- `2026-01-01 00:00:00` - January 1, 2026 at midnight

### Timezone Handling

- Times are interpreted in your **server's local timezone**
- Timezone-aware ISO datetimes (with timezone info) are automatically converted to local time
- The bot uses server local time for all comparisons

Example with timezone:
```
2026-05-21T18:30:00-04:00  (EDT)
→ Converted to your server's local time for storage
```

## Troubleshooting

### Tournament isn't showing up in the list

**Possible Causes:**
1. Tournament hasn't been created yet - create it with `/organizer tournament create`
2. Bot restart cleared tournaments - check `data/tournaments.json` exists
3. Wrong server context - list shows tournaments for current server only

### Users can't select a tournament from dropdown

**Possible Causes:**
1. Dropdown timed out after 30 seconds - have them try again
2. No tournaments are actually open - check `/organizer tournament list`
3. All tournaments are expired - create new ones or extend expiration times

### Signup doesn't appear in the sign-up list

**Possible Causes:**
1. Wrong server - signups are stored per guild
2. Signup failed during validation - check bot response
3. Signup was replaced - same `pokemon_id` can only have one active signup per tournament
4. The tournament was canceled or rescheduled (automatic tournaments) or cleared by an organizer

### Sign-ups say the feature is turned off

An admin must set the mode to something other than `off` with `/domsbot tournament set_mode`.

### Automatic tournaments aren't created

**Possible Causes:**
1. Mode is `off` or `manual`
2. The store wasn't added with `/domsbot tournament add_store`, or its GUID is wrong
3. The event is a League (skipped) or its sign-up cutoff has already passed
4. Run `/domsbot tournament sync` to refresh now

## API Reference (For Developers)

Key methods in `TournamentBot` class:

### Load/Save
- `load_tournaments()` - Load from `data/tournaments.json`
- `save_tournaments()` - Write to `data/tournaments.json`

### Query
- `get_open_tournaments(now=None)` - Get all currently open tournaments

### Selection
- `get_tournament_selection(ctx, open_tournaments)` - Show dropdown and get user's choice

### Signup Recording
- `record_tournament_signup(guild_id, user_id, full_name, pokemon_id, year_of_birth, limitless_url, format, tournament_id)`

All tournament data persists across bot restarts via the JSON storage layer.
