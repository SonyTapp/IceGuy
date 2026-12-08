"""Cut 4x2 sprite sheets into transparent animation strips for the game.

Usage: python3 tools/cut_sprites.py [scale]
       ONLY=idle,walk python3 tools/cut_sprites.py   (redo just those)
       SET=wanderer python3 tools/cut_sprites.py     (art/wanderer/sheets ->
            wanderer-<sheet name>; gentler cut that keeps his dark grey robes)

Reads  art/iceguy/sheets/*.jpg  (each sheet = 8 frames, 4 across, 2 down,
flat grey background) and writes:
  game/sprites/<name>.webp   one horizontal strip of 8 frames per sheet
  game/sprites/sprites.json  frame size + anchor (feet point) per strip

The grey background is removed by flood-filling from each cell's border
through low-colour (grey) pixels, so pale highlights inside the character
are kept. Each strip uses one crop box and one anchor for all 8 frames,
so the frames line up when played.
"""
import json, os, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
SET = os.environ.get("SET", "iceguy")
SRC = ROOT / f"art/{SET}/sheets"
OUT = ROOT / "game/sprites"
SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else 0.36
COLS, ROWS = 4, 2


def cut_cell(rgb, gentle=False):
    """Return an RGBA cell with the grey background made transparent."""
    a = rgb.astype(np.int16)
    bg = np.median(np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3)]), axis=0)
    chroma = a.max(2) - a.min(2)
    dist = np.abs(a - bg).sum(2)
    # background-like: close to the backdrop, or a neutral grey shadow
    greyish = (dist < 34) | ((chroma < 26) & (a.mean(2) < bg.mean() + 8))
    if gentle:  # dark grey cloth is close to "neutral": only take the backdrop itself
        greyish = dist < 26
    lab, _ = ndimage.label(greyish)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bgmask = np.isin(lab, edge[edge > 0])
    # enclosed pockets of backdrop (between legs, between head spikes):
    # not linked to the border, but still the backdrop's flat grey
    n_all = lab.max()
    if n_all:
        sizes = ndimage.sum(greyish, lab, range(1, n_all + 1))
        pockets = 1 + np.flatnonzero(sizes >= 25)
        bgmask |= np.isin(lab, pockets)
    # grow the cut by 1px so the grey rim around each pocket goes too
    bgmask = ndimage.binary_dilation(bgmask, iterations=1) & (dist < 70)| bgmask
    fg = ~bgmask
    fg = ndimage.binary_opening(fg, iterations=1)
    # drop tiny specks (JPEG noise) but keep floating crystal shards
    lab2, n = ndimage.label(fg)
    if n:
        sizes = ndimage.sum(fg, lab2, range(1, n + 1))
        fg = np.isin(lab2, 1 + np.flatnonzero(sizes >= 60))
    alpha = ndimage.gaussian_filter(fg.astype(np.float32), 0.8)
    alpha = np.clip((alpha - 0.15) / 0.7, 0, 1)
    # Soft glows painted over the backdrop (e.g. beside the head) read as
    # grey smudges once cut out. Greyish, non-white areas touching the
    # outside become see-through in proportion to how close they are to
    # the backdrop, and their colour is un-blended from the grey.
    rgbf = a.astype(np.float32)
    cand = fg & (chroma < 40) & (a.mean(2) < 170)
    labc, nc = ndimage.label(cand)
    if nc:
        outside = ndimage.binary_dilation(~fg, iterations=2)
        touch = np.unique(labc[outside & cand])
        glow = np.isin(labc, touch[touch > 0])
        ga = np.clip((dist - 12) / 55.0, 0, 1)
        alpha = np.where(glow, np.minimum(alpha, ga), alpha)
        k = np.maximum(alpha, 0.2)[..., None]
        un = np.clip(bg + (rgbf - bg) / k, 0, 255)
        rgbf = np.where(glow[..., None], un, rgbf)
    out = np.dstack([rgbf.astype(np.uint8), (alpha * 255).astype(np.uint8)])
    return out, fg


def body_feet(fg):
    """Bottom-centre of the largest blob (the body, not the shards)."""
    lab, n = ndimage.label(fg)
    if not n:
        return None
    sizes = ndimage.sum(fg, lab, range(1, n + 1))
    body = lab == (1 + int(np.argmax(sizes)))
    ys, xs = np.nonzero(body)
    return float(np.median(xs)), float(ys.max())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    meta_path = OUT / "sprites.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    for f in sorted(SRC.glob("*.jpg")):
        if SET == "iceguy":
            name = f.stem.split("-", 1)[1] if "-" in f.stem else f.stem
        else:
            name = f"{SET}-{f.stem}"
        if only and name not in only:
            continue
        sheet = np.asarray(Image.open(f).convert("RGB"))
        H, W = sheet.shape[:2]
        cw, ch = W // COLS, H // ROWS
        cells, feet = [], []
        for r in range(ROWS):
            for c in range(COLS):
                cell, fg = cut_cell(sheet[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw], gentle=SET != "iceguy")
                cells.append(cell)
                feet.append(body_feet(fg))
        # one crop box for all frames
        ys, xs = np.nonzero(np.any([c[..., 3] > 0 for c in cells], axis=0))
        pad = 6
        x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad, cw)
        y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad, ch)
        ok = [p for p in feet if p]
        ax = float(np.median([p[0] for p in ok]))
        ay = float(np.median([p[1] for p in ok]))
        fw, fh = round((x1 - x0) * SCALE), round((y1 - y0) * SCALE)
        strip = Image.new("RGBA", (fw * 8, fh), (0, 0, 0, 0))
        for i, cell in enumerate(cells):
            im = Image.fromarray(cell[y0:y1, x0:x1], "RGBA").convert("RGBa")
            im = im.resize((fw, fh), Image.LANCZOS).convert("RGBA")
            strip.paste(im, (i * fw, 0))
        strip.save(OUT / f"{name}.webp", "WEBP", quality=88, method=6)
        meta[name] = {
            "file": f"{name}.webp", "frames": 8, "w": fw, "h": fh,
            "ax": round((ax - x0) * SCALE, 1), "ay": round((ay - y0) * SCALE, 1),
            "feet": [None if p is None else
                     [round((p[0] - x0) * SCALE, 1), round((p[1] - y0) * SCALE, 1)] for p in feet],
        }
        print(f"{name:20s} {fw}x{fh}  {(OUT / meta[name]['file']).stat().st_size // 1024} KB")
    (OUT / "sprites.json").write_text(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
