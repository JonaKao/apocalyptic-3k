"""Tests for the build tools: the DB validator must accept good rows and reject bad ones."""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import gen_db  # noqa: E402


def validate(dbdir):
    env = dict(os.environ, APOC3K_DB_DIR=str(dbdir))
    return subprocess.run([sys.executable, str(ROOT / "checks" / "validate_db.py")],
                          capture_output=True, text=True, env=env)


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = pathlib.Path(self.tmp.name) / "db"
        gen_db.DB = self.db
        self.ctx = gen_db.Ctx(gen_db.load_config())

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, table, name, rows):
        t = self.ctx.vanilla(table).new(name, rows)
        return gen_db.write(t)

    def test_valid_kv_override_passes(self):
        self.write("_kv_fatigue_tables", "apoc3k_fatigue", [{"key": "running", "value": 5.6}])
        r = validate(self.db)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_bad_float_fails(self):
        out = self.write("_kv_fatigue_tables", "apoc3k_fatigue", [{"key": "running", "value": 5}])
        out.write_text(out.read_text(encoding="utf-8").replace("5.0000", "fast"), encoding="utf-8")
        r = validate(self.db)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not a number", r.stdout)

    def test_dangling_reference_fails(self):
        self.write("effect_bundles_to_effects_junctions_tables", "apoc3k_test", [{
            "effect_bundle_key": "apoc3k_missing_bundle", "effect_key": "no_such_effect",
            "effect_scope": "force_to_force_own", "value": 1, "advancement_stage": ""}])
        r = validate(self.db)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not found in effect_bundles_tables.key", r.stdout)
        self.assertIn("not found in effects_tables.effect", r.stdout)

    def test_reference_to_mod_row_passes(self):
        bundles = self.ctx.vanilla("effect_bundles_tables")
        row = dict(bundles.rows[0], key="apoc3k_test_bundle")
        self.write("effect_bundles_tables", "apoc3k_test", [row])
        self.write("effect_bundles_to_effects_junctions_tables", "apoc3k_test", [{
            "effect_bundle_key": "apoc3k_test_bundle",
            "effect_key": "3k_main_effect_force_military_supplies_territory_own",
            "effect_scope": "force_to_force_own", "value": 1, "advancement_stage": ""}])
        r = validate(self.db)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_new_key_without_prefix_fails(self):
        bundles = self.ctx.vanilla("effect_bundles_tables")
        row = dict(bundles.rows[0], key="my_bundle")
        self.write("effect_bundles_tables", "apoc3k_test", [row])
        r = validate(self.db)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("must start with apoc3k_", r.stdout)

    def test_duplicate_key_fails(self):
        self.write("_kv_fatigue_tables", "apoc3k_fatigue",
                   [{"key": "running", "value": 5}, {"key": "running", "value": 6}])
        r = validate(self.db)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("duplicate key", r.stdout)

    def test_same_key_in_two_mod_files_fails(self):
        self.write("_kv_fatigue_tables", "apoc3k_a", [{"key": "running", "value": 5}])
        self.write("_kv_fatigue_tables", "apoc3k_b", [{"key": "running", "value": 6}])
        r = validate(self.db)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("also overridden by", r.stdout)

    def test_output_name_needs_prefix(self):
        with self.assertRaises(AssertionError):
            self.write("_kv_fatigue_tables", "fatigue", [{"key": "running", "value": 5}])

    def test_config_reaches_python(self):
        self.assertEqual(self.ctx.cfg_get("fire.scan_interval_ms"), 1000)
        self.assertEqual(self.ctx.cfg_get("fervour.tiers")[0]["min"], 50)



class PackTests(unittest.TestCase):
    """A generated TSV must end up in a pack as a real DB table (what build.py relies on)."""

    def test_tsv_becomes_db_table_in_pack(self):
        from rpfm_client import GAME_KEY, Rpfm
        with tempfile.TemporaryDirectory() as tmp:
            stage = pathlib.Path(tmp)
            gen_db.DB = stage / "db"
            ctx = gen_db.Ctx(gen_db.load_config())
            gen_db.write(ctx.vanilla("_kv_fatigue_tables").new(
                "apoc3k_pack_test", [{"key": "running", "value": 5}, {"key": "charging", "value": 21}]))
            out = stage / "t.pack"
            with Rpfm() as r:
                r.job("session.set_game", game=GAME_KEY, rebuild_dependencies=False)
                p = r.call("pack.new", name="t.pack")
                try:
                    r.call("files.add_from_disk", pack=p["key"], paths=[str(stage / "db")],
                           include_base_folder=True)
                    r.call("pack.save", pack=p["key"], path=str(out))
                finally:
                    r.call("pack.close", pack=p["key"])
                p = r.call("pack.open", paths=[str(out)])
                try:
                    path = "db/_kv_fatigue_tables/apoc3k_pack_test"
                    info = r.call("table.info", file={"source": {"pack": p["key"]}, "path": path})
                    rows = r.call("table.rows", file={"source": {"pack": p["key"]}, "path": path})
                finally:
                    r.call("pack.close", pack=p["key"])
            self.assertEqual(info["row_count"], 2)
            self.assertEqual(sorted(tuple(x["values"]) for x in rows["rows"]),
                             [("charging", 21.0), ("running", 5.0)])


if __name__ == "__main__":
    unittest.main()
