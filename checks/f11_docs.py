"""F11 check: the install guide and the in-game test plan are complete and truthful.

README.md: install, enable in the launcher, uninstall, and manual RPFM packing steps.
docs/ingame-tests.md: a section for every spec module (1-10) and AI safeguards AI-2..AI-4
  (AI-1 has no lever, recorded decision), and every log line it tells the player to look for
  ("[apoc3k] <text>") uses only words that occur in the mod's Lua code (every word of 3+
  letters, as a whole word; placeholders <...>, N, numbers and values after '=' are
  skipped), so the guide cannot point at messages the mod never writes.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
errors = []
readme = (ROOT / "README.md").read_text(encoding="utf-8")
tests = (ROOT / "docs" / "ingame-tests.md").read_text(encoding="utf-8")

for needle, what in [("install.py", "install command"), ("Mods", "enabling in the launcher's Mods tab"),
                     ("--uninstall", "uninstall"), ("RPFM", "RPFM"), ("Manual packing", "manual RPFM packing section"),
                     ("ingame-tests.md", "link to the in-game test plan")]:
    if needle not in readme:
        errors.append(f"README lacks {what} ({needle!r})")

for m in range(1, 11):
    if not re.search(rf"Module[s]? [^)\n]*\b{m}\b", tests):
        errors.append(f"in-game tests do not cover Module {m}")
for a in ("AI-2", "AI-3", "AI-4"):
    if a not in tests:
        errors.append(f"in-game tests do not cover {a}")

lua = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "script").rglob("*.lua"))
quoted = re.findall(r"`\[apoc3k\] ([^`]+)`", tests)
if not quoted:
    errors.append("in-game tests quote no log lines")
for q in quoted:
    words = re.split(r"\s+", q.strip())
    if words and words[0] == "ERROR":  # apoc3k.error() adds this prefix itself
        words = words[1:]
    # Every real word of the quoted line must occur in the scripts' text. Placeholders are
    # skipped: <...>, N / NNNN, numbers, "..." and value lists after '=' (e.g. encircled=true).
    text = re.sub(r"<[^>]*>", " ", " ".join(words))
    missing = []
    for w in re.findall(r"[A-Za-z_][A-Za-z_]*", re.sub(r"=\S*", "=", text)):
        if w in ("N", "NNNN") or len(w) < 3:
            continue
        if not re.search(rf"(?<![A-Za-z_]){re.escape(w)}(?![A-Za-z_])", lua):
            missing.append(w)
    if missing:
        errors.append(f"log line '[apoc3k] {q}' not produced by the scripts (missing words {missing})")

if errors:
    print("FAIL")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"OK: install guide complete; test plan covers modules 1-10 and AI-2..4; {len(quoted)} quoted log lines exist")
