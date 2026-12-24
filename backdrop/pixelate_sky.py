"""Pixel-look sky: shrink the six faces and share one small palette across them.
Usage: pixelate_sky.py SKY_DIR OUT_DIR [SIZE=320] [COLORS=24]
SKY_DIR comes from space3d.py (best made with --hide-sun; put a PixelPlanets Star sprite where the sun is).
A star the shrink would average away stays a bright pixel (a few palette colours are kept for stars, so they stay
white in a sky without its sun), and each face is dithered (Floyd-Steinberg) on its own with the shared palette, so the
sun's glow and the nebulae fade in dots instead of a few flat rings, and no error runs over a face edge."""
import json, os, shutil, sys
import numpy as np
from PIL import Image, ImageFilter

FACES = ["front", "back", "left", "right", "top", "bottom"]
STAR = 70        # keep a point as a star where its block's peak is this much (and 1.6x) brighter than the shrink

def shrink(im, size):
    a = np.asarray(im.resize((size, size), Image.LANCZOS), float)
    m = im.filter(ImageFilter.MaxFilter(3))
    b = np.asarray(m.resize((size, size), Image.BOX), float)
    star = b.max(2) > a.max(2) * 1.6 + STAR
    a[star] = np.maximum(b, np.asarray(m.resize((size, size), Image.NEAREST), float))[star]    # at its peak
    a = a.clip(0, 255).astype(np.uint8)
    return Image.fromarray(a), a[star]

def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    src, out = sys.argv[1], sys.argv[2]
    size = int(sys.argv[3]) if len(sys.argv) > 3 else 320
    colors = int(sys.argv[4]) if len(sys.argv) > 4 else 24
    os.makedirs(out, exist_ok=True)
    faces = [shrink(Image.open(os.path.join(src, f + ".png")).convert("RGB"), size) for f in FACES]
    strip = Image.new("RGB", (size * 6, size))
    for i, (im, _) in enumerate(faces):
        strip.paste(im, (i * size, 0))
    stars = np.concatenate([s for _, s in faces])
    k = min(colors // 6, len(stars))                     # palette colours kept for stars
    pal = strip.quantize(colors - k, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).getpalette()[:3 * (colors - k)]
    if k:
        pal += Image.fromarray(stars.reshape(1, -1, 3)).quantize(k, method=Image.Quantize.MEDIANCUT).getpalette()[:3 * k]
    p = Image.new("P", (1, 1))
    p.putpalette(pal)
    for (im, _), f in zip(faces, FACES):
        im.quantize(palette=p, dither=Image.Dither.FLOYDSTEINBERG).convert("RGB").save(os.path.join(out, f + ".png"))
    p = os.path.join(src, "params.json")
    if os.path.exists(p):
        shutil.copy(p, os.path.join(out, "params.json"))
    print(f"{out}: 6 faces {size}px, {colors} colours")

if __name__ == "__main__":
    main()
