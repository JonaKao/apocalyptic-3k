# Steam Workshop page

Paste the parts below into the launcher's upload dialog (title) and the Workshop page's
description editor afterwards (Steam formats the description with BBCode, not Markdown).
Preview image: `dist/apocalyptic_3k.png` (made by `tools/make_preview.ps1`).

## Title

```
Apocalyptic Three Kingdoms
```

## Description (BBCode)

```
[h1]Apocalyptic Three Kingdoms[/h1]
A harsher, faster, bloodier Three Kingdoms. Bigger and deadlier battles, fire that spreads and that idle troops can fight, routs that turn into slaughter, starving armies, supply lines you can cut, land scorched by war, and winters that kill. The AI gets safeguards so it copes with all of it.

[b]Early version: battle loading and unit scaling are tested in game; the rest is unit-tested but not yet play-tested. Please report problems in the comments, ideally with the [apoc3k] lines from lua_mod_log.txt in your game folder.[/b]

[h2]Battles[/h2]
[list]
[*][b]Bigger battles:[/b] units are 1.5x larger (240 infantry / 60 cavalry on Ultra unit size), formations slightly tighter. Generals and the 3 generals x 6 units army structure are unchanged.
[*][b]Lethality:[/b] lines break faster, charges into flanks hit much harder.
[*][b]Fatigue:[/b] tired and exhausted units are clearly slower and weaker.
[*][b]Fire:[/b] fire spreads faster and farther, burning ground hurts morale and stamina. Idle infantry standing next to a burning building fight the fire and can put it out; units in melee cannot.
[*][b]Rout slaughter:[/b] fleeing men die fast under pursuit, and broken units rarely come back.
[*][b]Decapitation:[/b] when a general dies, his own retinue wavers. Badly wounded AI generals pull back.
[/list]

[h2]Campaign[/h2]
[list]
[*][b]Supplies:[/b] armies carry far less, starve within a few turns in hostile land and suffer heavy attrition at zero.
[*][b]Supply lines:[/b] an army cut off from friendly land (encircled, or an enemy army across its road home) gets "Supply Line Severed".
[*][b]Scorched Earth:[/b] huge battles, captured and razed cities devastate the region for several turns.
[*][b]Seasons:[/b] winter drains supplies faster and slows armies.
[*][b]Yellow Turban fervour:[/b] in the Mandate of Heaven campaign, Yellow Turbans live off high-fervour land and cannot be cut off there.
[*][b]AI safeguards:[/b] starving AI armies in winter fall back home or make camp.
[/list]

[h2]Compatibility[/h2]
[list]
[*]Start a new campaign with the mod on. Removing it mid-campaign is not supported.
[*]Conflicts with mods that change the same unit sizes, supplies, fire or fatigue values; load order decides which wins.
[*]No new models, UI or art: only database tables and scripts.
[/list]

[h2]Source[/h2]
Open source, with every tuning number in one config file: https://github.com/JonaKao/apocalyptic-3k
```
