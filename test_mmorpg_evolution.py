import unittest
from service_mmorpg_evolution import *
class EvolutionTests(unittest.TestCase):
 def test_party_roles(self):
  p=party_composition([{"role":"tank"},{"role":"healer"},{"role":"dps"},{"role":"cc"},{"role":"x"},{"role":"dps"}])
  self.assertEqual(p["size"],5); self.assertLessEqual(p["synergy"],1.12); self.assertGreater(role_modifiers("tank")["guard"],1)
 def test_dungeon_profile(self):
  d={"id":"x","stage":3,"total":3,"diff":"nightmare","elite":True,"rift_affix":"corrupted"}
  a=dungeon_profile(d); self.assertEqual(a,dungeon_profile(d)); self.assertEqual(a["objective"],"boss")
  self.assertLessEqual(a["enemy_mult"],1.18); self.assertGreaterEqual(a["enemy_mult"],1)
 def test_boss_phases(self):
  self.assertEqual([boss_phase(x) for x in (.9,.5,.1)],[1,2,3])
 def test_contribution(self):
  s={"1":{"damage":100},"2":{"healing":100,"objectives":2},"3":{}}
  self.assertAlmostEqual(contribution_share(s,1)+contribution_share(s,2),1)
  self.assertEqual(reward_multiplier(.5,False),0); self.assertLessEqual(reward_multiplier(1),1.25)
 def test_world_and_build(self):
  self.assertLessEqual(exploration_pressure(100,0)["risk_mult"],1.25)
  self.assertEqual(equipment_synergy(["reishi","kido"])["active"],["reishi_conductor"])
 def test_economy_and_guild(self):
  self.assertLessEqual(market_pressure(0,100000),1.15)
  p=guild_project_progress({"10":6000,"11":5000,"12":-1})
  self.assertEqual((p["total"],p["contributors"],p["progress"]),(11000,2,1.0))
if __name__=="__main__": unittest.main()
