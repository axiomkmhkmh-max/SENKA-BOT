"""Combo Chain and Guard-Break tuning (Roadmap v2.0 feature 1). Pure data: tune here, nothing else needs to change.

Chain: every landed offensive action that differs from the fighter's previous landed action adds one stack (max `max`).
Each stack raises the fighter's next blows by `bonus[stack]`. A whiff (dodged/missed/absorbed to nothing), or being hit
by a critical blow, breaks the chain. Guard-Break: a heavy strike, or any blow at full chain, shatters a Guard
(the guard no longer halves that blow) and locks the Guard button for `lock_turns` of the victim's own turns.
"""
COMBO = {
    "enabled": True,
    "max": 3,                         # highest chain stack
    "bonus": (0.0, 0.05, 0.10, 0.15),  # damage bonus at stack 0..3 (additive, applied once per blow)
    "duel_bonus_scale": 1.0,          # multiply the bonus in duels (1.0 = same as everywhere)
    "pve_enemy": False,               # False: wild enemies / bosses never chain; players always can
    "boss": False,                    # bosses never chain or get guard-broken lock (they keep their own caps)
    "gb_full_chain": True,            # a blow at full chain breaks a Guard
    "gb_heavy": True,                 # a heavy strike breaks a Guard
    "gb_lock_turns": 1,               # the broken fighter cannot Guard for this many of their own turns
    "gb_re_cost": 0.04,               # share of max Reiatsu the broken fighter loses (the guard's focus shatters)
    "interrupt_on_crit": True,        # a critical blow landed on a chaining fighter ends their chain
    "chain_kinds": ("atk", "hvy", "tech", "abl", "hado"),  # blows that build a chain (never counter/echo/dot/reflect)
    "chain_actions_excluded": ("df", "mvs", "mvn", "mvf", "mvb", "sd", "rt", "ch", "sk", "if", "blv"),
}
