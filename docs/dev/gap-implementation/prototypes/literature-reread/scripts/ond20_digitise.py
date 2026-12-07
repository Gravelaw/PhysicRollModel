"""Digitise Fig. 7 (and, as a cross-check, Fig. 3) of L2-OND20 from the embedded raster images.

usage: python3 -I ond20_digitise.py <fig7.png> <fig3.png> <out_dir>
The images are the figures as embedded in the PDF (pdfimages -png), native pixels, no resampling.
"""
import csv
import math
import sys
from PIL import Image
import numpy as np

fig7, fig3, out = sys.argv[1:4]


def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(float)


def line_centres(profile, thresh):
    """Sub-pixel centres of runs where profile > thresh (weighted by profile)."""
    res, i, n = [], 0, len(profile)
    while i < n:
        if profile[i] > thresh:
            j = i
            while j + 1 < n and profile[j + 1] > thresh:
                j += 1
            w = profile[i:j + 1]
            res.append(float((np.arange(i, j + 1) * w).sum() / w.sum()))
            i = j + 1
        else:
            i += 1
    return res


def linfit(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    A = np.vstack([np.ones_like(x), x]).T
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    res = y - A @ coef
    return float(coef[0]), float(coef[1]), res


def axes(a, xvals, yvals, label):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    gray = (abs(r - g) < 8) & (abs(g - b) < 8) & (r > 140) & (r < 240)
    darkness = np.where(gray, 255 - r, 0.0)
    cnt_c, cnt_r = gray.sum(axis=0), gray.sum(axis=1)
    cols = line_centres(np.where(cnt_c > 0.5 * a.shape[0], darkness.sum(axis=0), 0.0), 0.0)
    rows = line_centres(np.where(cnt_r > 0.5 * a.shape[1], darkness.sum(axis=1), 0.0), 0.0)
    print(f'{label}: grid columns (px) {[round(c, 2) for c in cols]}')
    print(f'{label}: grid rows (px) {[round(c, 2) for c in rows]}')
    cols, rows = cols[-len(xvals):], rows[-len(yvals):]
    ax0, ax1, rx = linfit(cols, xvals)       # value = ax0 + ax1 * px
    ay0, ay1, ry = linfit(rows, yvals)
    print(f'{label}: x = {ax0:.5f} + {ax1:.6f} * col  ({1 / ax1:.2f} px per MPa; tick residual rms {np.sqrt((rx ** 2).mean()):.4f} MPa = {np.sqrt((rx ** 2).mean()) / ax1:.2f} px)')
    print(f'{label}: y = {ay0:.3f} + {ay1:.5f} * row  ({abs(ay1):.3f} MPa per px; tick residual rms {np.sqrt((ry ** 2).mean()):.2f} MPa = {np.sqrt((ry ** 2).mean()) / abs(ay1):.2f} px)')
    return (ax0, ax1), (ay0, ay1)


def band_trace(mask, weight, x_lo, x_hi, y_lo, y_hi):
    """Per pixel column: weighted centroid row, top row, bottom row of a marker band."""
    out_ = []
    for c in range(x_lo, x_hi):
        m = mask[y_lo:y_hi, c]
        if m.sum() < 2:
            continue
        rows = np.nonzero(m)[0] + y_lo
        w = weight[rows, c]
        out_.append((c, float((rows * w).sum() / w.sum()), int(rows.min()), int(rows.max())))
    return out_


def components(mask):
    """4-connected components; returns list of pixel index arrays."""
    h, w = mask.shape
    seen = np.zeros_like(mask, bool)
    comps = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        stack, pix = [(y, x)], []
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop()
            pix.append((cy, cx))
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1), (cy + 1, cx + 1), (cy - 1, cx - 1), (cy + 1, cx - 1), (cy - 1, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        comps.append(np.array(pix))
    return comps


# ---------------------------------------------------------------- Fig. 7
a = load(fig7)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
(ax0, ax1), (ay0, ay1) = axes(a, list(range(0, 9)), list(range(2000, -1, -200)), 'Fig.7')
X = lambda c: ax0 + ax1 * c
Y = lambda rr: ay0 + ay1 * rr
PLOT_TOP = 200          # below the legend block
green = (g > r + 25) & (g > b + 25)
gw = np.clip((255 - r) / 255, 0.01, 1)
red = (r > g + 40) & (r > b + 40)
blue = (b > r + 40) & (b > g + 25)
dark = (r < 110) & (g < 110) & (b < 110)

tr = band_trace(green, gw, 100, 990, PLOT_TOP, 466)
cols = np.array([t[0] for t in tr]); cen = np.array([t[1] for t in tr])
top = np.array([t[2] for t in tr]); bot = np.array([t[3] for t in tr])
height = bot - top + 1
print(f'Fig.7 green band: columns {cols.min()}..{cols.max()} ({X(cols.min()):.3f}..{X(cols.max()):.3f} MPa), band height median {np.median(height):.0f} px, min {height.min()}, max {height.max()}')
half = np.median(height) / 2
# the first and last marker centres sit half a marker inside the band ends
p_first, p_last = X(cols.min() + half), X(cols.max() - half)
print(f'  marker half-size about {half:.1f} px = {half * ax1:.3f} MPa in x, {half * abs(ay1):.1f} MPa in y; first/last marker centre about {p_first:.3f} / {p_last:.3f} MPa')
mid = (top + bot) / 2.0
print(f'  centroid minus envelope midline: mean {np.mean(cen - mid):+.2f} px, rms {np.sqrt(np.mean((cen - mid) ** 2)):.2f} px')
# marker count from the scallops of the upper edge (sub-pixel edge from the red channel)
edge = []
for c in cols:
    col = r[PLOT_TOP:466, c]
    k = np.nonzero(col < 128)[0]
    k0 = k[0]
    frac = (col[k0 - 1] - 128) / max(col[k0 - 1] - col[k0], 1e-9) if k0 > 0 else 0
    edge.append(PLOT_TOP + k0 - 1 + frac)
edge = np.array(edge)
det = edge - np.convolve(edge, np.ones(9) / 9, mode='same')
peaks = [i for i in range(2, len(det) - 2) if det[i] < det[i - 1] and det[i] <= det[i + 1] and det[i] < -0.15]
if len(peaks) > 3:
    sp = np.diff(cols[peaks])
    print(f'  scallop peaks on the upper edge: {len(peaks)}; spacing median {np.median(sp):.1f} px = {np.median(sp) * ax1:.3f} MPa (individual markers overlap; count is approximate)')

# resample the band centre line at a fixed pressure step
P_all, E_all = X(cols), Y(cen)
step = 0.05
grid = np.arange(math.ceil(p_first / step) * step, p_last + 1e-9, step)
load_pts = []
for pg in grid:
    sel = abs(P_all - pg) <= step / 2
    if sel.sum() >= 3:
        load_pts.append((float(pg), float(E_all[sel].mean()), float(Y(top[sel].mean())), float(Y(bot[sel].mean()))))
P = np.array([p[0] for p in load_pts]); E = np.array([p[1] for p in load_pts])


def pfeiffer(P, E, label):
    a0, k2, res = linfit(P, E)
    k1 = a0 / k2
    rms = float(np.sqrt((res ** 2).mean()))
    print(f'{label}: E_r = {a0:.2f} + {k2:.2f} P (MPa)  ->  K2 = {k2:.2f}, K1 = {k1:.4f} MPa = {k1 * 1e6:.0f} Pa; n = {len(P)}, P {P.min():.2f}..{P.max():.2f} MPa; residual rms {rms:.2f} MPa, max |res| {abs(res).max():.2f} MPa, rms relative {float(np.sqrt(((res / E) ** 2).mean())) * 100:.2f} %')
    print(f'      max relative residual {abs(res / E).max() * 100:.1f} % at P = {P[int(np.argmax(abs(res / E)))]:.2f} MPa')
    # relative least squares (each point weighted 1/E)
    A = np.vstack([1 / E, P / E]).T
    c, *_ = np.linalg.lstsq(A, np.ones_like(E), rcond=None)
    rr = (c[0] + c[1] * P - E)
    print(f'      relative fit: E_r = {c[0]:.2f} + {c[1]:.2f} P -> K2 = {c[1]:.2f}, K1 = {c[0] / c[1]:.4f} MPa; rms {np.sqrt((rr ** 2).mean()):.2f} MPa, relative rms {np.sqrt(((rr / E) ** 2).mean()) * 100:.2f} %, max relative {abs(rr / E).max() * 100:.1f} %')
    return a0, k2, res


a0, k2, res = pfeiffer(P, E, 'Fig.7 loading 5.72 mm, all points')
for lo_ in (0.5, 1.0):
    s_ = P >= lo_ - 1e-9
    pfeiffer(P[s_], E[s_], f'Fig.7 loading 5.72 mm, P >= {lo_}')
print('   loading points:', [(round(float(p), 2), round(float(e), 1)) for p, e in zip(P, E)][::4])
for lo, hi in ((0.35, 1.5), (1.5, 3.0), (3.0, 3.9)):
    s = (P >= lo) & (P < hi)
    print(f'   residual mean in {lo}..{hi} MPa: {res[s].mean():+.2f} MPa (n {s.sum()})')
# quadratic term as a curvature check
A = np.vstack([np.ones_like(P), P, P ** 2]).T
cq, *_ = np.linalg.lstsq(A, E, rcond=None)
rq = E - A @ cq
print(f'   quadratic check: E = {cq[0]:.2f} + {cq[1]:.2f} P + {cq[2]:.3f} P^2, rms {np.sqrt((rq ** 2).mean()):.2f} MPa')
eye = 35 + 75 * P
print(f'   by-eye line 35 + 75 P against the points: mean {np.mean(eye - E):+.2f} MPa, rms {np.sqrt(np.mean((eye - E) ** 2)):.2f} MPa, max |diff| {abs(eye - E).max():.2f} MPa; relative rms {np.sqrt(np.mean(((eye - E) / E) ** 2)) * 100:.1f} %')
for pv in (0.4, 1.0, 2.0, 3.0, 3.8):
    i = int(np.argmin(abs(P - pv)))
    print(f'   at {P[i]:.2f} MPa: digitised {E[i]:.1f}, fit {a0 + k2 * P[i]:.1f}, by-eye line {35 + 75 * P[i]:.1f} MPa')

# dashed black line (54.2 mm stack, video extensometer): one point per dash
dmask = dark.copy(); dmask[:PLOT_TOP, :] = False; dmask[464:, :] = False; dmask[:, :101] = False; dmask[:, 990:] = False
dash_pts = []
for comp in components(dmask):
    if len(comp) < 6:
        continue
    ys, xs = comp[:, 0], comp[:, 1]
    # is green directly above this dash (dash partly hidden under the green markers)?
    touch = bool(green[max(ys.min() - 2, 0):ys.min() + 1, xs.min():xs.max() + 1].any())
    hidden = touch and (len(comp) < 0.8 * 27)      # 27 px = median area of a free dash (printed below)
    dash_pts.append((float(X(xs.mean())), float(Y(ys.mean())), len(comp), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1), hidden))
