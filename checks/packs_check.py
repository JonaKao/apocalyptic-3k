"""Check: the four Workshop packs can be enabled together in any combination.

Builds all four packs (build.py), lists each built pack's contents (RPFM), and fails on:
  * a path shipped by two packs with different content (the game would load only one copy);
    content is compared on the staged files each pack was built from, after checking that the
    built pack holds exactly those files;
  * a DB key (table + schema key columns) written by two packs;
  * a pack whose DB rows do not validate on their own (checks/validate_db.py run on that pack's
    db/ alone, so every reference resolves in vanilla or in that same pack);
  * a config value a pack's scripts read (apoc3k.cfg("...") literals) that its generated
    config does not contain.
"""
import collections
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

r = subprocess.run([sys.executable, str(ROOT / "build.py")], cwd=ROOT, capture_output=True, text=True)
if r.returncode != 0:
    print("FAIL: build.py exited", r.returncode)
    print((r.stdout + r.stderr)[-3000:])
    sys.exit(1)

import packs  # noqa: E402
from build import pack_path, stage_dir  # noqa: E402
from rpfm_client import Rpfm  # noqa: E402

errors = []
contents = {}  # pack -> {path: file type}
with Rpfm() as rp:
    rp.job("session.set_game", game="three_kingdoms", rebuild_dependencies=False)
    for name in packs.ORDER:
        p, files = packs.list_pack(rp, pack_path(name))
        rp.call("pack.close", pack=p["key"])
        contents[name] = files

print("Pack contents:")
for name, files in contents.items():
    print(f"  {name}.pack ({len(files)} files)")
    for f in sorted(files):
        print(f"    {f}")


def staged(name, path):
    """Staged file a pack path was built from (DB tables: db/<table>/<stem>.tsv)."""
    base = stage_dir(name)
    if path.startswith("db/"):
        return base / (path + ".tsv")
    return base / path


# 1. Same path in several packs: content must be identical.
owners = collections.defaultdict(list)
for name, files in contents.items():
    for path in files:
        if not staged(name, path).is_file():
            errors.append(f"{name}: {path} is in the pack but not in its staged files")
            continue
        owners[path].append(name)
shared = {p: ns for p, ns in owners.items() if len(ns) > 1}
for path, names in sorted(shared.items()):
    blobs = {n: staged(n, path).read_bytes() for n in names}
    if len(set(blobs.values())) > 1:
        errors.append(f"{path} differs between packs {names}")

# 2. No DB key written by two packs.
key_owner = {}
for name in packs.ORDER:
    for tsv in sorted((stage_dir(name) / "db").glob("*/*.tsv")):
        table = tsv.parent.name
        schema = json.loads((ROOT / "vanilla" / "schema" / f"{table}.json").read_text(encoding="utf-8"))
        lines = tsv.read_text(encoding="utf-8").split("\n")
        head = lines[0].split("\t")
        idx = [head.index(c["name"]) for c in schema["columns"] if c["is_key"]]
        for line in lines[2:]:
            if not line:
                continue
            row = line.split("\t")
            k = (table, tuple(row[i] for i in idx))
            other = key_owner.get(k)
            if other and other[0] != name:
                errors.append(f"{table} key {k[1]} written by {other[0]} ({other[1]}) and {name} ({tsv.name})")
            key_owner.setdefault(k, (name, tsv.name))

# 3. Each pack's DB rows validate on their own.
for name in packs.ORDER:
    db = stage_dir(name) / "db"
    if not db.exists():
        continue
    v = subprocess.run([sys.executable, str(ROOT / "checks" / "validate_db.py")], cwd=ROOT,
                       env=dict(os.environ, APOC3K_DB_DIR=str(db)), capture_output=True, text=True)
    if v.returncode != 0:
        errors.append(f"{name}: its db/ alone does not validate:\n" + (v.stdout + v.stderr)[-2000:])

# 4. Every config value a pack's scripts read is in its own config.
import lupa.lua51 as lua51  # noqa: E402
cfg = packs.load_config()
for name in packs.ORDER:
    sources = packs.script_sources(name, cfg)
    if not sources:
        continue
    rt = lua51.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(sources[packs.config_path(name)])
    have = rt.globals().APOC3K_CONFIG
    for path, text in sources.items():
        code = re.sub(r"--\[\[.*?\]\]", "", text, flags=re.S)  # block comments
        code = re.sub(r"--[^\n]*", "", code)                      # line comments
        for key in sorted(set(re.findall(r'cfg\("([a-z_.]+)"\)', code))):
            node = have
            for part in key.split("."):
                node = node[part] if node is not None and rt.eval("type")(node) == "table" else None
            if node is None:
                errors.append(f"{name}: {path} reads config {key}, which its config does not ship")

if errors:
    print("FAIL")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"OK: {len(contents)} packs; {len(shared)} shared paths, all identical "
      f"({', '.join(sorted(shared))}); no DB key in two packs; each pack's DB validates alone; "
      "every config value read is shipped")
