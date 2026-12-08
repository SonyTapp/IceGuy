# IceGuy

A 2D platformer starring IceGuy, a small crystal-ice hero.

## Play
`game/index.html` is the playable prototype: a title screen, then one level in a 2.5D frozen valley
(aurora sky, layered parallax ridges, trees, a perspective ice floor, floating and moving ice platforms).
The **Lantern Keeper** (the wanderer) waits near the start: walk up and press Hit to talk; he heals you
when the chat ends. There are 8 frost crystals to smash, a checkpoint before the arena, the **Crystal Guardian** mini boss, and a glowing goal crystal behind a crystal
wall that only opens once the boss is beaten. IceGuy has 5 health crystals.

Add `#boss` to the page address to start right before the boss arena (handy for testing).

### Crystal Guardian (mini boss, 44 HP)
Wakes when you get close. Picks from: **heavy slam** (ground shockwave: jump over it), **swipe** (close range),
**charge** (rushes across the arena, then is dizzy: hits do double damage), **shard shot** (3 shards aimed at you).
Each attack is telegraphed (a "!", a glowing slam ring, a charge arrow, a glint before shots). At half health he
enrages: faster, and fires 5 shards.
Touching him hurts. Damage dealt: punch 2, second punch 2, kick 4, air strike 2, ice blast 3, dive strike 4.

| Action | Touch button | Keyboard |
|---|---|---|
| Move (hold to run) | ◀ ▶ | Arrows / A D |
| Jump (press again in the air = double jump) | Jump | Space / W / Up |
| Punch combo (press up to 3 times) | Hit | J / X |
| Air strike | Hit while in the air | J |
| Dive strike | ▼ + Hit while in the air | Down + J |
| Ice blast | Ice | K / C |
| Dash (once per jump in the air) | Dash | L / Shift |
| Crouch / crawl, drop through a platform | ▼ (+ Jump) | Down (+ Space) |

To run it locally: `cd game && python3 -m http.server` then open http://localhost:8000.

## Folders
- `art/iceguy/sheets/` – IceGuy's original sprite sheets (8 frames each, 4 across × 2 down), named by checklist number.
- `art/boss/crystal-guardian.png` – the mini boss sheet (labelled panels). Cut with `tools/cut_boss.py`
  (panel boxes are listed at the top of that file).
- `art/wanderer/sheets/` – the hooded lantern wanderer (side character), 7 sheets; idle, glance and lantern-flare are used in the game.
- `game/` – the game page. `game/sprites/` holds the cut-out animation strips (transparent WebP) and `sprites.json`.
- `tools/cut_sprites.py` – turns the sheets into the strips. Rerun after adding or changing a sheet:
  `python3 tools/cut_sprites.py` (needs Pillow, numpy, scipy). `ONLY=idle,walk python3 tools/cut_sprites.py` redoes a few.

## Animation checklist (IceGuy)
| # | Sheet | # | Sheet |
|---|---|---|---|
| 1 | 01-idle | 20 | 20-combo-punch-2 |
| 2 | 02-idle-ready | 21 | 21-combo-kick-3 |
| 3 | 03-back-view | 22a | 22a-finisher-in |
| 4 | 04-walk | 22b | 22b-finisher-out |
| 5 | 05-run | 23 | 23-door-turn |
| 6 | 06-face-front | 24 | 24-boss-turn |
| 7 | 07-jump | 25 | 25-crouch-crawl |
| 8 | 08-fall-land | 26a | 26a-double-jump |
| 9 | 09-punch | 26b | 26b-air-flip |
| 10 | 10-ice-blast | 26c | 26c-air-strike (alt: 26c-alt-flip-slash) |
| 11 | 11-hurt | 27 | 27-victory |
| 12 | 12-defeat | x1 | x1-dive-strike |
| 13 | 13-dash-start | x2 | x2-uppercut |
| 14 | 14-dash-end | x3 | x3-getup |
| 15 | 15-ledge-grab | x4 | x4-interact |
| 16 | 16-ledge-climb | x5 | x5-spawn |
| 17 | 17-wall-slide | | |
| 18 | 18-wall-jump | | |
| 19 | 19-heal | | |

Names for 1–12 are best guesses from the art. Used in the game so far: idle, walk, run, jump, fall-land,
double-jump, punch, combo-punch-2, combo-kick-3, ice-blast, dash-start, crouch-crawl, air-strike,
dive-strike, victory, spawn, hurt, defeat.
