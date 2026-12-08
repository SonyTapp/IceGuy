"""Second pass over IceGuy's strips (run after cut_sprites.py).

Usage: python3 tools/refine_sprites.py

Why: the generated sheets drift between frames (the body shifts a few
pixels, knees bend differently) and the floating crystal shards sit in a
different place in every frame, so loops look jittery.

What it does, for every IceGuy strip in game/sprites/sprites.json:
  1. keeps only the body (largest blob, plus big attached effects such as
     the ice-blast beam); the loose shards are dropped. The game draws its
     own shards that float smoothly around him.
  2. for locomotion loops, lines every frame up with the reference frame:
     sideways by the head (top of the body), up/down by the feet. Offsets
     are baked into the strip, so the game draws all frames from one anchor.
  3. saves the shards from idle frame 0 as shards.webp + positions in
     sprites.json["shards"] (relative to his feet).
Strips already refined are skipped (flag "refined" in sprites.json).
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
SPR = ROOT / "game/sprites"
# alignment per animation: "xy" = head x + feet y, "x" = head x only
ALIGN = {"idle": "xy", "walk": "xy", "run": "x", "crouch-crawl": "x"}
PAD = 24
EIGHT = np.ones((3, 3))


def split_body(a):
    """alpha (HxW uint8) -> (body mask, list of shard boxes)"""
    m = a > 40
    lab, n = ndimage.label(m, structure=EIGHT)
    if not n:
        return m, []
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    big = sizes.max()
    keep = [i + 1 for i, s in enumerate(sizes) if s == big or s > 1500]
    body = np.isin(lab, keep)
    body = ndimage.binary_dilation(body, iterations=2) & (a > 0)
    shards = [ndimage.find_objects((lab == i + 1).astype(int))[0]
              for i, s in enumerate(sizes) if (i + 1) not in keep and s >= 60]
    return body, shards


def head_x_feet_y(body):
    ys, xs = np.nonzero(body)
    top, bot = ys.min(), ys.max()
    head = body.copy()
    head[int(top + (bot - top) * 0.42):] = False
    hy, hx = np.nonzero(head)
    return float(hx.mean()), float(bot)


def main():
    meta = json.loads((SPR / "sprites.json").read_text())
    for name, m in list(meta.items()):
        if name in ("shards",) or not isinstance(m, dict) or m.get("refined"):
            continue
        if name.startswith(("boss-", "wanderer-")) or m.get("frames") != 8:
            continue
        strip = np.asarray(Image.open(SPR / m["file"]).convert("RGBA")).copy()
        w, h = m["w"], m["h"]
        frames, bodies = [], []
        for i in range(8):
            f = strip[:, i * w:(i + 1) * w].copy()
            body, shards = split_body(f[..., 3])
            if name == "idle" and i == 0:
                save_shards(meta, f, shards, m)
            f[..., 3] = np.where(body, f[..., 3], 0)
            frames.append(f)
            bodies.append(body)
        offs = [(0.0, 0.0)] * 8
        mode = ALIGN.get(name)
        if mode:
            hx = [head_x_feet_y(b) for b in bodies]
            ref = frames_ref = 0 if name == "idle" else None
            rx = hx[0][0] if ref == 0 else float(np.median([p[0] for p in hx]))
            ry = hx[0][1] if ref == 0 else float(np.median([p[1] for p in hx]))
            offs = [(rx - p[0], (ry - p[1]) if "y" in mode else 0.0) for p in hx]
        W2, H2 = w + 2 * PAD, h + 2 * PAD
        out = Image.new("RGBA", (W2 * 8, H2), (0, 0, 0, 0))
        for i, f in enumerate(frames):
            im = Image.fromarray(f, "RGBA")
            dx, dy = offs[i]
            out.paste(im, (i * W2 + PAD + int(round(dx)), PAD + int(round(dy))), im)
        out.save(SPR / m["file"], "WEBP", quality=88, method=6)
        m.update(w=W2, h=H2, ax=round(m["ax"] + PAD, 1), ay=round(m["ay"] + PAD, 1), refined=True)
        if mode:
            # the reference frame's feet are the anchor for aligned loops
            ref_feet_y = head_x_feet_y(bodies[0])[1] if name == "idle" else float(np.median([head_x_feet_y(b)[1] for b in bodies]))
            if "y" in mode:
                m["ay"] = round(ref_feet_y + PAD, 1)
        m.pop("feet", None)
        drift = max(abs(o[0]) for o in offs)
        print(f"{name:16s} body-only{'  aligned ' + mode + f' (max shift {drift:.1f}px)' if mode else ''}")
    (SPR / "sprites.json").write_text(json.dumps(meta, indent=1))


def save_shards(meta, f, boxes, m):
    """Pack idle frame 0's loose shards into shards.webp; positions are
    relative to the strip anchor (his feet), in strip pixels."""
    pieces, x = [], 0
    for sl in boxes:
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        crop = f[y0:y1, x0:x1].copy()
        pieces.append((crop, x, (x0 + x1) / 2 - m["ax"], (y0 + y1) / 2 - m["ay"]))
        x += crop.shape[1] + 2
    hmax = max(p[0].shape[0] for p in pieces)
    sheet = Image.new("RGBA", (x, hmax), (0, 0, 0, 0))
    info = []
    for crop, sx, cx, cy in pieces:
        sheet.paste(Image.fromarray(crop, "RGBA"), (sx, 0))
        info.append({"sx": sx, "w": crop.shape[1], "h": crop.shape[0], "cx": round(cx, 1), "cy": round(cy, 1)})
    sheet.save(SPR / "shards.webp", "WEBP", quality=90, method=6)
    meta["shards"] = {"file": "shards.webp", "list": info}
    print(f"shards           {len(info)} saved from idle frame 0")


if __name__ == "__main__":
    main()
