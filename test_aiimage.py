"""AI panel art: panel -> picture mapping, once-only generation, daily cap, breaker, caption limit (no network, fake DB)."""
import _testenv  # noqa: F401  (dummies for aiogram / motor / pymongo when they are not installed)
import asyncio, os, sys, time, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import service_aiimage as A


class FakeCol:
    def __init__(self): self.docs = {}
    async def find_one(self, q, proj=None):
        d = self.docs.get(q.get("_id"))
        if d is None: return None
        d = dict(d)
        if proj and proj.get("data") == 0: d.pop("data", None)
        return d
    async def replace_one(self, q, doc, upsert=False): self.docs[q["_id"]] = dict(doc)
    async def update_one(self, q, u, upsert=False): self.docs.setdefault(q["_id"], {"_id": q["_id"]}).update(u.get("$set", {}))
    async def find_one_and_update(self, q, u, upsert=False, return_document=None):
        d = self.docs.setdefault(q["_id"], {"_id": q["_id"], "n": 0})
        d["n"] = d.get("n", 0) + u["$inc"]["n"]
        return dict(d)
    async def count_documents(self, q): return len(self.docs)


def run(c): return asyncio.run(c)


def _rd(f):
    with open(f, encoding="utf8") as fh:
        return fh.read()


class T(unittest.TestCase):
    def setUp(self):
        self.imgs, self.meta = FakeCol(), FakeCol()
        A.col = lambda n: self.imgs if n == "ai_images" else self.meta
        A._mem.clear(); A._inflight.clear(); A._off_until = 0.0; A._fail_streak = 0
        A.settings.cf_account_id, A.settings.cf_api_token, A.settings.ai_images = "acc", "tok", True
        A.settings.ai_img_daily_max = 3
        self.calls = 0
        async def fake(prompt):
            self.calls += 1
            return b"RAW"
        A._cf_generate = fake
        A._shrink = lambda raw: b"JPG" + raw

    def test_generated_once_then_cached(self):
        p1 = run(A.ensure("home", "scene")); A._mem.clear()  # even after a restart (memory empty) the DB copy is used
        p2 = run(A.ensure("home", "scene"))
        self.assertEqual((p1.data, p2.data, self.calls), (b"JPGRAW", b"JPGRAW", 1))

    def test_changed_prompt_redraws(self):
        run(A.ensure("home", "a")); run(A.ensure("home", "b")); self.assertEqual(self.calls, 2)

    def test_daily_cap_pauses_without_calling_api(self):
        for i in range(3): self.assertIsNotNone(run(A.ensure(f"k{i}", "p")))
        self.assertIsNone(run(A.ensure("k9", "p")))
        self.assertEqual(self.calls, 3)
        self.assertGreater(A._off_until, time.time())
        self.assertIsNone(run(A.ensure("k10", "p")))  # breaker: no counter bump, no call
        self.assertEqual(self.calls, 3)

    def test_quota_error_trips_breaker_and_returns_none(self):
        async def boom(prompt): raise A.CFError(429, "daily free allocation of neurons used")
        A._cf_generate = boom
        self.assertIsNone(run(A.ensure("x", "p")))
        self.assertGreater(A._off_until, time.time())

    def test_disabled_without_credentials(self):
        A.settings.cf_api_token = ""
        self.assertIsNone(run(A.ensure("x", "p"))); self.assertEqual(self.calls, 0)

    def test_concurrent_requests_share_one_generation(self):
        async def go():
            return await asyncio.gather(*[A.ensure("same", "p") for _ in range(5)])
        res = run(go())
        self.assertTrue(all(r is not None for r in res)); self.assertEqual(self.calls, 1)

    def test_caption_limit_ignores_tags(self):
        self.assertTrue(A.caption_ok("<b>" + "x" * 990 + "</b>"))
        self.assertFalse(A.caption_ok("x" * 1100))

    def test_profile_action_uses_static_profile_art(self):
        picked = run(A.pick("prof", "", 123))
        self.assertIsNotNone(picked)
        self.assertEqual(picked[0], "panel:prof")

    def test_photo_edit_retries_with_mongodb_bytes_after_stale_file_id(self):
        key, ph = "profile", A._ph("profile scene")
        self.imgs.docs[key] = {"_id": key, "ph": ph, "file_id": "stale-file-id", "data": b"saved-jpeg"}
        pic = A.Pic(key, ph, "stale-file-id", None)

        class FakeBot:
            def __init__(self): self.calls = 0
            async def edit_message_media(self, media, **kwargs):
                self.calls += 1
                if self.calls == 1:
                    raise A.TelegramBadRequest(None, "wrong file identifier")
                return types.SimpleNamespace(photo=[types.SimpleNamespace(file_id="fresh-file-id")])

        bot = FakeBot()
        msg = types.SimpleNamespace(chat=types.SimpleNamespace(id=77), message_id=9)
        run(A._edit_panel_photo(bot, msg, pic, "profile caption"))
        self.assertEqual(bot.calls, 2)
        self.assertEqual(pic.data, b"saved-jpeg")
        self.assertEqual(pic.file_id, "fresh-file-id")
        self.assertEqual(self.imgs.docs[key]["file_id"], "fresh-file-id")

    def test_pick_static_race_loc_dungeon_boss_and_none(self):
        self.assertEqual(run(A.pick("home", "", 1))[0], "panel:home")
        self.assertEqual(run(A.pick("bnk_dep", "", 1))[0], "panel:bnk_dep")
        self.assertEqual(run(A.pick("race", "quincy", 1))[0], "race:quincy")
        self.assertIsNone(run(A.pick("race", "nope", 1)))
        self.assertEqual(run(A.pick("tr", "las_noches", 1))[0], "loc:las_noches")
        self.assertIsNone(run(A.pick("tr", "zzz", 1)))
        from data_races import DUNGEONS
        d = next(iter(DUNGEONS)); self.assertEqual(run(A.pick("dgd", d, 1))[0], f"dgn:{d}")
        for code in ("bh", "bt", "adm", "whl", "trdhub", "dvn", "dvc", "skm", "xmq"):
            self.assertIsNotNone(run(A.pick(code, "", 1)), code)
        self.assertEqual(run(A.pick("dvn", "", 1))[0], "panel:dvn")
        self.assertEqual(run(A.pick("xmq", "", 1))[0], "panel:xmq")
        self.assertEqual(run(A.pick("future_panel", "", 1))[0], "panel:future_panel")
        for code in ("noop", None): self.assertIsNone(run(A.pick(code, "", 1)), code)

    def test_every_spec_has_a_prompt_and_unique_keys(self):
        group_keys = [key for key, _, _ in A._STATIC_GROUPS]
        self.assertEqual(len(group_keys), len(set(group_keys)))
        self.assertNotEqual(A.STATIC["home"][0], A.STATIC["menu2"][0])
        self.assertNotEqual(A.STATIC["bnk_dep"][0], A.STATIC["bnk_wdr"][0])
        specs = A.all_specs("all")
        self.assertTrue(all(v for v in specs.values()))
        from data_bosses import BOSSES
        self.assertEqual(sum(1 for k in specs if k.startswith("boss:")), len(BOSSES))
        self.assertEqual(sum(1 for k in specs if k.startswith("race:")), 7)

    def test_every_registered_panel_action_resolves_to_art(self):
        import re, glob
        known = set()
        for f in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "handlers_*.py")):
            known |= set(re.findall(r'@action\("([a-z0-9_]+)"\)', _rd(f)))
        needs_context = {"race", "prof", "upg", "evo", "evs", "revo", "rpath", "tr", "hre", "dgd", "bossinfo"}
        no_panel = {"noop", "lang", "jchk"}
        for code in sorted(known - needs_context - no_panel):
            self.assertIsNotNone(run(A.pick(code, "", 1)), code)

    def test_static_codes_are_real_actions(self):
        import re, glob
        known = set()
        for f in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "handlers_*.py")):
            known |= set(re.findall(r'@action\("([a-z0-9_]+)"\)', _rd(f)))
        self.assertEqual(sorted(c for c in A.STATIC if c not in known), [])


if __name__ == "__main__":
    unittest.main()
