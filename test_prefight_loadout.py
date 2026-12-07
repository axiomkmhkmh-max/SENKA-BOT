"""Ability Loadout Pre-Fight Selection (service_abilities.prefight / set_prefight / consume_prefight).
Run: python -m unittest test_prefight_loadout -v"""
import asyncio, copy, os, sys, time, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _testenv  # noqa: F401  (stubs missing third-party packages)
import service_abilities as SA


def _setp(doc, path, val):
    cur = doc
    keys = path.split(".")
    for k in keys[:-1]:
        cur = cur.setdefault(k, {})
    cur[keys[-1]] = val


def _unset(doc, path):
    cur = doc
    keys = path.split(".")
    for k in keys[:-1]:
        cur = cur.get(k)
        if cur is None:
            return False
    return cur.pop(keys[-1], None) is not None


def _has(doc, path):
    cur = doc
    for k in path.split("."):
        if not isinstance(cur, dict) or k not in cur:
            return False
        cur = cur[k]
    return True


class _Res:
    def __init__(self, n): self.modified_count = n


class FakeCol:
    def __init__(self, docs): self.docs = docs

    async def find_one(self, q, proj=None):
        for d in self.docs:
            if all(d.get(k) == v for k, v in q.items() if not isinstance(v, dict)):
                return d
        return None

    async def update_one(self, q, upd):
        for d in self.docs:
            ok = all(d.get(k) == v for k, v in q.items() if not isinstance(v, dict))
            for k, v in q.items():
                if isinstance(v, dict) and "$exists" in v and _has(d, k) != v["$exists"]:
                    ok = False
            if ok:
                n = 0
                for p, v in (upd.get("$set") or {}).items():
                    _setp(d, p, v); n = 1
                for p in (upd.get("$unset") or {}):
                    n = 1 if _unset(d, p) else n
                return _Res(n)
        return _Res(0)


def char(**kw):
    ch = {"user_id": 1, "race": "shinigami", "level": 50, "abil": {"own": {"getsuga": ["jujisho"]}}}
    ch.update(kw)
    return ch


class Pure(unittest.TestCase):
    def test_default_without_pre(self):
        ch = char()
        self.assertEqual(SA.effective_picks(ch), SA.picks(ch))

    def test_live_pre_overrides_only_that_button(self):
        ch = char()
        ch["abil"]["pre"] = {"pick": {"gt": "jujisho"}, "exp": time.time() + 60}
        eff = SA.effective_picks(ch)
        self.assertEqual(eff["gt"], "jujisho")
        self.assertEqual(eff["sg"], SA.picks(ch)["sg"])
        self.assertNotEqual(SA.picks(ch)["gt"], "jujisho")  # the saved loadout is untouched
        self.assertEqual(SA.loadout(ch)["ab"]["gt"]["tid"], "jujisho")

    def test_expired_pre_ignored(self):
        ch = char()
        ch["abil"]["pre"] = {"pick": {"gt": "jujisho"}, "exp": time.time() - 1}
        self.assertEqual(SA.effective_picks(ch)["gt"], SA.picks(ch)["gt"])

    def test_unowned_type_never_applies(self):
        ch = char()
        ch["abil"]["pre"] = {"pick": {"gt": "black"}, "exp": time.time() + 60}  # card not owned: forged / stale data
        self.assertEqual(SA.effective_picks(ch)["gt"], SA.picks(ch)["gt"])

    def test_wrong_family_type_never_applies(self):
        ch = char()
        ch["abil"]["pre"] = {"pick": {"gt": "utsusemi"}, "exp": time.time() + 60}
        self.assertEqual(SA.effective_picks(ch)["gt"], SA.picks(ch)["gt"])


class Service(unittest.TestCase):
    def setUp(self):
        self.docs = [char()]
        self.battles = []
        cols = {"characters": FakeCol(self.docs), "battles": FakeCol(self.battles)}
        self._col, self._get = SA.col, SA.get_char
        SA.col = lambda name: cols[name]
        async def get_char(uid):
            return copy.deepcopy(self.docs[0]) if uid == 1 else None
        SA.get_char = get_char

    def tearDown(self):
        SA.col, SA.get_char = self._col, self._get

    def run_(self, coro):
        return asyncio.new_event_loop().run_until_complete(coro)

    def test_set_and_effective(self):
        self.assertEqual(self.run_(SA.set_prefight(1, "gt", "jujisho")), "ok")
        self.assertEqual(SA.effective_picks(self.docs[0])["gt"], "jujisho")
        self.assertNotIn("gt", (self.docs[0]["abil"].get("pick") or {}))  # nothing permanent written

    def test_not_owned_rejected(self):
        self.assertEqual(self.run_(SA.set_prefight(1, "gt", "black")), "notowned")
        self.assertNotIn("pre", self.docs[0]["abil"])

    def test_bad_button_and_kido_rejected(self):
        self.assertEqual(self.run_(SA.set_prefight(1, "zz", "jujisho")), "bad")
        self.assertEqual(self.run_(SA.set_prefight(1, "kd", "hado1")), "bad")
        self.assertEqual(self.run_(SA.set_prefight(2, "gt", "jujisho")), "nochar")

    def test_locked_during_fight(self):
        self.battles.append({"user_id": 1, "status": "active"})
        self.assertEqual(self.run_(SA.set_prefight(1, "gt", "jujisho")), "infight")

    def test_consume_once(self):
        self.run_(SA.set_prefight(1, "gt", "jujisho"))
        ch = copy.deepcopy(self.docs[0])
        self.assertTrue(self.run_(SA.consume_prefight(1, ch)))
        self.assertFalse(self.run_(SA.consume_prefight(1, ch)))  # a second (repeated) start spends nothing more
        self.assertEqual(SA.effective_picks(self.docs[0])["gt"], SA.picks(self.docs[0])["gt"])

    def test_consume_without_pre_is_noop(self):
        self.assertFalse(self.run_(SA.consume_prefight(1, copy.deepcopy(self.docs[0]))))

    def test_clear(self):
        self.run_(SA.set_prefight(1, "gt", "jujisho"))
        self.assertTrue(self.run_(SA.clear_prefight(1)))
        self.assertFalse(SA.prefight(self.docs[0]))


class Texts(unittest.TestCase):
    def test_parity(self):
        import re, locale_expansion as L
        self.assertEqual(set(L.FA), set(L.EN))
        for k in L.FA:
            self.assertEqual(set(re.findall(r"\{(\w+)\}", L.FA[k])), set(re.findall(r"\{(\w+)\}", L.EN[k])), k)


if __name__ == "__main__":
    unittest.main()
