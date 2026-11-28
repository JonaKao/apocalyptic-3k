"""Run the mod's offline Lua tests (Lua 5.1 via lupa) against the mock game API.

Each tests/lua/test_*.lua runs in a fresh Lua 5.1 state with, in order:
  tests/mock/mock_game.lua, every other tests/mock/*.lua, config/config.lua,
  script/_lib/mod/*.lua, then the test file.
A test file declares tests with  test("name", function() ... end)  and may use
assert_eq(actual, expected, msg), assert_near(actual, expected, tol, msg), assert_true(v, msg).
The test file names which mod scripts it needs with  require_mod("script/battle/mod/x.lua")
(reloaded before every test), or loads one immediately with  load_file("...").

    python3 tests/run_lua_tests.py            # all tests
    python3 tests/run_lua_tests.py fire       # only files whose name contains "fire"
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TESTS = ROOT / "tests" / "lua"
MOCKS = ROOT / "tests" / "mock"

PRELUDE = r"""
local __tests = {}
function test(name, fn) table.insert(__tests, { name = name, fn = fn }) end
function assert_true(v, msg) if not v then error((msg or "expected true") , 2) end end
function assert_eq(a, b, msg)
  if a ~= b then error((msg and (msg .. ": ") or "") .. "expected " .. tostring(b) .. ", got " .. tostring(a), 2) end
end
function assert_near(a, b, tol, msg)
  if type(a) ~= "number" or math.abs(a - b) > (tol or 1e-6) then
    error((msg and (msg .. ": ") or "") .. "expected ~" .. tostring(b) .. ", got " .. tostring(a), 2)
  end
end
function __run_tests(reset)
  local results = {}
  for _, t in ipairs(__tests) do
    if reset then reset() end
    local ok, err = pcall(t.fn)
    table.insert(results, { t.name, ok, err and tostring(err) or "" })
  end
  return results
end
"""


def load(rt, path):
    src = path.read_text(encoding="utf-8")
    fn, err = rt.eval("function(s, n) local f, e = loadstring(s, n) return f, e end")(src, "@" + path.relative_to(ROOT).as_posix())
    if fn is None:
        raise RuntimeError(err)
    fn()


def run_file(test_file):
    import lupa.lua51 as l
    rt = l.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(PRELUDE)
    load(rt, MOCKS / "mock_game.lua")
    for m in sorted(MOCKS.glob("*.lua")):
        if m.name != "mock_game.lua":
            load(rt, m)
    loaded = set()

    def require_mod(rel):
        if rel in loaded:
            return
        loaded.add(rel)
        load(rt, ROOT / rel)

    def load_base():
        load(rt, ROOT / "config" / "config.lua")
        for f in sorted((ROOT / "script" / "_lib" / "mod").glob("*.lua")):
            load(rt, f)
        for rel in sorted(loaded):
            load(rt, ROOT / rel)

    rt.globals().require_mod = require_mod
    rt.globals().load_file = lambda rel: load(rt, ROOT / rel)  # load now, unconditionally
    load(rt, ROOT / "config" / "config.lua")
    for f in sorted((ROOT / "script" / "_lib" / "mod").glob("*.lua")):
        load(rt, f)
    load(rt, test_file)
    # each test starts from a clean mock + freshly loaded mod scripts
    reset = rt.globals().mock.reset

    def fresh():
        mode = rt.globals().TEST_MODE or "battle"
        reset(mode)
        rt.execute("apoc3k = nil")
        load_base()
        setup = rt.globals().setup
        if setup is not None:
            setup()

    results = rt.globals().__run_tests(fresh)
    return [(r[1], r[2], r[3]) for r in results.values()]


def main():
    pattern = sys.argv[1] if len(sys.argv) > 1 else ""
    files = sorted(TESTS.glob("test_*.lua"))
    files = [f for f in files if pattern in f.name]
    if not files:
        print("FAIL: no tests found in tests/lua/")
        sys.exit(1)
    passed = failed = 0
    for f in files:
        try:
            results = run_file(f)
        except Exception as e:  # noqa: BLE001
            print(f"FAIL {f.name}: could not load: {e}")
            failed += 1
            continue
        for name, ok, err in results:
            if ok:
                passed += 1
            else:
                failed += 1
                print(f"FAIL {f.name} :: {name}\n     {err}")
    print(f"{'OK' if failed == 0 else 'FAIL'}: {passed} passed, {failed} failed "
          f"({len(files)} files)")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
