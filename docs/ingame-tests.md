# In-game tests

The agent cannot play the game, so these steps are for you. Run them after
`python3 build.py` and `python3 install.py` (README: "Install, play, remove"). Sections 1-8
assume all four packs are ticked in the launcher.

**Suggested order (about 2-3 hours in total):** 0 (5 min), then 1, 2, 3 in custom battles
(45 min), then 4, 5, 6, 8 in one 190 campaign as any faction (1-2 h, play into winter), then
7 in a Mandate of Heaven campaign as a Yellow Turban faction (30 min). After each section,
write down what matched and what did not, and copy any `[apoc3k] ERROR` lines.

| Section | Spec modules |
|---|---|
| 0 | the four packs load (smoke tests 0a-0e) |
| 1 | Modules 1, 3, 6 |
| 2 | Module 2 |
| 3 | Modules 4, 5, AI-4 |
| 4 | Modules 7 (DB), 9 |
| 5 | Module 7, AI-2 |
| 6 | Module 8 |
| 7 | Module 10 |
| 8 | AI-3 |

AI-1 (campaign AI weights) has nothing to test: the game has no supply-related AI settings
(see `state/decisions.md`).

**Reading the log:** the mod writes to `lua_mod_log.txt` in the game folder
(`C:\Program Files (x86)\Steam\steamapps\common\Total War THREE KINGDOMS`). Every line of
this mod starts with `[apoc3k]`. Lines with `[apoc3k] ERROR` mean something broke: copy
them into the chat. The mod only ever adds lines to this file, so older runs stay in it
(other mods, or CA's own logging, may clear it when the game starts). Look at the newest
lines at the bottom.

## 0. The mods load: one smoke test per pack, then all four (F2, pack split)

The mod is four separate packs (README: "The four mods"). Each smoke test takes about
5 minutes. `install.py` puts all four into the game's `data` folder; the launcher's **Mods**
tab decides which are on.

**How to run one smoke test:**
1. Close the game. Run `python3 build.py`, then `python3 install.py` (it also removes the
   old `apocalyptic_3k.pack`).
2. Start the game through Steam. In the launcher, open **Mods**, tick **only** the pack(s)
   named in the test, untick the other apoc3k_ packs, and press **Play**.
3. Do what the test says, quit, and open `lua_mod_log.txt` in the game folder. Look at the
   newest lines at the bottom. There must be no `[apoc3k] ERROR` line in any test.

**0a. apoc3k_rout_command alone.** Start any Custom Battle (land), wait for deployment, quit.
- `[apoc3k] Apocalyptic Three Kingdoms 0.1.0 loaded (battle)`
- `[apoc3k] packs enabled: <the packs you ticked>` (here only apoc3k_rout_command)
- `[apoc3k] battle modules started: rout, command`
- `[apoc3k] command: retinues mapped: N generals, N units`

**0b. apoc3k_fire alone.** Same custom battle.
- `[apoc3k] Apocalyptic Three Kingdoms 0.1.0 loaded (battle)`
- `[apoc3k] packs enabled: <the packs you ticked>` (only apoc3k_fire)
- `[apoc3k] battle modules started: fire`
- no `command:` line (that module is not installed, and that is fine)

**0c. apoc3k_battle_scale alone.** This pack has no scripts, so it writes **no** `[apoc3k]`
lines at all. Instead, in the custom battle's deployment, hover an infantry unit card: about
240 men on Ultra unit size, 180 on Large (vanilla 160 / 120).

**0d. apoc3k_supply alone.** Start (or load) a campaign, wait until you can move an army, quit.
- `[apoc3k] Apocalyptic Three Kingdoms 0.1.0 loaded (campaign)`
- `[apoc3k] campaign modules started: supply, devastation, fervour, guardrails`
- In a Custom Battle this pack writes only the `loaded (battle)` line, and no
  `battle modules started` line (it has no battle modules).

**0e. All four together.** Tick all four. Custom Battle, then a campaign as above.
- battle: `[apoc3k] packs enabled: <the packs you ticked>` (apoc3k_fire, apoc3k_rout_command,
  apoc3k_supply; apoc3k_battle_scale never appears there, it has no scripts) and
  `[apoc3k] battle modules started: fire, rout, command`, and units are 1.5x larger
- campaign: `[apoc3k] campaign modules started: supply, devastation, fervour, guardrails`
- the `loaded (battle)` line appears **once** per battle, not once per pack.

If no `[apoc3k]` line appears at all, the launcher probably did not enable the packs: check
the Mods tab. If a test shows a different module list than above, tell the agent which test
and what the line said: that is a real finding.

To remove the mods: untick them in the launcher, or run `python3 install.py --uninstall`.

## 1. Bigger, deadlier battles and harsher fatigue (F3: Modules 1, 3, 6)

Set the game's **Unit size** option (Options > Graphics, or the battle settings) to
**Ultra** first; the mod scales on top of it.

1. Custom Battle, land map in open terrain, both armies with a few common spear or sword
   infantry units and a couple of cavalry units.
2. In deployment, hover a full infantry unit card: it should show about **240 men** (was 160).
   A standard cavalry unit should show about **60 riders** (was 40). Generals unchanged.
3. Look at a formation: lines should be a little tighter than usual (not overlapping).
4. Fight a straight infantry-vs-infantry clash. Lines should break noticeably faster than in
   vanilla; most clashes resolve in under a minute or two.
5. Charge cavalry into the flank of infantry that is fighting: the impact should knock down
   and kill many men at once.
6. Run one infantry unit for a long time, then fight: when the unit shows **Tired** or
   **Very Tired** or **Exhausted** it should be clearly slower and lose fights more easily than usual.
7. Watch the frame rate. If battles stutter badly, say so: the scale can be lowered in
   `config/config.lua` (`scale.profiles.baseline`), then `python3 build.py` and `python3 install.py`.

Stress test (optional): in `config/config.lua` set `scale.profile = "stress"` (2x: about 320
infantry / 80 cavalry), rebuild, reinstall, repeat steps 1-2 and 7. Set it back afterwards.

## 2. Fire: faster spread and troops fighting it (F4: Module 2)

1. Custom Battle on a map with dry **grass** and some wooden buildings (a village or a
   settlement battle with wooden walls/houses). Give yourself a unit of fire arrows or a unit
   with a fire ability, and a few spare infantry units.
2. Set fire to the grass: it should spread clearly faster and farther than in vanilla, also
   over open grass and scrub, not only in forests. Units standing in it lose men.
3. Set fire to a wooden building. Move **two** idle infantry units (not fighting) next to it
   (within about 20 m) and leave them there for about half a minute.
   Expected: the building fire goes out, and `lua_mod_log.txt` shows
   `[apoc3k] fire: building N extinguished by 2 units`.
4. Do the same while the units are fighting in melee next to the fire: the fire should
   **not** go out.
5. While units stand next to a burning building, order them to move away: they must obey
   at once. (If they are stuck in place, or keep stopping, tell the agent: the hidden
   abilities would be interfering with orders.)
   Also watch the morale of a unit standing next to a burning building for half a minute:
   it should stay steady. If it visibly jumps up and down every second or two, tell the
   agent (the hidden effects would be lapsing between re-applications).
6. Walk a unit into burning grass: its morale should drop noticeably and it should tire
   faster than in vanilla.
7. Open `lua_mod_log.txt` and tell the agent about these lines if present:
   - `[apoc3k] battle modules started: fire, rout, command` (expected at every battle start)
   - `[apoc3k] fire: building fire state read with <name>` means the mod found how to read
     building fire (good: containment is active)
   - `[apoc3k] fire: building fire state not readable from script` means none of the names
     the mod tries exists; containment then does nothing (fire spread still changes). The
     next line, `[apoc3k] fire: building script methods: ...`, lists what the game offers:
     the agent picks the right name from it
   - `[apoc3k] ERROR ability apoc3k_ability_fire_containment failed ...` means the ability
     trigger needs a different call
8. Crash re-test (the game crashed on 2026-12-02 when a historical battle started): with
   all four packs ticked, start a **Historical Battle** from the main menu and play the
   first minute. Expected: no crash. If the map has buildings (houses, walls, gates), the
   log also shows one of the two `building fire state` lines above within the first
   seconds; on an open field it shows neither, which is fine. Tell the agent which battle
   it was. If it still crashes, untick `apoc3k_fire` and try the same battle again; if it
   then works, the fire pack is the cause; if not, untick `apoc3k_rout_command` instead.
   Tell the agent each result.

## 3. Routs, lost generals and AI generals (F5: Modules 4, 5, AI-4)

1. Custom Battle, open field, a balanced fight with cavalry on your side. Set
   `log.verbose = true` in `config/config.lua` for this test (rebuild + reinstall), so the
   retinue mapping is written to the log.
2. **Routs:** break an enemy unit and chase it with cavalry. Routing men should die very
   quickly while your cavalry is on them, and broken units should rarely come back
   (they shatter after the 2nd rout, or after the 1st with heavy losses).
3. **Lost general:** in a campaign battle (3 generals per army), kill one enemy general
   (focus him with missiles/cavalry). His 6 units should waver and break more easily for
   about a minute; the other generals' units should not.
   Log: `[apoc3k] command: general N lost, command collapse on 6 units`.
4. At battle start the log shows `[apoc3k] command: retinues mapped: 6 generals, 36 units`
   (numbers depend on the armies) and, with verbose on, `general N -> a,b,c,...`. Compare
   one line with the unit cards: are those the units listed under that general? Tell the
   agent if not: the mapping by unit order would be wrong.
5. **AI general:** wound an enemy general below about a third of his health. He should
   turn and ride back toward his own lines.
   Log: `[apoc3k] command: AI general N at 0.34 hp falls back`.
6. Your own generals are never moved by the mod.
7. Turn `log.verbose` back to `false` afterwards.

## 4. Scarce supplies and hard winters (F6: Modules 7 DB, 9)

1. Start a new campaign (any faction). Select an army and hover its **supplies** bar: the
   maximum should be **48** (vanilla 100), and new armies start around 40.
2. March the army into enemy territory and end turn twice. Supplies should drop by roughly
   20-40 per turn (depending on difficulty) and reach 0 in about 2 turns.
3. With supplies at 0, end another turn: the army should lose noticeably more men to
   attrition than in vanilla. Hover the army's effects: "Empty Military Supplies" should list
   a morale penalty of -12 (vanilla -8). Start a battle with it: units start already
   somewhat tired.
4. Play into **Winter** with an army in a northern province: supplies drain faster than in
   other seasons, and the army's movement range (the green/yellow path) is shorter than
   in autumn. Hover the province's winter effect to see the movement penalty listed.
5. If the movement penalty does not appear in winter, tell the agent (the effect may not
   work with that scope).

## 5. Cutting supply lines (F7: Module 7, AI-2)

1. In a campaign, march an army 2-3 regions deep into an enemy's land.
2. **Encirclement:** let enemy armies or enemy-owned regions close every road back to your
   own or an allied region. At the start of your next turn (or right after one of your
   armies moves) the army should show the **Supply Line Severed** effect: supplies drain
   much faster and its movement range is shorter.
   Log: `[apoc3k] supply: force N (<your faction>) supply line cut (encircled=true, ...)`.
3. **Corridor:** with a road home still open, place an enemy army roughly on the straight
   line between your army and your nearest settlement. The effect should appear
   (`severed=true` in the log). Move the enemy army well away: it should disappear
   (`supply line restored`).
4. Near your own settlement (a few steps away) the effect should never appear.
5. Watch an AI army that you cut off: it gets the milder AI version (it starves a bit slower,
   giving it a turn to react).
   Note: an army that is standing still is re-checked at the start of its own turn, so the
   effect can appear or disappear one turn late.
6. Rebel armies may not count as enemies for this. If a rebel army on your line does not
   cut it, that is expected; tell the agent if you want rebels included.
7. The distances (how close counts as "on the line") are first guesses. If the effect
   appears far too easily or never, tell the agent what you saw; also report the log line
   `[apoc3k] campaign: settlement positions read with ...`.

## 6. Scorched Earth (F8: Module 8)

1. In a campaign, fight a big field battle (several full armies, thousands of dead).
   Afterwards, select the region where it happened: it should show **Devastated Land**
   (food and income down, replenishment halved, armies there lose extra supplies).
   Log: `[apoc3k] devastation: <region> devastated for 4..6 turns (NNNN dead)`.
2. A small skirmish (under about 3,000 dead) should leave the land alone.
3. Capture a settlement: its region becomes devastated for 4 turns
   (`... (captured)`). Raze one, if your faction can: 6 turns (`... (razed)`).
4. After the stated number of turns the effect disappears by itself, also after saving and
   loading the game.
5. If the log says `devastation: unit men count not readable from script`, battle
   devastation cannot work in this game version; tell the agent.

## 7. Yellow Turban fervour (F9: Module 10)

Needs the **Mandate of Heaven** campaign (regional fervour only exists there) and a Yellow
Turban faction.

1. Move a Yellow Turban army into an enemy region and check that region's fervour
   (hover the region; fervour 0-100).
2. Below 50 the army has no fervour effect. At 50-64 it shows **Fervour of the Faithful (1)**,
   65-79 **(2)**, 80-94 **(3)**, 95+ **(4)** (with extra stores). Only one at a time; it
   changes when the army moves to a region with different fervour.
3. The supply drain in enemy land should be smaller by about 25 / 50 / 80 / 100 %.
4. In a region with **Devastated Land** the effect is at most tier (1).
5. Cut the army off from friendly land, but leave it in (or next to) a region with fervour
   75 or more: it should **not** get "Supply Line Severed".
6. In the 190 campaign the log shows once `[apoc3k] fervour: regional fervour not available in
   this campaign` and Yellow Turbans behave like everyone else.

## 8. AI fallbacks (F10: AI-3)

1. In a campaign, end several turns in **Winter** while an AI faction has an army deep in
   enemy land (watch an AI-vs-AI war, or an AI army in your land). When its supplies drop
   below 30 it should turn back toward its own territory, or make camp if it has nowhere to go.
   Log: `[apoc3k] guardrails: AI force N falls back (winter, low supplies)` or `... makes camp`.
2. An AI army besieging a small garrison keeps besieging even when low on supplies, but one
   besieging a large garrison (more than half its own size) falls back like any other.
   If even sieges of big cities never break off, tell the agent (garrison size may not be
   readable).
3. In Mandate of Heaven, an AI Yellow Turban army low on supplies in a low-fervour region
   moves toward the neighbouring region with the most fervour
   (`... falls back (Yellow Turbans seek fervour)`).
4. Your own armies are never moved or camped by the mod.
5. If the log says `guardrails: move order not available`, AI armies will only make camp;
   tell the agent.
