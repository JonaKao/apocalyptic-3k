# Steam Workshop pages

One page per pack, plus the collection that groups them. Each file has the title to type in
the launcher's upload dialog and the description to paste into the Workshop page's editor
afterwards (Steam formats descriptions with BBCode, not Markdown).

| Release | Pack | Page | Preview image |
|---|---|---|---|
| 1 | apoc3k_rout_command | [apoc3k_rout_command.md](apoc3k_rout_command.md) | `dist/apoc3k_rout_command.png` |
| 2 | apoc3k_fire | [apoc3k_fire.md](apoc3k_fire.md) | `dist/apoc3k_fire.png` |
| 3 | apoc3k_battle_scale | [apoc3k_battle_scale.md](apoc3k_battle_scale.md) | `dist/apoc3k_battle_scale.png` |
| 4 | apoc3k_supply | [apoc3k_supply.md](apoc3k_supply.md) | `dist/apoc3k_supply.png` |
| - | collection | [collection.md](collection.md) | (any of the four) |

Preview images: `powershell -ExecutionPolicy Bypass -File tools/make_preview.ps1`.

**COLLECTION_URL:** every page links to the collection. Steam only gives the collection a
URL once it exists, so create the collection after the first upload, then replace
`COLLECTION_URL` in the pages you paste (and edit the pages already published).
