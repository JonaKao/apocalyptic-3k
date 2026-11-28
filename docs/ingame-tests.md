# In-game tests

The agent cannot play the game, so these steps are for you. Each feature adds its own
section. Run them after `python3 build.py` and `python3 install.py`.

**Reading the log:** the mod writes to `lua_mod_log.txt` in the game folder
(`C:\Program Files (x86)\Steam\steamapps\common\Total War THREE KINGDOMS`). Every line of
this mod starts with `[apoc3k]`. Lines with `[apoc3k] ERROR` mean something broke: copy
them into the chat. The mod only ever adds lines to this file, so older runs stay in it
(other mods, or CA's own logging, may clear it when the game starts). Look at the newest
lines at the bottom.

## 0. The mod loads (F2)

1. Run `python3 build.py`, then `python3 install.py`.
2. Start the game through Steam. In the launcher, open **Mods**, tick **apocalyptic_3k**
   and press **Play**.
3. In the main menu, choose **Custom Battle**, start any land battle, wait until the
   deployment phase shows, then quit to the main menu.
4. Start (or load) a campaign and wait until you can move an army, then quit.
5. Open `lua_mod_log.txt`. Expected lines near the bottom:
   - `[apoc3k] Apocalyptic Three Kingdoms 0.1.0 loaded (battle)`, written when the battle loads
   - `[apoc3k] Apocalyptic Three Kingdoms 0.1.0 loaded (campaign)`
   and no `[apoc3k] ERROR` lines. (You may also see `... loaded (frontend)` from the main menu.)
6. If neither line is there, the launcher probably did not enable the mod: check the Mods
   tab. If only one of them is missing, tell the agent which one: that is a real finding.

To remove the mod: untick it in the launcher, or run `python3 install.py --uninstall`.