dash_pts.sort()
print(f'Fig.7 dashed line: {len(dash_pts)} dashes, P {dash_pts[0][0]:.2f}..{dash_pts[-1][0]:.2f} MPa; partly hidden under green: {sum(d[5] for d in dash_pts)}')
print('  free dash area median', np.median([d[2] for d in dash_pts if d[0] > 4.0]), 'px; areas of dashes below 4 MPa:', [(round(d[0], 2), d[2], d[5]) for d in dash_pts if d[0] < 4.0])
dthick = np.median([d[4] for d in dash_pts])
print(f'  dash thickness about {dthick:.0f} px = {dthick * abs(ay1):.0f} MPa')
clear = [(d[0], d[1]) for d in dash_pts if not d[5]]
Pd = np.array([c[0] for c in clear]); Ed = np.array([c[1] for c in clear])
for lo, hi in ((Pd.min(), 3.85), (Pd.min(), 5.5), (Pd.min(), 7.0), (3.8, 7.0), (Pd.min(), 8.1)):
    s = (Pd >= lo) & (Pd <= hi)
    if s.sum() >= 3:
        pfeiffer(Pd[s], Ed[s], f'Fig.7 dashed (54 mm), clear dashes {lo:.2f}..{hi:.2f} MPa')
s = (Pd <= 3.85)
if s.sum():
    d = Ed[s] - (a0 + k2 * Pd[s])
    print(f'  dashed minus the 5.72 mm loading fit below 3.85 MPa (clear dashes only, n {s.sum()}): mean {d.mean():+.1f} MPa, range {d.min():+.1f}..{d.max():+.1f}')
