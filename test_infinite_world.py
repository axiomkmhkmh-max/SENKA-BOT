"""SENKA 3.0: pure rules, locale parity, callback budget and visual registry (no network, no Mongo)."""
import _testenv  # noqa: F401
import asyncio, os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_infinite_world as D
import locale_infinite as L
import service_visual as V

PH = re.compile(r"{(\w+)}")
HERE = os.path.dirname(os.path.abspath(__file__))


def _src(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


class Rules(unittest.TestCase):
    def test_danger_scale_bounded(self):
        self.assertEqual(D.danger_scale(0), 1.0)
        self.assertLessEqual(D.danger_scale(100, 100), 1.6)

    def test_migration_share_bounded(self):
        self.assertEqual(D.migration_share(10, 50), 0.0)
        self.assertLessEqual(D.migration_share(100, 0), 0.20)

    def test_facility_cost_grows(self):
        c0, m0 = D.facility_cost("training", 0); c1, m1 = D.facility_cost("training", 1)
        self.assertGreater(c1, c0); self.assertGreater(m1, m0)

    def test_domain_bonus_capped_by_max(self):
        b = D.domain_bonus({"training": 99})
        self.assertAlmostEqual(b["mastery"], D.FACILITIES["training"]["max"] * D.FACILITIES["training"]["per"])

    def test_adaptation_bounded_and_fair(self):
        p = D.adaptive_profile(["at"] * 20, "predator")
        self.assertEqual(p["counter"], "at"); self.assertLessEqual(p["resist"], 0.24)
        self.assertIsNone(D.adaptive_profile(["at", "hvy", "df"], "hunter")["counter"])

    def test_raid_phase(self):
        self.assertEqual(D.raid_phase(100, 100), 1); self.assertEqual(D.raid_phase(60, 100), 2); self.assertEqual(D.raid_phase(10, 100), 3)


class Locale(unittest.TestCase):
    def test_parity(self):
        self.assertEqual(set(L.FA), set(L.EN))
        for k in L.FA:
            self.assertEqual(set(PH.findall(L.FA[k])), set(PH.findall(L.EN[k])), k)

    def test_keys_the_handlers_can_ask_for(self):
        """Every key the handlers can build dynamically ("iw_step_" + st, "iw_f_" + kind, ...) must exist."""
        need = {"iw_step_ok", "iw_step_ready", "iw_step_lost", "iw_step_bad", "iw_missing", "iw_retry", "iw_busy", "iw_nochar",
                "iw_closed", "iw_bad", "iw_raid_ok", "iw_raid_won"}
        need |= {"iw_domain_" + s for s in ("max", "cost", "bad", "retry")}
        need |= {"iw_spec_" + s for s in ("ok", "locked", "bad")}
        need |= {"iw_f_" + k for k in D.FACILITIES} | {"iw_s_" + k for k in D.SPECIALIZATIONS}
        need |= {"iw_arch_" + k for k in D.ARCHETYPES} | {"iw_tele_" + p["telegraph"] for p in D.RAID_PHASES}
        need |= {"iw_" + k for k in ("safe", "balanced", "deep", "cautious", "advance", "hazard", "extract", "strike", "guard", "support")}
        self.assertEqual(need - set(L.FA), set())
        self.assertEqual(need - set(L.EN), set())

    def test_handlers_use_only_existing_literal_keys(self):
        """Complete literal keys only: ctx.t("iw_x") or ctx.t("iw_x", ...). A prefix followed by '+' is dynamic
        and is covered by test_keys_the_handlers_can_ask_for."""
        used = set(re.findall(r'ctx\.t\("(iw_\w+)"\s*[,)]', _src("handlers_infinite_world.py")))
        self.assertTrue(used)
        self.assertEqual(used - set(L.FA), set())


class CallbackBudget(unittest.TestCase):
    """security.make_cb raises above 64 bytes: '<code>:<arg>:<owner>:<10-char sig>'. Owner up to 13 digits."""
    def test_every_new_button_fits(self):
        args = {"ixp": ["safe", "balanced", "deep", "cautious", "advance", "hazard", "extract", ""],
                "ird": ["new", "strike", "guard", "support", ""],
                "idm": list(D.FACILITIES) + [""], "isp": list(D.SPECIALIZATIONS) + [""], "inm": [""], "inf": [""]}
        for code, xs in args.items():
            for a in xs:
                data = f"{code}:{a}:{10 ** 13 - 1}:" + "x" * 10
                self.assertLessEqual(len(data.encode()), 64, data)

    def test_handlers_never_put_document_ids_in_buttons(self):
        src = _src("handlers_infinite_world.py")
        self.assertNotIn("{eid}", src); self.assertNotIn("{rid}", src)


class Visual(unittest.TestCase):
    def test_registry_distinct_art(self):
        keys = [k for k, _, _ in V.PANELS]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(V.lookup("inf")[0], "inf_home"); self.assertIsNone(V.lookup("nope"))

    def test_palette_rules(self):
        for bad in ("turquoise", "cyan", "purple", "neon"):
            self.assertIn("no " + bad, V.STYLE)

    def test_disabled_without_credentials(self):
        saved = {k: os.environ.pop(k, None) for k in ("IMAGE_PROVIDER", "IMAGE_API_KEY", "CF_ACCOUNT_ID", "CF_API_TOKEN", "IMAGE_GENERATION_ENABLED")}
        try:
            self.assertFalse(V.generation_enabled())
            os.environ["IMAGE_PROVIDER"] = "openai"; os.environ["IMAGE_API_KEY"] = "x"
            self.assertTrue(V.generation_enabled())
            os.environ["IMAGE_GENERATION_ENABLED"] = "0"
            self.assertFalse(V.generation_enabled())
        finally:
            for k in ("IMAGE_PROVIDER", "IMAGE_API_KEY", "IMAGE_GENERATION_ENABLED"):
                os.environ.pop(k, None)
            for k, v in saved.items():
                if v is not None: os.environ[k] = v

    def test_manifest_counts(self):
        m = asyncio.run(V.manifest({"a": "x", "b": "y"}, {"a"}))
        self.assertEqual((m["total"], m["cached"], m["missing"]), (2, 1, 1))


if __name__ == "__main__":
    unittest.main()
