"""Tests for the battle DB generators (tools/dbgen/battle.py)."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import gen_db  # noqa: E402
from dbgen import battle  # noqa: E402


def totals(ctx, table):
    units = {r["key"]: r for r in ctx.vanilla("land_units_tables").rows}
    out = {}
    for r in table.rows:
        out[r["land_unit"]] = out.get(r["land_unit"], 0) + int(r["num_composed_entities"])
    return units, out


class ScaleProfiles(unittest.TestCase):
    def ctx(self, profile):
        cfg = gen_db.load_config()
        cfg["scale"]["profile"] = profile
        return gen_db.Ctx(cfg)

    def test_baseline_is_1_5x(self):
        ctx = self.ctx("baseline")
        units, t = totals(ctx, battle.unit_scale(ctx))
        spear = "3k_main_unit_metal_sabre_infantry"
        self.assertIn(spear, t)
        self.assertAlmostEqual(t[spear], 240, delta=2)

    def test_stress_is_2x(self):
        ctx = self.ctx("stress")
        units, t = totals(ctx, battle.unit_scale(ctx))
        self.assertAlmostEqual(t["3k_main_unit_metal_sabre_infantry"], 320, delta=2)
        cav = [lu for lu in t if units[lu]["category"] == "cavalry" and units[lu]["class"] != "com"]
        self.assertTrue(cav)
        vanilla = {}
        scaled_rows = {(r["land_unit"], r["composed_entity"]) for r in battle.unit_scale(ctx).rows}
        for r in ctx.vanilla("land_units_templates_tables").rows:
            if (r["land_unit"], r["composed_entity"]) in scaled_rows:
                vanilla[r["land_unit"]] = vanilla.get(r["land_unit"], 0) + int(r["num_composed_entities"])
        for lu in cav:
            self.assertAlmostEqual(t[lu], 2 * vanilla[lu], delta=2, msg=lu)

    def test_generals_and_single_entities_untouched(self):
        ctx = self.ctx("stress")
        units, t = totals(ctx, battle.unit_scale(ctx))
        self.assertFalse([lu for lu in t if units[lu]["class"] == "com"], "general units are not scaled")

    def test_hp_pool_scales_with_men(self):
        ctx = self.ctx("baseline")
        new = {(r["land_unit"], r["composed_entity"]): r for r in battle.unit_scale(ctx).rows}
        for r in ctx.vanilla("land_units_templates_tables").rows:
            k = (r["land_unit"], r["composed_entity"])
            if k in new and int(r["num_composed_entities"]) > 0:
                per_old = int(r["hp_pool"]) / int(r["num_composed_entities"])
                per_new = new[k]["hp_pool"] / new[k]["num_composed_entities"]
                self.assertAlmostEqual(per_old, per_new, delta=per_old * 0.02 + 1)


if __name__ == "__main__":
    unittest.main()
