# Bag: type + rarity filters

- Type filters now: All / Blades / Armor / Rings / Necklaces / Gear / Usable (rings and necklaces are told apart by item subtype; "Gear" keeps its old meaning, so the `تجهیزات` command still works).
- New rarity row under the type filters: 🎚 All, ⚪ Common, 🟢 Uncommon, 🔵 Rare, 🟣 Epic, 🟠 Legendary, 🔴 Mythic. Tap a tier to filter, tap it again (or 🎚) to clear.
- Type and rarity combine, e.g. Rings + 🔴 = mythic rings only. Page, sort and the item card's Back button keep both filters.
- Callback arg is now `page:type:sort:rarity` (the 4th part is optional, old buttons still work).
- Select-multiple mode also understands the new type filters.

Files: handlers_items.py, locale_fa.py, locale_en.py
