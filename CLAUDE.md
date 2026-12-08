# CLAUDE.md – IceGuy

Read `README.md` first (folders, controls, animation checklist).

- The game is one page, `game/index.html` (canvas + plain JS, no build step), published as a claude.ai artifact
  from files: `index.html`, `sprites/sprites.json` and the `sprites/*.webp` strips it loads plus `shards.webp` (lists `P_SPR`, `B_SPR`, `W_SPR` at the top of the script).
- Sprites: never hand-edit `game/sprites/`; change `tools/cut_sprites.py` or the sheets in `art/`, then rerun the tool.
  Each strip = 8 frames side by side; `ax, ay` in `sprites.json` is the feet point every frame is drawn from.
- Sprite pipeline, in order: `tools/cut_sprites.py` (IceGuy), `SET=wanderer tools/cut_sprites.py`, `tools/cut_boss.py`, then
  `tools/refine_sprites.py`. The refine pass is the anti-jitter step: it keeps only IceGuy's body in every frame, lines frames up
  (head x, feet y) and saves his floating shards once to `shards.webp`; the game draws those shards itself as spring-followers.
- Smoothness rules in the game: fixed 120 Hz update; idle = one still frame + breathing scale + a crossfaded blink;
  walk/run/crawl crossfade between frames; 80 ms crossfade between animations. Keep these when adding moves.
- All IceGuy sheets face right, and so does the boss; the game mirrors them for left.
- The boss sheet is a labelled panel layout, cut by `tools/cut_boss.py` (strips named `boss-*`).
- `#boss` in the URL starts at the boss arena; `window.__iceguy()` returns player/boss state for browser tests.
- Must stay playable on iPhone with the on-screen buttons (test a 390×664 portrait viewport) and with the keyboard.
- The owner's main character is IceGuy; the lantern wanderer (`art/wanderer/`) is a side character.
