# Digitize AG's Tetris top panel → (ET time, SPX price, palette band 0..6) using his white price line as the anchor
from PIL import Image; import numpy as np, pandas as pd
im = np.asarray(Image.open("ag1214/top.png").convert("RGB")).astype(int)      # crop of the top panel
H, W, _ = im.shape
pal = {0: (123, 31, 162), 1: (208, 80, 216), 2: (79, 195, 247), 3: (30, 90, 214), 4: (229, 57, 53), 5: (251, 140, 0), 6: (255, 224, 160)}
P = np.array(list(pal.values())); keys = np.array(list(pal.keys()))
# white price line: brightest pixels per column
line = {}
for x in range(W):
    col = im[:, x]; m = col.min(axis=1) > 215
    ys = np.where(m)[0]
    if 0 < len(ys) < 40: line[x] = np.median(ys)
L = pd.Series(line).sort_index()
print("white line x range", L.index.min(), L.index.max(), "pts", len(L))
L.to_csv("ag1214/top_line.csv")
# band per pixel (nearest palette colour, only saturated block pixels)
rows = []
for x in range(int(L.index.min()), int(L.index.max()) + 1, 3):
    if x not in L.index: continue
    yl = L[x]
    for y in range(0, H, 3):
        c = im[y, x]
        if c.max() < 70: continue                      # gaps / shadows
        dist = ((P - c) ** 2).sum(1); b = keys[dist.argmin()]
        if dist.min() > 9000: continue
        rows.append((x, y, yl, int(b)))
D = pd.DataFrame(rows, columns=["x", "y", "yline", "band"])
D.to_csv("ag1214/top_pixels.csv", index=False)
print(len(D), "classified pixels · band shares", D.band.value_counts(normalize=True).sort_index().round(3).to_dict())
