"""Cut the Crystal Guardian boss sheet (labelled panels, uneven spacing)
into animation strips for the game.

Usage: python3 tools/cut_boss.py [--boxes]
  --boxes  also writes scratch/boss-boxes.png showing the panel boxes

Reads  art/boss/crystal-guardian.png
Writes game/sprites/boss-<anim>.webp + entries in game/sprites/sprites.json
       (same format as cut_sprites.py: frames side by side, ax/ay = feet point).

Each panel box starts below its label. Frames inside a panel are found by
splitting on empty columns; the narrowest gaps are merged (or the widest
piece split at its thinnest column) until the panel has its expected
number of pieces.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "art/boss/crystal-guardian.png"
OUT = ROOT / "game/sprites"
SCALE = 2.0  # sheet frames are small (~100px): upscale 2x + sharpen so he can be drawn big

# name: (x0, y0, x1, y1, pieces, keep) - keep = which pieces become frames
PANELS = {
    "idle":   (366, 44, 950, 176, 4, None),
    "alert":  (966, 44, 1408, 176, 4, None),
    "walk":   (14, 262, 612, 356, 6, None),
    "run":    (630, 236, 1150, 356, 5, None),
    "jump":   (1170, 228, 1524, 356, 4, None),
    "land":   (14, 404, 626, 508, 5, None),
    "hurt":   (642, 410, 1080, 508, 4, None),
    "stun":   (1097, 410, 1524, 508, 4, None),
    "slam":   (14, 558, 780, 663, 6, None),
    "swipe":  (797, 558, 1524, 663, 5, None),
    "charge": (14, 712, 524, 818, 4, None),
    "shot":   (541, 712, 843, 830, 4, [0, 1]),
    "shard":  (541, 712, 843, 830, 4, [3]),
    "death":  (14, 868, 800, 990, 5, None),
}


def mask(rgb):
    a = rgb.astype(np.int16)
    chroma = a.max(2) - a.min(2)
    # backdrop + panels + labels are low-colour grey-blue; the boss is
    # saturated blue/violet. Flood from the crop edge through low colour.
    bgish = (chroma < 46) | ((a.mean(2) < 112) & (chroma < 56))
    lab, _ = ndimage.label(bgish)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, edge[edge > 0])
    fg = ndimage.binary_opening(~bg, iterations=1)
    lab2, n = ndimage.label(fg)
    if n:
        sizes = ndimage.sum(fg, lab2, range(1, n + 1))
        fg = np.isin(lab2, 1 + np.flatnonzero(sizes >= 12))
    return fg


def split(fg, pieces):
    cols = fg.any(0)
    runs, x = [], 0
    while x < len(cols):
        if cols[x]:
            s = x
            while x < len(cols) and cols[x]:
                x += 1
            runs.append([s, x])
        x += 1
    runs = [r for r in runs if fg[:, r[0]:r[1]].sum() >= 80]  # ignore specks
    while len(runs) > pieces:
        gaps = [runs[i + 1][0] - runs[i][1] for i in range(len(runs) - 1)]
        i = int(np.argmin(gaps))
        runs[i] = [runs[i][0], runs[i + 1][1]]
        del runs[i + 1]
    # effects (dust, splashes) can join neighbours: split the widest piece
    # at its thinnest column, away from its edges
    counts = fg.sum(0)
    while len(runs) < pieces:
        i = max(range(len(runs)), key=lambda k: runs[k][1] - runs[k][0])
        a, b = runs[i]
        lo, hi = a + (b - a) * 3 // 10, a + (b - a) * 7 // 10
        cut = lo + int(np.argmin(counts[lo:hi]))
        runs[i:i + 1] = [[a, cut], [cut + 1, b]]
    return runs


def main():
    sheet = np.asarray(Image.open(SRC).convert("RGB"))
    meta_path = OUT / "sprites.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    dbg = Image.fromarray(sheet).convert("RGB")
    dr = ImageDraw.Draw(dbg)
    for name, (x0, y0, x1, y1, pieces, keep) in PANELS.items():
        crop = sheet[y0:y1, x0:x1]
        fg = mask(crop)
        runs = split(fg, pieces)
        if len(runs) != pieces:
            print(f"!! {name}: found {len(runs)} pieces, expected {pieces}")
        dr.rectangle([x0, y0, x1, y1], outline=(255, 60, 60))
        idx = keep if keep is not None else range(len(runs))
        frames = []
        for i in idx:
            c0, c1 = runs[i]
            sub = fg[:, c0:c1]
            rows = np.flatnonzero(sub.any(1))
            r0, r1 = rows[0], rows[-1] + 1
            dr.rectangle([x0 + c0, y0 + r0, x0 + c1, y0 + r1], outline=(255, 230, 0))
            lab, n = ndimage.label(sub)
            sizes = ndimage.sum(sub, lab, range(1, n + 1))
            body = lab == 1 + int(np.argmax(sizes))
            by, bx = np.nonzero(body)
            alpha = ndimage.gaussian_filter(sub.astype(np.float32), 0.6)
            alpha = (np.clip((alpha - 0.2) / 0.6, 0, 1) * 255).astype(np.uint8)
            rgba = np.dstack([crop[:, c0:c1], alpha])[r0:r1]
            frames.append((rgba, float(np.median(bx)), float(by.max() - r0)))
        # common cell: line every frame's feet point up
        ax = max(f[1] for f in frames)
        ay = max(f[2] for f in frames)
        right = max(f[0].shape[1] - f[1] for f in frames)
        below = max(f[0].shape[0] - f[2] for f in frames)
        pad = 4
        cw, ch = int(np.ceil(ax + right)) + 2 * pad, int(np.ceil(ay + below)) + 2 * pad
        strip = Image.new("RGBA", (cw * len(frames), ch), (0, 0, 0, 0))
        for i, (rgba, fx, fy) in enumerate(frames):
            im = Image.fromarray(rgba, "RGBA")
            strip.paste(im, (i * cw + pad + int(round(ax - fx)), pad + int(round(ay - fy))), im)
        if SCALE != 1:
            big = strip.convert("RGBa").resize((round(strip.width * SCALE), round(strip.height * SCALE)), Image.LANCZOS).convert("RGBA")
            rgb = big.convert("RGB").filter(ImageFilter.UnsharpMask(radius=2, percent=90, threshold=2))
            rgb.putalpha(big.getchannel("A"))
            strip = rgb
        fname = f"boss-{name}.webp"
        strip.save(OUT / fname, "WEBP", quality=90, method=6)
        meta[f"boss-{name}"] = {"file": fname, "frames": len(frames), "w": round(cw * SCALE), "h": round(ch * SCALE),
                                "ax": round((ax + pad) * SCALE, 1), "ay": round((ay + pad) * SCALE, 1)}
        print(f"boss-{name:8s} {len(frames)} frames {cw}x{ch}")
    meta_path.write_text(json.dumps(meta, indent=1))
    if "--boxes" in sys.argv:
        (ROOT / "scratch").mkdir(exist_ok=True)
        dbg.save(ROOT / "scratch/boss-boxes.png")


if __name__ == "__main__":
    main()
