# SENKA Mini App — UI Reforge

## Scope
This update refreshes the real Telegram Mini App path (`BotApp` + `Lobby` + `BotPlay`), not only the standalone preview application.

## Implemented
- Unified the Telegram Mini App visual system around obsidian, steel, ash and restrained crimson.
- Refined lobby surface styling, stage artwork treatment, resource strip, action button, quick-access rows, bottom navigation and sheets.
- Added direct quick-access entries for Hall of Fame (Battle Rank panel) and Leaderboard (the bot's existing ranking panel).
- Extended the Mini App action bridge to expose the existing `brk` and `rnk` handlers without duplicating game logic.
- Kept battle, summon and equipment flows routed through the bot's existing callback handlers.
- Kept Codex connected to `/bot-api/codex`.
- Replaced currency emoji markers with text and replaced stat emoji glyphs with Bleach-inspired kanji.
- Bot/API-provided text continues to pass through the existing `plain()` emoji-stripping layer in the Mini App.

## Compatibility
- No database schema changes.
- No player IDs, item IDs, callback payload formats or progression data were migrated.
- Existing Python game handlers remain the source of truth for battle, summon, equipment, ranking and Battle Rank.

## Validation
- `python -m py_compile webapi.py` passed.
- A full frontend `npm ci` / TypeScript build could not be completed in this environment because dependency installation timed out. Run `npm ci` and `npm run build` in the deployment environment before release.
