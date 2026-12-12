"""Estimate of how the footprint's shape changes the heat between two neighbouring npn13G2 (DETAILS.md table).

A silicon half-space with heat sources on its surface (no heat through the surface itself): the temperature rise of the receiver per watt
in the source is < 1/|r - r'| > / (2 pi k), averaged over the source area (uniform power density) and over the
receiver area (the temperature the coarse model reads). The real heat bars are compared with footprint shapes: the
bars' box grown to at least 5 or 10 um, the TRANS (26/0) rectangle and the device outline (margins around the bars
measured on the PDK pcell). The geometries are those of an LO core and a 180 GHz PA (see DETAILS.md).

Run:  python halfspace_estimate.py     (numpy only, about a minute)
"""
import numpy as np

K = 83.0          # W/(m K), silicon at 300 K (stackup)
PITCH, BAR_W, BAR_L = 1.85, 0.17, 1.0      # npn13G2 heat bars, um
TRANS_MARGIN = (2.365, 2.365, 1.93, 2.38)  # TRANS 26/0 around the bars: left, right, bottom, top, um
OUTLINE_MARGIN = (3.265, 3.265, 3.05, 3.06)


def bars(nx, cx=0.0, cy=0.0, vertical=False):
    xs = cx + (np.arange(nx) - (nx - 1) / 2) * PITCH
    rects = [(x - BAR_W / 2, cy - BAR_L / 2, x + BAR_W / 2, cy + BAR_L / 2) for x in xs]
    if vertical:
        rects = [(cx + (r[1] - cy), cy + (r[0] - cx), cx + (r[3] - cy), cy + (r[2] - cx)) for r in rects]
    return rects


def bbox(rects):
    return (min(r[0] for r in rects), min(r[1] for r in rects), max(r[2] for r in rects), max(r[3] for r in rects))


def shape(rule, nx, cx=0.0, cy=0.0, vertical=False):
    b = bars(nx, cx, cy, vertical)
    if rule == "bars":
        return b
    x1, y1, x2, y2 = bbox(b)
    if rule.startswith("fp"):
        L = float(rule[2:])
        w, h = max(x2 - x1, L), max(y2 - y1, L)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        return [(mx - w / 2, my - h / 2, mx + w / 2, my + h / 2)]
    l, r, d, u = TRANS_MARGIN if rule == "TRANS" else OUTLINE_MARGIN
    if vertical:
        l, r, d, u = d, u, l, r
    return [(x1 - l, y1 - d, x2 + r, y2 + u)]


def points(rects, step):
    """Midpoints and areas of a grid over the rectangles."""
    pts, wts = [], []
    for x1, y1, x2, y2 in rects:
        nx, ny = max(2, int(np.ceil((x2 - x1) / step))), max(2, int(np.ceil((y2 - y1) / step)))
        xs = x1 + (np.arange(nx) + 0.5) * (x2 - x1) / nx
        ys = y1 + (np.arange(ny) + 0.5) * (y2 - y1) / ny
        X, Y = np.meshgrid(xs, ys)
        pts.append(np.column_stack([X.ravel(), Y.ravel()]))
        wts.append(np.full(X.size, (x2 - x1) * (y2 - y1) / X.size))
    p, w = np.vstack(pts), np.concatenate(wts)
    return p, w / w.sum()


def coupling(src, rcv, step=0.12):
    """Temperature rise of the receiver per watt in the source, K/W."""
    ps, ws = points(src, step)
    pr, wr = points(rcv, step)
    total = 0.0
    for i in range(0, len(pr), 2000):
        d = np.linalg.norm(pr[i:i + 2000, None, :] - ps[None, :, :], axis=2)
        total += (wr[i:i + 2000, None] * ws[None, :] / d).sum()
    return total / (2 * np.pi * K * 1e-6)


RULES = ("bars", "fp5", "fp10", "TRANS", "outline")
CASES = [
    # name, (nx, cx, cy, vertical) source, receiver
    ("Nx4 -> Nx1 side by side, 10 um gap, centres 19.5 um apart", (4, 22.83, 0, False), (1, 3.35, 0, False)),
    ("LO core row: Nx1 -> Nx1, 11 um pitch", (1, 11.0, 0, False), (1, 0.0, 0, False)),
    ("LO core row: Nx1 -> Nx1, 22 um (second neighbour)", (1, 22.0, 0, False), (1, 0.0, 0, False)),
    ("LO core: Nx10 -> Nx4 below it, 16 um in y", (10, 42.33, 290, False), (4, 42.77, 306, False)),
    ("LO core: Nx10 -> Nx10, 34 um pitch", (10, 76.33, 290, False), (10, 42.33, 290, False)),
    ("PA pair: Nx10 -> Nx10 end to end, bars 5.6 um apart", (10, 22.45, 0, False), (10, 0.0, 0, False)),
]

if __name__ == "__main__":
    for name, s, r in CASES:
        ref = coupling(shape("bars", *s), shape("bars", *r))
        out = []
        for rule in RULES[1:]:
            try:
                fs, fr = shape(rule, *s), shape(rule, *r)
                a, b = bbox(fs), bbox(fr)
                if min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1]):
                    out.append(f"{rule} overlap")
                    continue
                c = coupling(fs, fr)
                out.append(f"{rule} {100 * (c / ref - 1):+5.1f} %")
            except Exception as e:  # noqa: BLE001
                out.append(f"{rule} error {e}")
        print(f"{name}\n   bars: {ref:7.1f} K/W  |  " + "  |  ".join(out))