hid = [(d[0], d[1]) for d in dash_pts if d[5]]
if hid:
    d = np.array([h[1] - (a0 + k2 * h[0]) for h in hid])
    print(f'  partly hidden dashes (visible part only, biased low): n {len(hid)}, P {hid[0][0]:.2f}..{hid[-1][0]:.2f}, minus fit mean {d.mean():+.1f} MPa')
s = Pd > 3.85
d = Ed[s] - (a0 + k2 * Pd[s])
for pv in (4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0):
    i = int(np.argmin(abs(Pd - pv)))
    print(f'   dashed at {Pd[i]:.2f} MPa: {Ed[i]:.0f} MPa; extrapolated 5.72 mm fit {a0 + k2 * Pd[i]:.0f} MPa ({(Ed[i] / (a0 + k2 * Pd[i]) - 1) * 100:+.0f} %)')

# unloading (red squares): band trace up to where it stays a band, then components
rt = band_trace(red, np.clip((255 - g) / 255, 0.01, 1), 100, 990, 20, 466)
rc = np.array([t[0] for t in rt]); rcen = np.array([t[1] for t in rt])
Pu, Eu = X(rc), Y(rcen)
for pv in (0.5, 1.0, 1.5, 2.0, 2.5, 2.9):
    i = int(np.argmin(abs(Pu - pv)))
    el = a0 + k2 * Pu[i]
    print(f'   unloading at {Pu[i]:.2f} MPa: {Eu[i]:.0f} MPa; loading fit {el:.0f} MPa; ratio {Eu[i] / el:.2f}')

