"""Check: every DB override in db/ is a valid RPFM TSV for the installed game.

For each db/<table>/<name>.tsv:
  - the table exists in the 3K schema (vanilla/schema/<table>.json, from extract_vanilla.py)
  - line 1 has exactly the schema's columns, in order; line 2 is
    "#<table>;<version>;db/<table>/<name>" with the vanilla version
  - every value parses as its column's type (integers, floats, booleans)
  - every reference column value is empty or exists in the referenced vanilla table/column
    or in the mod's own rows of that table (references to engine enum tables that are not
    shipped in the game's packs cannot be checked and are listed in the output)
  - new keys (non-reference key columns whose value is not in vanilla) start with "apoc3k_"
  - no duplicate keys inside the mod's rows of a table, and no key overridden by two
    different mod files of the same table (which row wins would depend on file order)
"""
import csv
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
V = ROOT / "vanilla"
DBDIR = pathlib.Path(os.environ.get("APOC3K_DB_DIR", ROOT / "db"))  # override for tests
errors = []
csv.field_size_limit(10 ** 8)

INT_TYPES = {"I16", "I32", "I64", "OptionalI16", "OptionalI32", "OptionalI64"}
FLOAT_TYPES = {"F32", "F64"}


def read_tsv(path):
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    return rows[0], rows[1], rows[2:]


_vanilla_cols = {}


def vanilla_column(table, column):
    key = (table, column)
    if key not in _vanilla_cols:
        vals = set()
        for f in (V / "db" / table).glob("*.tsv"):
            head, _, rows = read_tsv(f)
            if column in head:
                i = head.index(column)
                vals.update(r[i] for r in rows if len(r) > i)
        _vanilla_cols[key] = vals
    return _vanilla_cols[key]


def mod_column(table, column):
    vals = set()
    for f in (DBDIR / table).glob("*.tsv"):
        head, _, rows = read_tsv(f)
        if column in head:
            i = head.index(column)
            vals.update(r[i] for r in rows if len(r) > i)
    return vals


if not (V / "schema").is_dir():
    errors.append("vanilla/schema/ missing: run python3 tools/extract_vanilla.py --schema")

tsvs = sorted(DBDIR.glob("*/*.tsv")) if DBDIR.exists() else []
total_rows = 0
unverifiable = set()
table_keys = {}  # table -> {key: file stem}, to catch two mod files overriding one key
for path in tsvs if not errors else []:
    rel = path.relative_to(DBDIR.parent).as_posix()
    table = path.parent.name
    sfile = V / "schema" / f"{table}.json"
    if not sfile.exists():
        errors.append(f"{rel}: table {table} not in the 3K schema")
        continue
    schema = json.loads(sfile.read_text(encoding="utf-8"))
    cols = [c["name"] for c in schema["columns"]]
    head, meta, rows = read_tsv(path)
    total_rows += len(rows)
    if head != cols:
        errors.append(f"{rel}: header does not match schema columns {cols}")
        continue
    expected_meta = f"#{table};{schema['version']};db/{table}/{path.stem}"
    if not meta or meta[0] != expected_meta:
        errors.append(f"{rel}: line 2 should start with {expected_meta}")
    key_idx = [i for i, c in enumerate(schema["columns"]) if c["is_key"]]
    seen = set()
    owners = table_keys.setdefault(table, {})
    for n, row in enumerate(rows, 3):
        if len(row) != len(cols):
            errors.append(f"{rel}:{n}: {len(row)} values for {len(cols)} columns")
            continue
        k = tuple(row[i] for i in key_idx)
        if k in seen:
            errors.append(f"{rel}:{n}: duplicate key {k}")
        seen.add(k)
        if k in owners and owners[k] != path.stem:
            errors.append(f"{rel}:{n}: key {k} also overridden by {owners[k]}.tsv (conflicting mod rows)")
        owners[k] = path.stem
        for i, c in enumerate(schema["columns"]):
            v, ft = row[i], c["field_type"]
            if isinstance(ft, str) and ft in INT_TYPES and v != "":
                try:
                    int(v)
                except ValueError:
                    errors.append(f"{rel}:{n}: {c['name']}={v!r} is not an integer")
            elif isinstance(ft, str) and ft in FLOAT_TYPES:
                try:
                    float(v)
                except ValueError:
                    errors.append(f"{rel}:{n}: {c['name']}={v!r} is not a number")
            elif ft == "Boolean" and v not in ("true", "false", "1", "0"):
                errors.append(f"{rel}:{n}: {c['name']}={v!r} is not a boolean")
            ref = c.get("is_reference")
            if ref and v != "":
                rtable = ref[0] + "_tables"
                if not (V / "db" / rtable).is_dir():
                    unverifiable.add(f"{rtable}.{ref[1]}")  # engine enum tables not shipped in packs
                elif v not in vanilla_column(rtable, ref[1]) and v not in mod_column(rtable, ref[1]):
                    errors.append(f"{rel}:{n}: {c['name']}={v!r} not found in {rtable}.{ref[1]}")
            elif c["is_key"] and v not in vanilla_column(table, c["name"]) \
                    and not v.startswith("apoc3k_"):
                errors.append(f"{rel}:{n}: new key {c['name']}={v!r} must start with apoc3k_")

if errors:
    print("FAIL")
    for e in errors[:60]:
        print(" -", e)
    if len(errors) > 60:
        print(f" ... and {len(errors) - 60} more")
    sys.exit(1)
print(f"OK: {len(tsvs)} DB override files, {total_rows} rows valid against the 3K schema"
      + (f"; unverifiable refs (table not in game packs): {sorted(unverifiable)}" if unverifiable else ""))
