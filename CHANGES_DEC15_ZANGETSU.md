# Dec 15: Zangetsu / Tensa Zangetsu (Ichigo) gets a real kit

Owner report: "the simple powers and the Shikai of Tensa Zangetsu do not work, the abilities of the design text were not put in".

## Cause
Zangetsu was an ordinary blade: one technique (Getsuga, "twin" cut), one second ability (Tensa Focus) and one finisher, all
shared-table values. It had no third / fourth power, no Shikai powers of its own, no Bankai powers and no Horn of Salvation.
The design text of Ichigo (4 normal powers, 4 Shikai powers, 4 Bankai powers, Horn of Salvation form, final attack, passive
per form, limits) existed nowhere in the code.

## Fix (engine_kit.py only)
Zangetsu is now a kit blade, like Ryūjin Jakka and Katen Kyōkotsu. The fighter's buttons follow the phase:

| Phase | Buttons |
|---|---|
| Normal (before Shikai) | Getsuga Tenshō 180%, Flash Step (+25% speed, +15% dodge, 2 turns), Crescent Moon Strike 200% + 20% crit, Spiritual Pressure (+20% attack, foe -15% defence, 2 turns) |
| Shikai (4 actions, 3 turn cooldown) | Getsuga Tenshō 280%, Enhanced Getsuga 330% + ignores 20% defence, High-Speed Combat (+35% speed, +20% attack), Getsuga Counter (-35% damage taken, the next blow is thrown back) |
| Tensa Zangetsu (3 actions, once per fight) | True Getsuga Tenshō 420% + ignores 25% defence, Getsuga Jūjishō 480%, Hollow-Shinigami Power (+35% attack, +25% speed), Zangetsu Overdrive 450% + 30% crit, **Horn of Salvation** (opens the form), True Zangetsu: Final Getsuga |
| Horn of Salvation (2 actions, only inside the Bankai) | Gran Rey Getsuga Tenshō 550%, Cero Getsuga 500% + ignores 30% defence, Hollow Instinct (+45% speed, +35% attack), Horn of Salvation Strike 600% + 35% crit, True Zangetsu: Final Getsuga |

* Final Getsuga: 650%, ignores 40% defence, foe attack -30% for 2 turns, once per fight (works in the Bankai and in the Horn form).
* Passive "The Power of All" (replaces itself per form, never stacks): normal +10% attack / +10% speed, Shikai +15% / +15%,
  Bankai +25% / +25% / -15% damage taken, Horn +35% / +30% / -20% damage taken.
* No post-Bankai seal for Ichigo (the Bankai is once per fight anyway); the other kit blades keep their 3 turn seal.
* The panel (Zanpakutō menu) lists all four phases with numbers.

## Knobs (top of engine_kit.py)
`ZG_POWER` (1.2: every Zangetsu blow is 20% above the plain design-text percentage, because the owner asked for a strong Tensa
Zangetsu; set 1.0 for the plain numbers), `ZG_BANKAI_TURNS`, `ZG_HORN_TURNS`, `ZG_PASSIVE`.

## Known approximations
* Getsuga Counter returns a share (70%) of the damage actually taken, not a separate 200% wave.
* Horn of Salvation opening is itself a 300% strike, so opening the form is not a wasted action.

## Tests
`test_zangetsu_kit.py` (new). `test_kit_blades.py` already loops over `K.BLADES`, so its render test now covers Zangetsu too.
