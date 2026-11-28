"""Tests for the script rules in checks/lua_lint.py."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "checks"))
from lua_lint import rule_errors  # noqa: E402

F = "script/battle/mod/x.lua"


class RawCallbackRule(unittest.TestCase):
    def flagged(self, line):
        return any("raw callback" in e for e in rule_errors(F, line))

    def test_literal_receivers_are_flagged(self):
        self.assertTrue(self.flagged('core:add_listener("a", "E", true, f, true)'))
        self.assertTrue(self.flagged('bm:repeat_callback(f, 500, "x")'))

    def test_any_receiver_is_flagged(self):
        self.assertTrue(self.flagged('get_bm():repeat_callback(function() end, 1, "x")'))
        self.assertTrue(self.flagged('get_bm():callback(f, 1, "x")'))
        self.assertTrue(self.flagged('local b = get_bm() b:watch(c, 0, f, "x")'))
        self.assertTrue(self.flagged('battle_manager:callback(f)'))
        self.assertTrue(self.flagged('cm:add_timer("x", 1)'))

    def test_wrappers_and_strings_are_fine(self):
        self.assertFalse(self.flagged('apoc3k.every("x", cfg, f)'))
        self.assertFalse(self.flagged('apoc3k.listen("x", "E", true, f)'))
        self.assertFalse(self.flagged('local s = "bm:callback("'))
        self.assertFalse(self.flagged('-- core:add_listener( is forbidden'))

    def test_core_file_is_exempt(self):
        self.assertEqual(rule_errors("script/_lib/mod/apoc3k_core.lua",
                                     'get_bm():repeat_callback(f, i, n)'), [])


class NumberRule(unittest.TestCase):
    def numbers(self, line):
        return [e for e in rule_errors(F, line) if "number" in e]

    def test_numbers_flagged(self):
        self.assertTrue(self.numbers("local a = 7"))
        self.assertTrue(self.numbers("local a = 0x1F"))
        self.assertTrue(self.numbers("local a = .5"))

    def test_comment_marker_inside_string_does_not_hide_numbers(self):
        self.assertTrue(self.numbers('local s = "--" local y = 7'))

    def test_allowed(self):
        self.assertFalse(self.numbers("local a = 0 + 1 - 2"))
        self.assertFalse(self.numbers("local a = 7 -- apoc3k:allow-number reason"))
        self.assertFalse(self.numbers("local s = [[ 77 ]]"))
        self.assertFalse(self.numbers('local s = "v1.5"'))


if __name__ == "__main__":
    unittest.main()
