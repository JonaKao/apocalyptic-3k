"""Generate the mod's DB overrides in db/ from vanilla data x config/config.lua.

    python3 tools/gen_db.py

db/ is fully owned by this script: it is deleted and rewritten on every run, so never
edit db/ by hand. Each feature adds a module tools/dbgen/<name>.py with functions
decorated by @generator; they receive a Ctx and return Table objects.

Ctx gives:
  ctx.cfg                  config/config.lua as nested Python dicts/lists
  ctx.cfg_get("a.b.c")     one value (KeyError if missing)
  ctx.vanilla(table)       Table of every vanilla row of a table (all its files merged)
Table: .table, .columns, .rows (list of dicts), .new(name, rows) -> output Table.
"""
import csv
import importlib
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
V = ROOT / "vanilla"
DB = ROOT / "db"
GENERATORS = []
csv.field_size_limit(10 ** 8)


def generator(fn):
    GENERATORS.append(fn)
    return fn


def lua_to_py(obj):
    """Convert a lupa table into dicts / lists (lists when keys are 1..n)."""
    try:
        from lupa.lua51 import lua_type
    except ImportError:  # pragma: no cover
        from lupa import lua_type
    if lua_type(obj) != "table":
        return obj
    keys = list(obj.keys())
    if keys and all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(1, len(keys) + 1)):
        return [lua_to_py(obj[k]) for k in range(1, len(keys) + 1)]
    return {k: lua_to_py(obj[k]) for k in keys}


def load_config():
    import lupa.lua51 as l
    rt = l.LuaRuntime(unpack_returned_tuples=True)
    rt.execute((ROOT / "config" / "config.lua").read_text(encoding="utf-8"))
    return lua_to_py(rt.globals().APOC3K_CONFIG)


def fmt(value, field_type):
    if isinstance(value, bool):
        return "true" if value else "false"
    if field_type in ("F32", "F64"):
        return f"{float(value):.4f}"
    if field_type in ("I16", "I32", "I64", "OptionalI16", "OptionalI32", "OptionalI64"):
        return str(int(round(float(value)))) if value != "" else ""
    return str(value)


class Table:
    def __init__(self, table, columns, rows, name=None, schema=None):
        self.table, self.columns, self.rows, self.name = table, columns, rows, name
        self.schema = schema

    def new(self, name, rows):
        return Table(self.table, self.columns, rows, name, self.schema)

    def key_columns(self):
        return [c["name"] for c in self.schema["columns"] if c["is_key"]]


class Ctx:
    def __init__(self, cfg):
        self.cfg = cfg
        self._cache = {}

    def cfg_get(self, path):
        node = self.cfg
        for part in path.split("."):
            node = node[part]
        return node

    def schema(self, table):
        return json.loads((V / "schema" / f"{table}.json").read_text(encoding="utf-8"))

    def vanilla(self, table):
        if table not in self._cache:
            schema = self.schema(table)
            columns = [c["name"] for c in schema["columns"]]
            rows = []
            for f in sorted((V / "db" / table).glob("*.tsv")):
                with open(f, encoding="utf-8", newline="") as fh:
                    data = list(csv.reader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))
                head = data[0]
                for r in data[2:]:
                    rows.append(dict(zip(head, r)))
            self._cache[table] = Table(table, columns, rows, schema=schema)
        t = self._cache[table]
        return Table(t.table, t.columns, [dict(r) for r in t.rows], schema=t.schema)


def write(t):
    assert t.name and t.name.startswith("apoc3k_"), f"output name must start with apoc3k_: {t.name}"
    types = {c["name"]: c["field_type"] for c in t.schema["columns"]}
    out = DB / t.table / f"{t.name}.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    meta = f"#{t.table};{t.schema['version']};db/{t.table}/{t.name}"
    with open(out, "w", encoding="utf-8", newline="") as fh:
        fh.write("\t".join(t.columns) + "\n")
        fh.write(meta + "\t" * (len(t.columns) - 1) + "\n")
        for r in t.rows:
            fh.write("\t".join(fmt(r.get(c, ""), types[c]) if isinstance(types[c], str) else str(r.get(c, ""))
                               for c in t.columns) + "\n")
    return out


def load_generators():
    pkg = ROOT / "tools" / "dbgen"
    if not pkg.is_dir():
        return
    sys.path.insert(0, str(ROOT / "tools"))
    for f in sorted(pkg.glob("*.py")):
        if f.name != "__init__.py":
            importlib.import_module(f"dbgen.{f.stem}")


def main():
    if not (V / "schema").is_dir():
        sys.exit("vanilla/ not extracted: run python3 tools/extract_vanilla.py")
    load_generators()
    ctx = Ctx(load_config())
    if DB.exists():
        shutil.rmtree(DB)
    written = []
    for g in GENERATORS:
        result = g(ctx) or []
        for t in (result if isinstance(result, list) else [result]):
            if t.rows:
                written.append(write(t))
    print(f"gen_db: {len(written)} tables written by {len(GENERATORS)} generators")
    return written


sys.modules.setdefault("gen_db", sys.modules[__name__])

if __name__ == "__main__":
    main()