# indentation (blue triangles): bounding-box centres
bm = blue.copy(); bm[:PLOT_TOP - 60, 450:] = False
tri = []
for comp in components(bm):
    if len(comp) < 15:
        continue
    ys, xs = comp[:, 0], comp[:, 1]
    tri.append((float(X((xs.min() + xs.max()) / 2)), float(Y((ys.min() + ys.max()) / 2))))
tri.sort()
print('Fig.7 indentation points (bounding-box centres):', [(round(p, 2), round(e)) for p, e in tri])

with open(out + '/ond20_fig7_digitised.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['series', 'pressure_mpa', 'radial_modulus_mpa', 'band_upper_mpa', 'band_lower_mpa', 'note'])
    for p_, e_, hi_, lo_ in load_pts:
        w.writerow(['loading_5.72mm_dic', f'{p_:.3f}', f'{e_:.1f}', f'{hi_:.1f}', f'{lo_:.1f}', 'centre line of the marker band, mean over a 0.05 MPa bin'])
    for d in dash_pts:
        w.writerow(['extensometer_54.2mm', f'{d[0]:.3f}', f'{d[1]:.1f}', '', '', 'dash centroid' + ('; partly hidden under the green markers, biased low' if d[5] else '')])
    for pv in np.arange(0.2, 2.91, 0.1):
        s = abs(Pu - pv) <= 0.05
        if s.sum() >= 3:
            w.writerow(['unloading_5.72mm_dic', f'{pv:.3f}', f'{Eu[s].mean():.1f}', '', '', 'centroid of the red marker band, mean over a 0.1 MPa bin; markers scatter above 2 MPa'])
    for p_, e_ in tri:
        w.writerow(['indentation_5.72mm', f'{p_:.3f}', f'{e_:.1f}', '', '', 'bounding-box centre of the triangle'])

# ---------------------------------------------------------------- Fig. 3 cross-check (5.72 mm, loading, red circles)
a3 = load(fig3)
r3, g3, b3 = a3[..., 0], a3[..., 1], a3[..., 2]
(bx0, bx1), (by0, by1) = axes(a3, [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0], [2500, 2000, 1500, 1000, 500, 0], 'Fig.3')
red3 = (r3 > g3 + 40) & (r3 > b3 + 40)
red3[:140, :130] = False       # legend
pts3 = []
for comp in components(red3):
    if len(comp) < 8:
        continue
    ys, xs = comp[:, 0], comp[:, 1]
    pts3.append((bx0 + bx1 * xs.mean(), by0 + by1 * ys.mean(), len(comp)))
pts3.sort()
P3 = np.array([p[0] for p in pts3]); E3 = np.array([p[1] for p in pts3])
print(f'Fig.3: {len(pts3)} red components (touching markers merge), component size median {np.median([p[2] for p in pts3]):.0f} px')
pfeiffer(P3, E3, 'Fig.3 loading 5.72 mm (cross-check)')
d = E3 - (a0 + k2 * P3)
print(f'  Fig.3 points minus the Fig.7 fit: mean {d.mean():+.1f} MPa, rms {np.sqrt((d ** 2).mean()):.1f} MPa (one Fig.3 pixel is {abs(by1):.1f} MPa)')
