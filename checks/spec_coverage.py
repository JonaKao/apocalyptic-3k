"""Check: every module and AI safeguard in the master spec is covered by a feature,
and the mod's hard rules are not violated by files in the project.

Run from the project folder: python3 checks/spec_coverage.py
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
errors = []

spec = (ROOT / "specs" / "master-spec.md").read_text(encoding="utf-8")
modules = sorted({int(m) for m in re.findall(r"### Module (\d+):", spec)})
if modules != list(range(1, 11)):
    errors.append(f"spec should define Modules 1-10, found {modules}")

features = json.loads((ROOT / "features.json").read_text(encoding="utf-8"))
items = features["features"] if isinstance(features, dict) else features
titles = " ".join(f.get("title", "") for f in items)

covered = set()
for group in re.findall(r"Modules? ([0-9, \-a-zA-Z]+)\)", titles):
    for n in re.findall(r"(?<!AI-)\b(\d+)\b", group):
        covered.add(int(n))
for m in modules:
    if m not in covered:
        errors.append(f"Module {m} has no feature")
for n in range(1, 5):
    if f"AI-{n}" not in titles:
        errors.append(f"AI safeguard {n} has no feature")

# Hard asset constraint: no custom models, animations or UI in the mod sources.
banned = (".rigid_model_v2", ".anim", ".bmd", ".variantmeshdefinition", ".twui.xml")
for d in ("db", "script", "ui", "variantmeshes", "animations"):
    for p in (ROOT / d).rglob("*") if (ROOT / d).exists() else []:
        if p.suffix in banned or p.name.endswith(banned):
            errors.append(f"forbidden asset type in mod: {p.relative_to(ROOT)}")

if errors:
    print("FAIL")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"OK: modules {modules} and AI-1..4 covered by {len(items)} features")
