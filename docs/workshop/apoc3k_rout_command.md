# apoc3k_rout_command

## Title

```
Apocalyptic 3K: Rout Slaughter & Command Collapse
```

## Description (BBCode)

```
[h1]Apocalyptic 3K: Rout Slaughter & Command Collapse[/h1]
Breaking an army should mean destroying it. Fleeing men are cut down in droves, broken units rarely come back, and when a general falls his own retinue loses heart.

Part of the [url=COLLECTION_URL]Apocalyptic Three Kingdoms[/url] collection. Works on its own and with any of the other Apocalyptic 3K mods, in any load order.

[h2]What it does[/h2]
[list]
[*][b]Rout slaughter:[/b] routing men who are closely pursued lose their defence and most of their armour and run slower, so pursuing cavalry turns a rout into a massacre.
[*][b]Shattering:[/b] units shatter after their 2nd rout (vanilla 4th), or after the 1st with heavy losses.
[*][b]Decapitation shock:[/b] when a general dies, the 6 units of his retinue waver for a minute (lower morale, defence and bracing). The other generals' units are not affected.
[*][b]AI generals retreat:[/b] a badly wounded AI general rides back toward his lines instead of dying in the melee. Your own generals are never moved.
[/list]

[h2]Testing status[/h2]
Seen working in game: the battle scripts load and start, routs and general deaths behave as described. Please report anything odd in the comments, ideally with the lines starting with [apoc3k] from lua_mod_log.txt in your game folder.

[h2]Compatibility[/h2]
[list]
[*]Battles only: safe to add to or remove from an existing campaign.
[*]Uses hidden abilities on vanilla land units. Units added by other mods do not get them (they rout and shatter as in vanilla).
[*]Conflicts with mods that change the same rout and shatter values; load order decides which wins.
[*]No new models, UI or art: only database tables and scripts.
[/list]

[h2]Source[/h2]
Open source, every number in one config file: https://github.com/JonaKao/apocalyptic-3k
```
