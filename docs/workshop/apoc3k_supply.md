# apoc3k_supply

## Title

```
Apocalyptic 3K: Supply, Scorched Earth & Seasons
```

## Description (BBCode)

```
[h1]Apocalyptic 3K: Supply, Scorched Earth & Seasons[/h1]
Armies march on their stomachs. Supplies are scarce, supply lines can be cut, war scorches the land it is fought over, and winter kills. The AI gets safeguards so it copes.

Part of the [url=COLLECTION_URL]Apocalyptic Three Kingdoms[/url] collection. Works on its own and with any of the other Apocalyptic 3K mods, in any load order.

[b]Early version: tested with automated tests only, not yet played through in a campaign. Expect rough edges and balance changes, and please report what you see in the comments, ideally with the lines starting with [apoc3k] from lua_mod_log.txt in your game folder.[/b]

[h2]What it does[/h2]
[list]
[*][b]Supplies:[/b] armies carry at most 48 supplies (vanilla 100), starve within a few turns in hostile land and suffer heavy attrition and tired troops at zero.
[*][b]Supply lines:[/b] an army cut off from friendly land (encircled, or an enemy army across its road home) gets "Supply Line Severed": supplies drain much faster and it moves less far. The AI gets a milder version, giving it a turn to react.
[*][b]Scorched Earth:[/b] battles with 3,000+ dead, and captured or razed cities, devastate the region for 4-6 turns: less food and income, slower replenishment, hungrier armies.
[*][b]Seasons:[/b] winter drains supplies faster and shortens marches.
[*][b]Yellow Turban fervour:[/b] in the Mandate of Heaven campaign, Yellow Turbans live off high-fervour land and cannot be cut off there.
[*][b]AI safeguards:[/b] starving AI armies in winter fall back home or make camp instead of wasting away.
[/list]

[h2]Compatibility[/h2]
[list]
[*]Start a new campaign with it. Removing it mid-campaign is not supported.
[*]Conflicts with mods that change army supplies, attrition or winter effects; load order decides which wins.
[*]No new models, UI or art: only database tables and scripts.
[/list]

[h2]Source[/h2]
Open source, every number in one config file: https://github.com/JonaKao/apocalyptic-3k
```
