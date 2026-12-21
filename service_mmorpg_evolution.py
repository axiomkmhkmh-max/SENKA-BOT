"""Bounded, additive MMORPG evolution rules shared by existing SENKA systems."""
from __future__ import annotations
import hashlib, random

ROLE_RULES = {
 "vanguard":{"hp":1.12,"damage":0.94,"guard":1.18},
 "striker":{"hp":0.96,"damage":1.08,"guard":0.94},
 "support":{"hp":1.02,"damage":0.94,"guard":1.04},
 "controller":{"hp":1.00,"damage":1.00,"guard":1.00},
}
ROLE_ALIASES={"tank":"vanguard","dps":"striker","healer":"support","cc":"controller"}
MAX_PARTY_SIZE=5
DIFFICULTY_PRESSURE={"normal":1.0,"hard":1.025,"nightmare":1.05,"abyss":1.075}
AFFIX_PRESSURE={"volatile":0.025,"reinforced":0.035,"unstable":0.02,"corrupted":0.04,"frozen":0.015,"hungry":0.03}

def _clamp(v,lo,hi): return max(lo,min(hi,float(v)))
def stable_seed(*parts):
 raw="|".join(str(x) for x in parts).encode()
 return int.from_bytes(hashlib.sha256(raw).digest()[:8],"big")
def normalize_role(role):
 role=str(role or "").strip().lower(); role=ROLE_ALIASES.get(role,role)
 return role if role in ROLE_RULES else None
def party_composition(members):
 roles=[normalize_role(m.get("role")) for m in (members or [])]
 roles=[r for r in roles if r]
 counts={r:roles.count(r) for r in ROLE_RULES}
 unique=sum(bool(n) for n in counts.values())
 synergy=1.0+min(0.08,max(0,unique-1)*0.02)
 if counts["vanguard"] and counts["support"]: synergy+=0.02
 return {"size":min(MAX_PARTY_SIZE,len(members or [])),"roles":counts,"synergy":round(min(1.12,synergy),4)}
def role_modifiers(role):
 key=normalize_role(role)
 return dict(ROLE_RULES[key]) if key else dict(ROLE_RULES["controller"])
def dungeon_profile(dungeon,seed=None):
 d=dungeon or {}; stage=max(1,int(d.get("stage",1))); total=max(stage,int(d.get("total",stage)))
 diff=str(d.get("diff","normal")); pressure=DIFFICULTY_PRESSURE.get(diff,1.0)
 affix=str(d.get("rift_affix") or ""); pressure+=AFFIX_PRESSURE.get(affix,0.0)
 elite=bool(d.get("elite")); pressure+=0.025 if elite else 0
 if stage==total: pressure+=0.025
 actual_seed=seed if seed is not None else stable_seed(d.get("id","unknown"),stage,total,diff,elite,affix)
 objective="boss" if stage==total else random.Random(actual_seed).choice(("purge","survive","seal","hunt_elite"))
 return {"version":1,"stage":stage,"total":total,"objective":objective,"phase_count":3 if stage==total else 2,
         "enemy_mult":round(_clamp(pressure,1.0,1.18),4),"elite":elite,"affix":affix or None,"seed":int(actual_seed)}
def boss_phase(hp_share,phase_count=3):
 hp=_clamp(hp_share,0,1); count=max(1,min(3,int(phase_count)))
 if count==1:return 1
 if count==2:return 1 if hp>0.5 else 2
 return 1 if hp>0.66 else 2 if hp>0.33 else 3
def contribution_score(stats):
 s=stats or {}
 return round(max(0,float(s.get("damage",0)))+max(0,float(s.get("healing",0)))*.75+
              max(0,float(s.get("mitigation",0)))*.65+max(0,float(s.get("control",0)))*.55+
              max(0,float(s.get("objectives",0)))*1.5,4)
def contribution_share(all_stats,uid):
 scores={str(k):contribution_score(v) for k,v in (all_stats or {}).items()}; total=sum(scores.values())
 return round(scores.get(str(uid),0)/total,6) if total>0 else 0.0
def reward_multiplier(share,clear=True):
 if not clear:return 0.0
 return round(_clamp(.75+_clamp(share,0,1)*.5,.75,1.25),4)
def exploration_pressure(threat,stability,region_mastery=0):
 t=_clamp(threat,0,100); s=_clamp(stability,0,100); m=_clamp(region_mastery,0,100)
 return {"risk_mult":round(_clamp(.85+t/250-s/500-m/1000,.65,1.25),4),
         "discovery_chance":round(_clamp(.08+s/1000+m/500-t/2000,.04,.22),4)}
def equipment_synergy(tags):
 tags={str(x).strip().lower() for x in (tags or []) if x}
 rules={"reishi_conductor":{"reishi","kido"},"blade_dancer":{"zanpakuto","speed"},
        "iron_wall":{"armor","guard"},"hollow_hunter":{"hollow","pierce"}}
 active=[name for name,required in rules.items() if required.issubset(tags)]
 return {"active":active,"count":len(active),"bonus":round(min(.06,len(active)*.02),4)}
def market_pressure(supply,demand):
 ratio=(max(0,float(demand))+1)/(max(0,float(supply))+1)
 return round(_clamp(1+(ratio-1)*.12,.85,1.15),4)
def guild_project_progress(contributions):
 clean={str(k):max(0,int(v)) for k,v in (contributions or {}).items()}; total=sum(clean.values())
 ranked=sorted(clean.items(),key=lambda x:(-x[1],x[0]))
 return {"total":total,"contributors":sum(v>0 for v in clean.values()),"top":ranked[:5],"progress":min(1.0,total/10000.0)}
