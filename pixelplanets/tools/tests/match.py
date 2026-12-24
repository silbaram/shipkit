import sys, glob, numpy as np
from PIL import Image
proj = sys.argv[1]; cols, rows = 8, 4
sheet = glob.glob(proj + "/*spritesheet.png")[0]
S = np.asarray(Image.open(sheet).convert("RGBA")).astype(float)
refs = [np.asarray(Image.open(p).convert("RGBA")).astype(float) for p in sorted(glob.glob(proj + "/ref/*.png"))]
px = refs[0].shape[0]; N = len(refs)
out = []
for i in range(cols * rows):
    x, y = i % cols, i // cols
    cell = S[y*px:(y+1)*px, x*px:(x+1)*px]
    if cell.shape[:2] != (px, px): out.append(None); continue
    d = [np.abs(cell - r).mean() for r in refs]
    k = int(np.argmin(d)); out.append((k, round(d[k], 2)))
print("sheet", sheet.split("/")[-1], S.shape)
for y in range(rows):
    print(" ".join(f"{o[0]:3d}" if o else "  -" for o in out[y*cols:(y+1)*cols]))
ks = [o[0] for o in out if o]
steps = np.diff(ks)
print("steps between frames:", sorted(set(steps.tolist())), "max match err", max(o[1] for o in out if o))
