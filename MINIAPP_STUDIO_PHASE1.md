# SENKA Mini App — Studio Phase 1

## Included
- Added a dedicated Creation Studio route to desktop navigation and the mobile More sheet.
- Added Profile identity editing: display name, short bio, avatar HTTPS URL, and profile frame preset.
- Added Skin Designer palette selection using palladium, moss jade, antique champagne, slate, ash ivory, and graphite.
- Added a cosmetic Zanpakutō component editor: blade finish, guard shape, and handle wrap, with a live conceptual preview.
- Added authenticated `POST /api/player/studio` with server-side validation and rate limiting.
- Added a new home-screen art asset and wired it into the dashboard asset manifest.

## Important architecture limitation
The included Node Mini App currently reports `db: false` and uses in-memory Maps in `store.ts`. Studio changes therefore survive normal UI navigation and state refreshes while the process remains alive, but they are not durable across server restarts and are not yet synchronized to the Python/MongoDB bot database. Do not deploy this as persistent player customization until the storage adapter is connected to the existing MongoDB player records.

## Not yet implemented
- Direct image upload and Telegram profile photo import.
- Layer-based garment editor and 3D character preview.
- Export/share designs and community gallery.
- Real weapon crafting effects or stat changes from cosmetic parts.
- MongoDB persistence and synchronization with the Telegram bot.

The katana editor is deliberately cosmetic in this phase and does not alter combat stats.
