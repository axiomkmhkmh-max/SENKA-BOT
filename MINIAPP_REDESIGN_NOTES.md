# SENKA Mini App — Reforged UI pass

## Scope
This pass rebuilds the Telegram Mini App's primary lobby (`BotApp` -> `Lobby`) while preserving the existing Telegram Mini App API and game action flow.

## Visual direction
- Obsidian / charcoal foundations, ash-white typography, silver interface details, restrained crimson accent.
- No emoji in the lobby UI. Existing Lucide SVG icons are used instead.
- Bleach-inspired Soul Society atmosphere using the project's existing artwork assets.
- Mobile-first hierarchy: warrior identity, combat power, resources, daily reward, world-threat slot (only when provided by the API), summon/arsenal shortcuts, records, and persistent bottom navigation.
- Persian and English labels remain supported; right-to-left layout continues to follow the selected language.

## Files changed
- `Lobby.tsx` — rebuilt lobby structure and information hierarchy; retained existing sheet, codex, inventory, stats, summon, battle, and gear interactions.
- `lobby.css` — added the SENKA Reforged visual system and component styling overrides.

## Compatibility
No game rules, database fields, Telegram authentication, or API routes were changed. Optional world-boss content is rendered only when the Mini App API supplies it.

## Validation
A production build could not be completed in this environment because dependencies were not installed and `npm ci` did not finish before the environment timeout. Run `npm ci` and `npm run build` in the project environment before deployment.
