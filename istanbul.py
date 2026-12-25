"""TCG Istanbul (F-515), Istif sinifi firkateyn - 1:600 basilabilir maket.
Olculer: tam boy 113.2 m, en 14.4 m, su hatti 105.2 m, su cekimi 4.15 m (STM urun sayfasi).
Oranlar geminin yayinlanmis fotograflarindan goz karari alindi.
u: bastan kica mesafe (mm), y: iskele +, z: su hatti 0. Model X = L/2 - u (burun +X).

Kullanim: python istanbul.py <klasor>
"""
import json, os, struct, sys
import numpy as np
from manifold3d import Manifold, CrossSection, OpType, JoinType
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

L = 188.7
SEAM = 6.1          # govde / ust yapi ayrimi = helikopter guvertesi
TOP = 20.7          # ust yapi yan duvari
ROOF = 26.3         # koprustu tavani
KEEL = -6.9
CL = 0.13           # gecme boslugu (her yanda)
PIN = 4.0           # pim boyu
DEEP = 4.2          # soket derinligi
CH = 0.35           # agiz pahi


# ------------------------------------------------------------ yardimcilar
def X(u):
    return L / 2 - u


def union(ms):
    return Manifold.batch_boolean(list(ms), OpType.Add)


def hull(pts):
    return Manifold.hull_points(np.asarray(pts, float))


def H(*pts):
    """(u, y, z) noktalarinin dis bukey zarfi."""
    return hull([[X(u), y, z] for u, y, z in pts])


def box(u0, u1, y0, y1, z0, z1):
    return H(*[(u, y, z) for u in (u0, u1) for y in (y0, y1) for z in (z0, z1)])


def sym(u0, u1, w0, w1, z0, z1, v0=None, v1=None):
    """y=0'a simetrik kesik prizma: altta [u0,u1] x +-w0, ustte [v0,v1] x +-w1."""
    v0 = u0 if v0 is None else v0
    v1 = u1 if v1 is None else v1
    return H(*[(u, s * w0, z0) for u in (u0, u1) for s in (1, -1)],
             *[(u, s * w1, z1) for u in (v0, v1) for s in (1, -1)])


def cyl(u, y, z0, z1, r0, r1=None, seg=64):
    return Manifold.cylinder(z1 - z0, r0, r0 if r1 is None else r1, seg).translate([X(u), y, z0])


def rod(p, q, r, seg=32):
    """p'den q'ya (u,y,z) yuvarlak cubuk."""
    pts = []
    a, b = np.array([X(p[0]), p[1], p[2]]), np.array([X(q[0]), q[1], q[2]])
    d = (b - a) / np.linalg.norm(b - a)
    n = np.cross(d, [0, 0, 1] if abs(d[2]) < 0.9 else [1, 0, 0]); n /= np.linalg.norm(n)
    m = np.cross(d, n)
    for c in (a, b):
        for t in np.linspace(0, 2 * np.pi, seg, endpoint=False):
            pts.append(c + r * (np.cos(t) * n + np.sin(t) * m))
    return hull(pts)


def dome(u, y, zc, r, zb):
    """Kure anten: altinda 45 derecelik koni ile desteksiz basilir."""
    s = Manifold.sphere(r, 48).translate([X(u), y, zc])
    k = cyl(u, y, zc - r * 1.414, zc - r * 0.707, 0.05, r * 0.707, 48)
    stem = cyl(u, y, zb, zc - r * 0.9, max(0.6, r * 0.4), seg=32)
    return s + k + stem


def merge(m):
    """Hacimsiz kirintilari at."""
    hepsi = m.decompose()
    p = [q for q in hepsi if abs(q.volume()) > 1e-3]
    if len(p) == len(hepsi):
        return m
    return p[0] if len(p) == 1 else union(p)


# ---------------- gecme (pim + soket) ----------------
def trap(u0, u1, w0, w1):
    """Ustten yamuk: bas tarafi w0, kic tarafi w1 yari genislik. Ters takilamaz."""
    p = [[X(u0), -w0], [X(u0), w0], [X(u1), w1], [X(u1), -w1]]
    c = CrossSection([p])
    return c if c.area() > 0 else CrossSection([p[::-1]])


def grow(c, d):
    return c.offset(d, JoinType.Miter, 4.0) if d else c


def slab(c, z):
    return c.extrude(0.01).translate([0, 0, z])


def pin(c, z, h=PIN, d=1):
    """z yuzunden d yonune cikan, ucu pahli pim. Kokunde 0.01 gomulu."""
    a = Manifold.batch_hull([slab(c, z - 0.01 if d > 0 else z), slab(c, z + d * (h - CH) - (0.01 if d < 0 else 0))])
    b = Manifold.batch_hull([slab(c, z + d * (h - CH) - 0.01), slab(grow(c, -CH), z + d * h - 0.01)])
    return a + b


def socket(c, z, depth=DEEP, d=1):
    """z yuzunden d yonune giren, agzi pahli soket (kesilecek hacim)."""
    big = grow(c, CL)
    lo, hi = sorted([z - d * 0.05, z + d * depth])
    body = big.extrude(hi - lo).translate([0, 0, lo])
    mouth = Manifold.batch_hull([slab(grow(big, CH), z - 0.005), slab(big, z + d * CH - 0.005)])
    return body + mouth


KEY = trap(72, 128, 4.0, 2.8)
P_ON = trap(66, 76, 3.5, 2.5)
P_ARKA = trap(136, 146, 3.5, 2.5)
P_DIREK = trap(80, 86.5, 2.6, 1.8)
P_TOP = trap(32.6, 36.8, 1.7, 0.95)
P_STAND = trap(51, 60, 2.2, 1.5)
TOPZ = 15.6         # top tabani (guverte uzerindeki duz kaide)
TOPPIN = 3.0

# ------------------------------------------------------------ egri, yazi, ayrinti yardimcilari
FONT_FILE = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "arialbd.ttf")


def pchip(x, y, xs):
    """Tasma yapmayan kubik ara deger (egri govde kesitleri icin)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    h = np.diff(x)
    d = np.diff(y) / h
    m = np.zeros_like(y)
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    m[0], m[-1] = d[0], d[-1]
    i = np.clip(np.searchsorted(x, xs, side="right") - 1, 0, len(x) - 2)
    t = (xs - x[i]) / h[i]
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * y[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i]
            + (-2 * t ** 3 + 3 * t ** 2) * y[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1])


def samples(knots, step=2.5):
    out = [float(knots[0])]
    for a, b in zip(knots, knots[1:]):
        n = max(1, int(np.ceil((b - a) / step)))
        out += [float(v) for v in np.linspace(a, b, n + 1)[1:]]
    return np.array(out)


def smooth(rows, key, step=2.5):
    """rows: duz sayi satirlari; key sutununa gore sik orneklenmis satirlar."""
    cols = np.array(rows, float).T
    s = samples(cols[key], step)
    return np.array([pchip(cols[key], c, s) for c in cols]).T


def text_cs(text, cap):
    """Arial Bold konturu; x ortalanmis, taban cizgisi y=0, buyuk harf yuksekligi cap."""
    prop = FontProperties(fname=FONT_FILE)
    k = cap / TextPath((0, 0), "H", size=1000, prop=prop).get_extents().height
    polys = [p[:-1] for p in TextPath((0, 0), text, size=1000, prop=prop).to_polygons(closed_only=True)]
    cs = CrossSection()
    for q in polys:                                                     # cift-tek dolgu
        area = np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
        c = CrossSection([q if area > 0 else q[::-1]])
        cs = (cs - c) + (c - cs)
    cs = cs.scale([k, k])
    x0, _, x1, _ = cs.bounds()
    return cs.translate([-(x0 + x1) / 2, 0]), x1 - x0


def side_prism(cs, side):
    """(X, z) duzlemindeki kesiti y boyunca uzat; side +1 iskele, -1 sancak."""
    p = cs.extrude(30).rotate([90, 0, 0]).translate([0, -0.5, 0])
    return p.mirror([0, 1, 0]) if side > 0 else p


def rrect(u0, u1, z0, z1, r=0.8):
    """(X, z) ya da (X, y) duzleminde kosesi yuvarlak dikdortgen."""
    c = CrossSection.square([u1 - u0 - 2 * r, z1 - z0 - 2 * r]).translate([X(u1) + r, z0 + r])
    return c.offset(r, JoinType.Round, 2.0, 24)


def outline(u0, u1, z0, z1, r=0.8, w=0.45):
    c = rrect(u0, u1, z0, z1, r)
    return c - c.offset(-w, JoinType.Round, 2.0, 24)


def relief(solid, side, pr, h=0.45):
    """solid'in side yuzunden h kadar kabaran sekil (pr ile sinirli)."""
    return (solid.translate([0, side * h, 0]) - solid) ^ pr


def engrave(solid, side, pr, d=0.4):
    return pr ^ (solid - solid.translate([0, -side * d, 0]))


def strip(rows, y_out, y_in, z0, z1):
    """rows: (u, yari en, z). Kenar boyunca iki yanda serit/parapet."""
    out = []
    for p, q in zip(rows, rows[1:]):
        for s in (1, -1):
            out.append(H(*[(u, s * max(w - off, 0.0), z + dz) for u, w, z in (p, q)
                           for off in (y_out, y_in) for dz in (z0, z1)]))
    return union(out)


def railing(pts, h=1.5, t=0.5):
    """pts: (u, y, z) dikme ayaklari. Dikme + ust kupeste."""
    out = []
    for u, y, z in pts:
        out.append(box(u - t / 2, u + t / 2, y - t / 2, y + t / 2, z - 0.3, z + h))
    for p, q in zip(pts, pts[1:]):
        out.append(H(*[(u, y + dy, z + h - dz) for u, y, z in (p, q) for dy in (-t / 2, t / 2) for dz in (0, 0.45)]))
    return union(out)


def whip(u, y, z, h=8.0):
    """Kisa kirbac anten: dipte 1.3, ucta 0.95 mm."""
    return cyl(u, y, z - 0.1, z + h, 0.65, 0.48, seg=20)


# ------------------------------------------------------------ govde
# her kesit: (su hattinda u, yari en), (SEAM'de u, yari en)
FR = [((11, 0.05), (6.5, 0.05)), ((20, 3.0), (17, 4.8)), ((38, 7.0), (36, 9.0)), ((57, 10.0), (57, 11.3)),
      ((75, 11.2), (75, 12.0)), ((120, 11.4), (120, 12.0)), ((160, 10.9), (160, 11.7)), ((186, 9.2), (L, 10.6))]
# bas guverte: (SEAM'de u, yari en), (guvertede u, yari en, z)
FC = [((6.5, 0.05), (0.0, 0.3, 16.4)), ((17, 4.8), (13, 5.8, 15.9)), ((36, 9.0), (34, 10.2, 14.9)),
      ((57, 11.3), (57, 11.28, 13.6))]


def loft(secs):
    return union(H(*(a + b)) for a, b in zip(secs, secs[1:]))


# egri kesitler: (su hatti u, yari en, guverte u, yari en)
FRS = smooth([a + b for a, b in FR], 2)


def fc_cols():
    return np.array([(a[0], a[1]) + b for a, b in FC], float).T


def fc_rows(step=2.5):
    """Bas guverte kenari: (u, yari en, z), bastan kica."""
    c = fc_cols()
    return [tuple(float(pchip(c[0], k, v)) for k in c[2:]) for v in samples(c[0], step)]


def deck_z(u):
    r = fc_rows()
    return float(np.interp(u, [p[0] for p in r], [p[2] for p in r]))


def deck_w(u):
    r = fc_rows()
    return float(np.interp(u, [p[0] for p in r], [p[1] for p in r]))


# kirilma hatti (u, z)
KIRIK = [(0, 16.4), (10, 15.4), (24, 13.8), (40, 12.0), (57, 10.0), (75, 8.2), (90, 6.8), (104, SEAM), (189, SEAM)]


def kirik_z(u):
    k = np.array(KIRIK, float).T
    return float(pchip(k[0], k[1], u))


def borda_w(z):
    """Ust yapi yan duzlemi: SEAM'de 12.0, TOP'ta 10.6."""
    return 12.0 - 1.4 * (z - SEAM) / (TOP - SEAM)


def kirik_band(u0, u1, w=0.6):
    us = np.linspace(u0, u1, 40)
    pts = [(X(u), kirik_z(u) - w / 2) for u in us] + [(X(u), kirik_z(u) + w / 2) for u in us[::-1]]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    return CrossSection([pts if area > 0 else pts[::-1]])


def up_hull():
    low = loft([[(p[0], s * p[1], 0) for s in (1, -1)] + [(p[2], s * p[3], SEAM) for s in (1, -1)] for p in FRS])
    c = fc_cols()
    sec = []
    for v in samples(c[0]):
        a, _, b, bd, z = (float(pchip(c[0], k, v)) for k in c)
        bw = float(np.interp(a, FRS[:, 2], FRS[:, 3]))
        kz = max(min(kirik_z(b), z - 0.25), SEAM + 0.3)
        m = a + (b - a) * (kz - SEAM) / (z - SEAM)
        wk = bd + (z - kz) * 1.4 / (TOP - SEAM)
        sec.append([(a, s * bw, SEAM - 0.02) for s in (1, -1)] + [(m, s * wk, kz) for s in (1, -1)] +
                   [(b, s * bd, z) for s in (1, -1)])
    return low + loft(sec)


# su alti: (u, bw, bm, zm, bk, zk)
UW = [(12, 0.05, 0.05, -3.5, 0.05, KEEL), (20, 3.0, 2.0, -3.6, 0.8, KEEL), (38, 7.0, 5.6, -4.2, 2.6, KEEL),
      (57, 10.0, 9.0, -4.8, 5.0, KEEL), (75, 11.2, 10.5, -5.0, 7.5, KEEL), (120, 11.4, 10.7, -5.0, 7.5, KEEL),
      (148, 11.1, 9.9, -4.0, 5.5, -6.0), (170, 10.2, 8.3, -2.2, 4.5, -3.4), (186, 9.2, 7.5, -0.8, 4.5, -1.5)]


def down_hull():
    cols = np.array(UW, float).T
    wl = np.where(cols[0] == 12, -1.0, 0.0)                 # ilk kesitte su hatti 1 mm onde
    rm, rk = cols[2] / cols[1], cols[4] / cols[1]
    secs = []
    for u in samples(cols[0]):
        a = u + float(pchip(cols[0], wl, u))
        bw = float(np.interp(a, FRS[:, 0], FRS[:, 1]))
        zm, zk = float(pchip(cols[0], cols[3], u)), float(pchip(cols[0], cols[5], u))
        bm, bk = bw * float(pchip(cols[0], rm, u)), bw * float(pchip(cols[0], rk, u))
        secs.append([(a, s * bw, 0) for s in (1, -1)] + [(u, s * bm, zm) for s in (1, -1)] +
                    [(u, s * bk, zk) for s in (1, -1)])
    h = loft(secs)
    bulb = H(*[(u, s * y, z) for s in (1, -1) for u, y, z in
               [(4, 0.45, -5.2), (4, 0.5, -6.2), (4.6, 1.0, -4.6), (4.6, 1.0, -6.7), (6.2, 1.4, -5.6), (6.2, 1.3, KEEL),
                (9.2, 0.4, 0), (12, 1.3, -1.5), (17, 1.9, 0), (18, 1.5, KEEL)]])
    # yalpa kanatlari
    fins = union(H(*[(u, s * y, z) for u in (103.0, 108.0) for y, z in
                     ((8.4, -5.9), (9.4, -5.3), (10.2, -6.7), (9.6, -7.0))]) for s in (1, -1))
    return h + bulb + fins


def keel_z(u):
    return float(np.interp(u, [r[0] for r in UW], [r[5] for r in UW]))


# ---------------- ince yuzey ayrintisi ----------------
D_CIZGI = 0.3


def yan_oluk(base, side, u0, u1, z0, z1, r=0.05, d=D_CIZGI):
    return engrave(base, side, side_prism(rrect(u0, u1, z0, z1, r), side), d)


def yuvarlak(base, side, u, z, r=0.6, d=D_CIZGI):
    return engrave(base, side, side_prism(CrossSection.circle(r, 20).translate([X(u), z]), side), d)


def izgara(base, side, u, z, boy, n, d=D_CIZGI):
    return union(yan_oluk(base, side, u, u + boy, z + 0.9 * k, z + 0.9 * k + 0.45, d=d) for k in range(n))


def yan_kutu(base, side, u0, u1, z0, z1):
    return relief(base, side, side_prism(rrect(u0, u1, z0, z1, 0.1), side), 0.45)


def relief45(solid, side, cs, h, n=3):
    """Alt yuzu yaklasik 45 derece pahli kabartma: disa ciktikca alt kenar yukselir."""
    return union(relief(solid, side, side_prism(cs ^ cs.translate([0, h * (k - 1) / n]), side), h * k / n)
                 for k in range(1, n + 1))


def merdiven(base, side, u, z0, z1):
    cs = sum([rrect(u, u + 0.45, z0, z1, 0.05), rrect(u + 1.5, u + 1.95, z0, z1, 0.05)] +
             [rrect(u, u + 1.95, z, z + 0.45, 0.05) for z in np.arange(z0 + 0.5, z1 - 0.4, 1.15)], CrossSection())
    return relief(base, side, side_prism(cs, side), 0.45)


def kapak(u, y, lu, ly, z):
    """Guverte kapagi: kabarik levha, iki mentese, bir kulp cizgisi."""
    p = box(u, u + lu, y - ly / 2, y + ly / 2, z - 0.2, z + 0.45)
    p -= box(u + lu - 0.95, u + lu - 0.5, y - ly / 4, y + ly / 4, z + 0.2, z + 1)
    for d in (-ly / 3, ly / 3):
        p += box(u - 0.45, u + 0.1, y + d - 0.25, y + d + 0.25, z - 0.2, z + 0.45)
    return p


def props():
    """Basit pervane ve dumen: baski yonunde (ters) desteksiz."""
    out = []
    for s in (1, -1):
        y = s * 3.6
        hz = -4.2
        out.append(H(*[(u, y + t, z) for t in (-0.5, 0.5) for u, z in
                       [(172.0, keel_z(172) + 0.4), (176.4, keel_z(176.4) + 0.4), (174.8, hz), (176.4, hz)]]))
        out.append(rod((174.8, y, hz), (177.6, y, hz), 0.75))
        for ang in (-42, 0, 42):
            a = np.radians(ang)
            tip = (y + 1.8 * np.sin(a), hz - 1.8 * np.cos(a))
            w = np.array([np.cos(a), np.sin(a)]) * 0.55
            out.append(H(*[(u, p[0] + k * w[0], p[1] + k * w[1]) for u in (176.6, 177.5)
                           for p, k in (((y, hz), -0.8), ((y, hz), 0.8), (tip, -1), (tip, 1))]))
        out.append(H(*[(u, y + t, z) for t in (-0.5, 0.5) for u, z in
                       [(180.3, keel_z(180) + 0.5), (184.6, keel_z(184.6) + 0.5), (181.4, -6.0), (183.8, -6.0)]]))
    return union(out)


def number_prism(u0, z0, side, cap):
    """F 515: y ekseni boyunca uzanan yazi prizmasi. side +1 iskele, -1 sancak."""
    cs, w = text_cs("F 515", cap)
    if side > 0:
        cs = cs.mirror([1, 0])
    return side_prism(cs.translate([X(u0 + w / 2), z0]), side)


def skin(solid, side, t):
    """Govdenin side yonune bakan yuzundeki t kalinlikli kabuk."""
    return solid - solid.translate([0, -side * t, 0])


def outline_yz(y0, y1, z0, z1, r=0.6, w=0.45):
    """x ekseni boyunca uzanan yuvarlak koseli cerceve."""
    c = CrossSection.square([y1 - y0 - 2 * r, z1 - z0 - 2 * r]).translate([y0 + r, z0 + r]).offset(r, JoinType.Round, 2.0, 24)
    c -= c.offset(-w, JoinType.Round, 2.0, 24)
    return c.extrude(200).rotate([90, 0, 90]).translate([-100, 0, 0])


def top_skin(m, t=0.45):
    """Yukari bakan yuzlerdeki ince kabuk (guverte boyasi)."""
    return m - m.translate([0, 0, -t])


def ring(u, z0, z1, r0, r1):
    return cyl(u, 0, z0, z1, r1, seg=64) - cyl(u, 0, z0 - 1, z1 + 1, r0, seg=64)


# ------------------------------------------------------------ parcalar
def build():
    paint = {}

    # ---- ust govde (su hatti yuzunde basilir)
    hullU = up_hull()
    g = hullU
    omurga = []
    g += cyl(33.9, 0, 12.0, TOPZ, 4.6, seg=40)                        # top kaidesi
    vls = sym(42, 53, 4.2, 4.2, 13.0, 15.3)                           # bas guverte kapakli blok
    g += vls
    g += union(box(u, u + 1.3, y, y + 1.3, 15.28, 15.7) for u in (42.9, 45.3, 47.7, 50.1)
               for y in (-3.65, -1.65, 0.35, 2.35))
    rows = fc_rows()
    g += strip([r for r in rows if 1.5 <= r[0] <= 22.0], 0.0, 0.8, -0.3, 0.9)          # bas kupestesi
    for s in (1, -1):                                                         # bas guverte korkulugu
        g += railing([(float(u), s * (deck_w(u) - 0.3), deck_z(u)) for u in np.arange(23.5, 56.0, 2.4)])
    add = []
    for u in (10.5, 40.0, 54.5):                                              # babalar
        for s in (1, -1):
            for du in (0.0, 1.5):
                y = s * (deck_w(u + du) - 1.7)
                add.append(cyl(u + du, y, deck_z(u + du) - 0.4, deck_z(u + du) + 1.0, 0.45, seg=24))
    for s in (1, -1):                                                         # irgat ve zincir
        add.append(cyl(19.0, s * 1.9, deck_z(19) - 0.4, deck_z(19) + 0.9, 1.0))
        add.append(cyl(19.0, s * 1.9, deck_z(19) + 0.85, deck_z(19) + 1.4, 0.55, seg=24))
        add.append(H(*[(u, s * y + t, deck_z(u) + dz) for u, y in ((8.0, 0.9), (18.6, 1.9)) for t in (-0.3, 0.3)
                       for dz in (-0.3, 0.45)]))
        for u, y, lu, w in ((27.0, 5.6, 1.8, 1.4), (37.5, 6.4, 1.2, 2.0), (24.0, 2.4, 0.8, 0.8)):
            add.append(box(u, u + lu, s * y - w / 2, s * y + w / 2, deck_z(u + lu) - 0.3, deck_z(u) + 0.9))
    add.append(cyl(8.0, 0, deck_z(8) - 0.4, deck_z(8) + 0.8, 0.8))
    add.append(cyl(3.0, 0, deck_z(3) - 0.4, deck_z(3) + 3.0, 0.48, seg=16))    # bas gonderi
    g += union(add)
    # kic: ag dikmeleri ve babalar
    for s in (1, -1):
        g += railing([(float(u), s * (float(np.interp(u, FRS[:, 2], FRS[:, 3])) - 0.3), SEAM)
                      for u in np.arange(157.0, 187.8, 2.34)], h=1.4)
    g += union(cyl(u, s * 8.2, SEAM - 0.05, SEAM + 1.0, 0.45, seg=24) for s in (1, -1) for u in (183.5, 185.2))
    # capa, firar lombozlari
    anchor, holes = [], []
    for s in (1, -1):
        slot = side_prism(rrect(14.2, 18.0, 9.2, 10.4, 0.4), s)                # capa yuvasi
        holes.append(engrave(hullU, s, slot, 0.5))
        anchor.append(engrave(hullU, s, slot, 1.0))
        for u, z in ((150.0, 3.6), (183.0, 4.2)):
            holes.append(engrave(hullU, s, side_prism(CrossSection.circle(0.6, 24).translate([X(u), z]), s), 0.5))
    g -= union(holes)
    for s in (1, -1):
        g -= engrave(hullU, s, side_prism(kirik_band(9.0, 57.2), s), 0.4)
    for u, y, lu, ly in ((12.5, 0.0, 2.0, 1.8), (27.0, -3.2, 2.2, 2.4), (27.0, 3.4, 1.8, 1.8),
                         (45.0, -7.4, 2.4, 1.8), (45.0, 7.4, 2.4, 1.8), (54.0, -3.0, 2.2, 3.0), (54.0, 3.6, 1.6, 1.6)):
        g += kapak(u, y, lu, ly, deck_z(u + lu / 2) - (0.15 if u == 27.0 else 0))
    for s in (1, -1):
        for k in range(9):                                                    # zincir baklalari
            u = 9.0 + 1.1 * k
            y = s * (0.9 + (u - 8.0) / 10.6)
            g += box(u, u + 0.5, y - 0.6, y + 0.6, deck_z(u) - 0.3, deck_z(u) + 0.75)
        g += cyl(15.6, s * 3.6, deck_z(15.6) - 0.4, deck_z(15.6) + 0.6, 1.1) - cyl(15.6, s * 3.6, deck_z(15.6), 20, 0.55, seg=24)
        g += cyl(31.5, s * 6.8, deck_z(31.5) - 0.4, deck_z(31.5) + 1.0, 0.7, seg=24)    # sargi makarasi
        g += cyl(31.5, s * 6.8, deck_z(31.5) + 0.95, deck_z(31.5) + 1.45, 1.0, seg=24)
    ust_kabuk = g - g.translate([0, 0, -D_CIZGI])
    g -= union(ust_kabuk ^ box(u, u + 0.45, -0.75 * deck_w(u), 0.75 * deck_w(u), 12, 30) for u in (25.5, 40.2))
    g -= union(cyl(u, y, SEAM - D_CIZGI, SEAM + 1, 0.45, seg=16)            # baglama noktalari
               for u in (160.0, 165.0, 176.0, 184.0) for y in (-6.0, -2.6, 2.6, 6.0))
    for s in (1, -1):                                                         # sintine omurgasi
        g_om = H(*[(u, s * y, z) for u in (72.0, 98.0) for y, z in ((8.6, -5.9), (9.4, -5.3), (9.95, -6.25), (9.48, -6.25))])
        omurga.append(g_om)
    g += pin(P_ON, SEAM) + pin(P_ARKA, SEAM) + pin(P_TOP, TOPZ, TOPPIN)
    flag = box(182.0, 188.2, -0.5, 0.5, SEAM - 0.02, SEAM + 4.4)
    g += flag + box(187.9, 189.0, -0.5, 0.5, SEAM - 0.02, SEAM + 4.8) - box(L, 200, -2, 2, 0, 30)
    g -= socket(KEY, 0.0)
    # helikopter guvertesi cizgileri (0.3 girinti)
    lines = union([ring(170.5, 0, 20, 5.7, 6.5), cyl(170.5, 0, 0, 20, 0.9),
                   box(156.8, 163.0, -0.4, 0.4, 0, 20), box(178.2, 181.2, -0.4, 0.4, 0, 20),
                   box(156.8, 157.6, -8, 8, 0, 20),
                   box(170.25, 170.75, -9.0, 9.0, 0, 20)] +
                  [box(157.0, 186.0, s * 8.9 - 0.25, s * 8.9 + 0.25, 0, 20) for s in (1, -1)] +
                  [box(177.9, 178.4, y - 0.25, y + 0.25, 0, 20) for y in np.arange(-7.5, 8, 1.5) if abs(y) > 0.8] +
                  [box(178.9, 179.4, -7.5, 7.5, 0, 20)])
    lines -= box(181.6, 190, -1.2, 1.2, 0, 20)
    lines = lines ^ box(156, 182, -12, 12, SEAM - 0.3, SEAM + 0.05)
    g -= lines
    # borda numaralari
    nums = []
    for side in (1, -1):
        for u0, z0, cap in ((24.0, 7.7, 3.7), (169.5, 1.9, 3.0)):
            pr = number_prism(u0, z0, side, cap)
            g -= pr ^ skin(hullU, side, 0.35)
            nums.append(pr ^ skin(hullU, side, 0.8))
    deck = union([union(H(*[(u, s * max(w - 0.2, 0.02), z) for u, w, _ in (p, q) for s in (1, -1) for z in (13.0, 30)]) for p, q in zip(fc_rows(), fc_rows()[1:])), box(56.9, 155.5, -10, 10, SEAM - 0.45, SEAM + 0.02), box(155.4, 200, -20, 20, SEAM - 0.45, SEAM + 0.02)])
    deck -= union([cyl(33.9, 0, 0, 30, 4.6, seg=40), flag])
    fr = flag ^ box(182.0, 188.0, -1, 1, SEAM + 0.05, 30)
    moon = (rod((184.6, -2, SEAM + 2.3), (184.6, 2, SEAM + 2.3), 1.55, 32) -
            rod((185.05, -3, SEAM + 2.3), (185.05, 3, SEAM + 2.3), 1.2, 32))
    st = []
    for i in range(5):
        a = np.radians(180 + 72 * i)
        st.append((186.5 + 0.75 * np.cos(a), SEAM + 2.3 + 0.75 * np.sin(a)))
    star = union(H(*[(u, y, z) for y in (-2, 2) for u, z in
                     (st[i], st[(i + 2) % 5], (186.5, SEAM + 2.3))]) for i in range(5))
    # ay yildiz gonder (kic) tarafina aynalanir
    ay = (moon + star).mirror([1, 0, 0]).translate([X(182.0) + X(187.9), 0, 0])
    paint["ust"] = [("siyah", union(anchor)), ("beyaz", union([lines.translate([0, 0, -0.3]) + lines] + nums)),
                    ("beyaz", ay ^ fr), ("bayrak", fr), ("siyah", box(-5, 200, -30, 30, -1, 1.0)),
                    ("guverte", deck ^ top_skin(g))]

    # ---- alt govde (su hatti yuzu tablada, ters basilir)
    a = down_hull() + props() + union(omurga)
    a -= socket(KEY, 0.0, d=-1) + socket(P_STAND, KEEL)
    paint["alt"] = [("siyah", box(11, 200, -30, 30, -0.8, 1))]

    # ---- on ust yapi (koprustu)
    secs = []
    for u in samples([57.02, 75.0, 90.0, 103.9]):
        kz = max(kirik_z(u), SEAM + 0.05)
        wb = float(np.interp(u, FRS[:, 2], FRS[:, 3]))
        secs.append([(u, s * w, z) for s in (1, -1) for w, z in ((wb, SEAM), (borda_w(kz), kz), (10.6, TOP))])
    on = loft(secs)
    on -= H(*[(u, s * 14, z) for s in (1, -1) for u, z in ((55, 13.65), (57.1, 13.65), (59.0, 21), (55, 21))])
    # koprustu: kosegen pahli on yuz
    brg = H(*[(u, s * y, TOP - 0.02) for s in (1, -1) for u, y in ((59.0, 6.0), (63.0, 10.6), (80, 10.6), (82, 6.5))],
            *[(u, s * y, ROOF) for s in (1, -1) for u, y in ((60.0, 5.2), (63.6, 9.6), (79.5, 9.6), (81, 6.0))])
    on += brg
    on += sym(78, 92, 6.8, 6.0, TOP - 0.02, ROOF)
    win = brg - brg.translate([-0.45, 0, 0])                                  # on camlar
    for s in (1, -1):
        win += brg - brg.translate([0, -s * 0.45, 0])
    win = win ^ box(55, 78.4, -15, 15, 22.6, 24.0)
    mull = union(box(50, 66, y - 0.4, y + 0.4, 22, 25) for y in (-3.6, -1.2, 1.2, 3.6))
    mull += union(box(u, u + 0.8, -15, 15, 22, 25) for u in (64.6, 66.8, 69.0, 71.2, 73.4, 75.6))
    win -= mull
    on -= win
    panels, dark = [], []
    base_on = on
    for s in (1, -1):
        on -= engrave(base_on, s, side_prism(kirik_band(56.8, 84.0), s), 0.4)
    for s in (1, -1):
        pr = side_prism(rrect(70, 85, 15.4, 17.4, 0.2), s)
        on -= engrave(base_on, s, pr)
        panels.append(engrave(base_on, s, pr, 0.9))
    # iki bordada cerceve icinde uc dikey panjur
    louvre = []
    for s in (1, -1):
        on -= engrave(base_on, s, side_prism(outline(96.05, 102.95, 12.25, 17.75, 0.4), s))
        for u in (96.9, 98.8, 100.7):
            pr = side_prism(rrect(u, u + 1.4, 13.1, 16.9, 0.15), s)
            on -= engrave(base_on, s, pr)
            louvre.append(engrave(base_on, s, pr, 0.9))
    # sancak: kucuk pencere
    pr = side_prism(rrect(89.0, 91.5, 13.6, 15.2, 0.2), -1)
    on -= engrave(base_on, -1, pr, 0.6)
    dark.append(engrave(base_on, -1, pr, 1.1))
    buoy = []
    for s in (1, -1):
        for u0, u1, z0, z1 in ((61.0, 63.6, 7.4, 11.6), (86.0, 88.4, 7.4, 11.6)):        # kapilar
            on -= engrave(base_on, s, side_prism(outline(u0, u1, z0, z1, 0.6), s))
        on -= engrave(base_on, s, side_prism(outline(66.0, 75.5, 8.4, 12.6, 0.8), s))
        ring_ = CrossSection.circle(0.85, 32).translate([X(62.0), 15.4]) - CrossSection.circle(0.42, 32).translate([X(62.0), 15.4])
        buoy.append(relief(base_on, s, side_prism(ring_, s), 0.45))
        for k in range(3):                                                    # isik/cikinti
            lu = 67.0 + 3.0 * k
            on += relief(base_on, s, side_prism(rrect(lu, lu + 0.9, 19.2, 20.1, 0.1), s), 0.45)
    on += union(buoy)
    kes, ekle = [], []
    for s in (1, -1):
        for u in (65.0, 78.6, 85.0):                                          # sac ek yerleri
            kes.append(yan_oluk(base_on, s, u, u + 0.45, 9.0, 16.2))
        kes.append(yan_oluk(base_on, s, 65.0, 85.4, 13.6, 14.05))
        kes.append(izgara(base_on, s, 79.6, 9.6, 4.6, 4))                     # havalandirma
        ekle.append(yan_kutu(base_on, s, 86.0, 87.8, 12.1, 13.5))             # yangin dolabi
        ekle.append(yan_kutu(base_on, s, 76.4, 77.6, 9.0, 11.0))
    ekle.append(merdiven(base_on, 1, 89.0, 8.0, 19.8))
    # kopru ustu parapeti
    roof = (brg + sym(78, 92, 6.8, 6.0, TOP - 0.02, ROOF)).slice(ROOF - 0.05)
    rim = (roof - roof.offset(-0.7, JoinType.Miter, 4.0)).extrude(0.85).translate([0, 0, ROOF - 0.05])
    on += rim - box(73.4, 94, -6.2, 6.2, 0, 60)
    # atis kontrol direktoru
    on += cyl(63.0, 0, ROOF - 0.1, ROOF + 1.4, 1.0)
    on += sym(62.0, 64.2, 0.9, 1.5, ROOF + 1.3, ROOF + 2.4)
    on += box(62.0, 64.2, -1.5, 1.5, ROOF + 2.38, ROOF + 3.6)
    for y in (-0.8, 0.8):
        on += rod((62.1, y, ROOF + 3.0), (61.5, y, ROOF + 3.0), 0.5)
    on += cyl(63.6, 0, ROOF + 3.5, ROOF + 5.2, 0.48, seg=16)
    for s in (1, -1):
        on += dome(62.5, s * 6.6, ROOF + 2.0, 1.25, ROOF - 0.1)               # kopru ustu kubbeler
        on += dome(70.0, s * 7.2, ROOF + 2.4, 1.05, ROOF - 0.1)
        on += box(75.0, 77.0, s * 7.6 - 0.8, s * 7.6 + 0.8, ROOF - 0.1, ROOF + 1.4)
        on += box(72.0, 73.0, s * 6.6 - 0.4, s * 6.6 + 0.4, ROOF - 0.1, ROOF + 1.1)
        on += whip(66.5, s * 8.2, ROOF, 6.0)
        # orta guverte korkulugu ve anten
        on += railing([(float(u), s * 10.25, TOP) for u in np.arange(92.0, 103.8, 2.3)], h=1.5)
        on += whip(91.4, s * 8.4, TOP, 9.0)
    # egik fuze kovanlari (dis gorunus)
    for u, way in ((93.0, 1), (97.4, -1)):
        lo, hi = -way * 7.0, way * 7.0
        on += H(*[(uu, y, z) for uu in (u, u + 3.2) for y, z in
                  ((lo, TOP - 0.02), (hi, TOP - 0.02), (lo, TOP + 0.9), (hi, TOP + 2.7))])
        for du in (0.9, 2.3):
            on += rod((u + du, lo, TOP + 0.95), (u + du, hi, TOP + 2.75), 0.75)
            on -= rod((u + du, hi - way * 0.6, TOP + 2.67), (u + du, hi + way * 0.6, TOP + 2.83), 0.35)
    tubes = box(101.3, 103.8, -2.6, 2.6, TOP - 0.02, TOP + 2.2)
    tubes -= union(cyl(u, y, TOP + 1.4, TOP + 3, 0.45, seg=20) for u in (102.2, 103.2) for y in (-1.7, 0, 1.7))
    on += tubes
    # on egik yuzde kapilar
    front = on - on.translate([-0.4, 0, 0])
    doors = union(outline_yz(y, y + 2.2, 14.6, 18.4) for y in (-8.6, 6.4))
    on -= doors ^ front ^ box(55, 60, -12, 12, 13, 20)
    glass = (brg ^ box(55, 78.4, -15, 15, 22.6, 24.0)) - mull
    on += union(ekle)
    on -= union(kes)
    for s in (1, -1):
        for u in (62.05, 86.95):                                              # kapi kulplari, duvara gomulu
            cs = rrect(u, u + 0.5, 9.2, 9.8, 0.1)
            on += relief45(base_on, s, cs, 0.45) + engrave(base_on, s, side_prism(cs, s), 0.5)
    lip = brg.translate([0.45, 0, 0]) - brg                                   # cam cerceveleri
    for s in (1, -1):
        lip += brg.translate([0, s * 0.45, 0]) - brg
    on += lip ^ (box(55, 78.4, -15, 15, 24.0, 24.45) + box(55, 78.4, -15, 15, 22.15, 22.6))
    for y in (-4.8, -2.4, 0.0, 2.4, 4.8):                                     # silecekler
        on += rod((59.82, y - 0.3, 23.6), (59.72, y + 0.3, 22.7), 0.25, 12)
    ust_on = on - on.translate([0, 0, -D_CIZGI])
    on -= union(ust_on ^ box(u, u + 0.45, -9.8, 9.8, TOP - 1, TOP + 0.02) for u in (87.2, 92.3, 100.6))
    for s in (1, -1):
        on += kapak(94.5, s * 8.6, 1.8, 1.6, TOP) if s > 0 else kapak(88.0, s * 8.6, 1.8, 1.6, TOP)
        on += kapak(66.8, s * 4.6, 1.6, 1.6, ROOF)
    on += pin(P_DIREK, ROOF)
    on -= socket(P_ON, SEAM)
    paint["on"] = [("cam", glass), ("siyah", union(dark)), ("bayrak", union(buoy)), ("panel", union(panels)), ("panjur", union(louvre)),
                   ("guverte", top_skin(on) ^ union([box(50, 110, -20, 20, TOP - 0.5, TOP + 0.02),
                                                     box(50, 110, -20, 20, ROOF - 0.5, ROOF + 0.02)]))]

    # ---- arka ust yapi (baca + hangar)
    ar = sym(104.1, 155.5, 12.0, 10.6, SEAM, TOP, 104.1, 149.0)
    ar_side = ar
    panels, boats, holes = [], [], []
    base_ar = ar
    dark = []
    s = 1                                                                     # bot yuvasi yalniz iskelede
    bay = H(*[(u, s * y, z) for u in (115.5, 129.0) for y, z in
              ((9.6, 12.6), (14, 12.6), (14, 18.6), (11.4, 17.4), (9.6, 15.6))])
    ar -= bay
    holes.append(box(115.5, 129, 9.0, 9.65, 12.6, 16.5))
    boat = H(*[(u, y, z) for u, y, z in
               ((117.0, 9.4, 13.9), (119.5, 9.4, 12.55), (127.5, 9.4, 12.55), (127.5, 9.4, 14.8),
                (117.0, 9.4, 14.8), (119.5, 10.7, 13.9), (127.5, 10.7, 13.9), (119.5, 10.7, 14.8),
                (127.5, 10.7, 14.8))])
    collar = rod((117.6, 10.4, 14.6), (127.6, 10.4, 14.6), 0.6) + rod((116.6, 9.5, 14.6), (117.6, 10.4, 14.6), 0.6)
    console = box(123.0, 125.0, 9.4, 10.2, 14.7, 16.0) + box(126.4, 127.0, 9.4, 10.0, 14.7, 16.2)
    ar += boat + collar + console
    boats += [boat, console]
    holes.append(collar)
    pr = side_prism(rrect(121.5, 128.0, 8.6, 10.8, 0.2), 1)
    ar -= engrave(base_ar, 1, pr)
    tan = [engrave(base_ar, 1, pr, 0.9)]
    for u in (117.0, 126.5):
        ar -= engrave(base_ar, 1, side_prism(CrossSection.circle(0.55, 20).translate([X(u), 8.0]), 1), 0.5)
    for u0, u1, z0, z1 in ((105.6, 108.8, 7.0, 11.6), (131.0, 138.0, 9.0, 11.6), (138.8, 145.6, 12.4, 14.8),
                           (131.5, 135.0, 13.0, 16.6)):
        ar -= engrave(base_ar, 1, side_prism(outline(u0, u1, z0, z1, 0.8), 1))
    # sancak borda acikliklari
    pr = side_prism(rrect(115.5, 122.0, 8.6, 11.0, 0.3), -1)
    ar -= engrave(base_ar, -1, pr, 0.6)
    tan.append(engrave(base_ar, -1, pr, 1.1))
    for u0, u1, z0, z1 in ((105.5, 113.5, 8.2, 10.6), (141.0, 143.0, 13.0, 15.4)):
        pr = side_prism(rrect(u0, u1, z0, z1, 0.3), -1)
        ar -= engrave(base_ar, -1, pr, 0.6)
        dark.append(engrave(base_ar, -1, pr, 1.1))
    for u0, u1, z0, z1 in ((128.0, 135.0, 12.5, 16.0), (146.0, 148.4, 7.0, 11.6)):
        ar -= engrave(base_ar, -1, side_prism(outline(u0, u1, z0, z1, 0.8), -1))
    for s in (1, -1):                                                         # borda merdiveni, korkuluk
        u = 147.2
        ladder = sum([rrect(u, u + 0.45, 12.0, 20.2, 0.1), rrect(u + 1.5, u + 1.95, 12.0, 20.2, 0.1)] +
                       [rrect(u, u + 1.95, z, z + 0.45, 0.1) for z in np.arange(12.6, 20, 1.15)], CrossSection())
        ar += relief(base_ar, s, side_prism(ladder, s), 0.45)
        ar += railing([(float(u), s * 10.25, TOP) for u in np.arange(104.8, 110, 2.3)], h=1.5)
        ar += railing([(float(u), s * 9.9, TOP) for u in np.arange(137.5, 148.5, 2.2)], h=1.3)
    kes, ekle = [], []
    for s in (1, -1):
        for u in (109.6, 130.0, 139.0):                                       # sac ek yerleri
            if s > 0 and u < 130:
                continue
            kes.append(yan_oluk(base_ar, s, u, u + 0.45, 7.0, 19.6))
        kes.append(yan_oluk(base_ar, s, 130.0, 146.0, 17.4, 17.85))
        kes.append(izgara(base_ar, s, 106.0, 14.2, 3.6, 4))
        for u in (133.0, 136.0, 139.6):
            kes.append(yuvarlak(base_ar, s, u, 18.9, 0.6))
        ekle.append(yan_kutu(base_ar, s, 110.6, 112.4, 13.0, 14.4))
        ekle.append(yan_kutu(base_ar, s, 143.6, 144.8, 8.6, 10.6))
    arka_yuz = ar - ar.translate([0.35, 0, 0])                                # hangar kapisi
    kapi = outline_yz(-6.8, 6.8, SEAM + 0.5, 17.2, 0.6)
    for z in np.arange(SEAM + 1.8, 15.7, 1.35):
        kapi += box(140, 160, -6.4, 6.4, z, z + 0.45)
    kapi += outline_yz(7.8, 10.0, SEAM + 0.5, 11.0, 0.4) + outline_yz(-10.0, -7.8, SEAM + 0.5, 11.0, 0.4)
    kes.append(arka_yuz ^ kapi ^ box(146, 158, -11, 11, SEAM, TOP - 1))
    ar += union(ekle)
    ar -= union(kes)
    sal = []
    for s in (1, -1):                                                         # can sali bidonlari
        for u in (131.5, 134.5):
            ar += box(u + 0.4, u + 2.2, s * 9.1 - 0.8, s * 9.1 + 0.8, TOP - 0.1, TOP + 1.0)
            bidon = rod((u, s * 9.1, TOP + 1.45), (u + 2.6, s * 9.1, TOP + 1.45), 1.05, 32)
            bidon -= union(rod((u + k, s * 9.1, TOP + 1.45), (u + k + 0.45, s * 9.1, TOP + 1.45), 1.3, 32) -
                           rod((u + k, s * 9.1, TOP + 1.45), (u + k + 0.45, s * 9.1, TOP + 1.45), 0.8, 32)
                           for k in (0.6, 1.75))
            ar += bidon
            sal.append(bidon)
    # baca blogu ve egik hava girisi
    ar += sym(109.5, 127.0, 6.6, 5.4, TOP - 0.02, 25.0, 111.0, 126.0)
    intake = H(*[(u, s * 4.2, z) for s in (1, -1) for u, z in
                 ((115.0, 24.9), (125.5, 24.9), (119.4, 28.2), (124.8, 28.2))])
    ar += intake
    stacks = union(cyl(u, y, 27.2, 30, 0.75, seg=32) for u, y in ((120.7, -2.1), (120.7, 2.1), (123.3, 0)))
    ar -= stacks
    for s in (1, -1):                                                         # baca yan merdiveni, fisek atar
        for u in (111.8, 113.6):
            ar += H(*[(uu, s * y, z) for uu in (u, u + 0.45) for y, z in
                      ((6.3, 20.7), (6.95, 20.7), (5.3, 24.9), (5.9, 24.9))])
        for z in (21.6, 22.8, 24.0):
            w = 6.6 - (z - TOP) * 0.279
            ar += box(111.8, 114.05, s * w - 0.45, s * w + 0.45, z, z + 0.45)
        pod = box(128.3, 131.3, s * 8.4 - 1.5, s * 8.4 + 1.5, TOP - 0.05, TOP + 1.8)
        ar += pod - union(cyl(u, s * 8.4 + d, TOP + 1.0, TOP + 3, 0.4, seg=16) for u in (129.2, 130.4) for d in (-0.65, 0.65))
        ar += whip(113.0, s * 4.6, 24.9, 8.0) + whip(124.2, s * 3.4, 28.1, 7.0)
    # ince arka direk
    ar += sym(105.6, 108.2, 0.9, 0.55, TOP - 0.02, 34.5, 106.2, 107.6)
    ar += H(*[(u, y, z) for u in (106.3, 107.4) for y, z in
              ((-2.6, 31.4), (2.6, 31.4), (-2.6, 30.6), (2.6, 30.6), (-0.6, 28.6), (0.6, 28.6))])
    # yuksek kanat
    ar += H(*[(u, s * 1.25, z) for s in (1, -1) for u, z in
              ((127.0, TOP - 0.02), (133.0, TOP - 0.02), (129.6, 31.6), (131.4, 31.6))])
    # atis kontrol kaidesi ve kubbe
    ar += sym(131.0, 137.5, 4.2, 3.4, TOP - 0.02, 24.6, 132.0, 137.0)
    ar += dome(134.6, 0, 28.6, 2.1, 24.4)
    # kicta yakin savunma kulesi (dis gorunus)
    ar += cyl(143.5, 0, TOP - 0.1, 22.4, 3.0)
    ar += H(*[(u, s * y, z) for s in (1, -1) for u, y, z in
              ((140.5, 2.2, 22.3), (146.0, 2.2, 22.3), (140.5, 2.2, 25.6), (146.0, 2.2, 24.6), (142.0, 1.2, 26.6))])
    ar += H(*[(u, s * 0.7, z) for s in (1, -1) for u, z in
              ((145.8, 22.4), (145.8, 24.2), (148.6, 24.8), (148.6, 26.0), (145.8, 25.2))])
    ar += dome(139.3, 0, 27.0, 1.2, TOP - 0.1)
    for s in (1, -1):
        # uzaktan komutali silah kaideleri (dis gorunus)
        y = s * 7.6
        ar += cyl(146.6, y, TOP - 0.1, 21.9, 1.25) + box(145.6, 147.8, y - 1.1, y + 1.1, 21.85, 23.4)
        ar += H(*[(u, y + t, z) for t in (-0.3, 0.3) for u, z in
                  ((147.6, 21.9), (147.6, 22.8), (150.0, 24.2), (150.0, 23.5))])
        ar += dome(114.0, s * 7.6, TOP + 2.2, 1.2, TOP - 0.1)
        ar += box(141.9, 142.9, s * 2.0 - 0.5, s * 2.0 + 0.5, 25.0, 26.4)
        for u in (141.6, 143.2, 144.8):                                       # kule yan kabartmalari
            ar += rod((u, s * 2.0, 23.4), (u, s * 2.6, 23.4), 0.45, 16)
    ar += dome(142.4, 0, 28.6, 0.9, 26.2)
    baca = ar ^ box(108, 128, -7.2, 7.2, TOP, 25.0)
    for s in (1, -1):                                                         # baca yan izgaralari
        ar -= union(engrave(baca, s, side_prism(rrect(u, u + 0.45, 21.4, 24.0, 0.05), s), 0.3)
                    for u in np.arange(115.6, 122.5, 0.95))
    ust_ar = ar - ar.translate([0, 0, -D_CIZGI])
    ar -= union(ust_ar ^ box(u, u + 0.45, -9.0, 9.0, TOP - 1, TOP + 0.02) for u in (108.6, 129.0, 139.8))
    for s in (1, -1):
        ar += kapak(109.6, s * 8.2, 1.8, 1.8, TOP) + kapak(135.8, s * 6.0, 1.6, 1.6, TOP)
    ar -= socket(P_ARKA, SEAM)
    paint["arka"] = [("siyah", union(dark)), ("siyah", intake ^ box(100, 126, -20, 20, 25.3, 40) - intake.translate([-0.6, 0, 0])),
                     ("beyaz", union(sal)), ("bot", union(boats)), ("siyah", union(holes)), ("panel", union(panels)), ("panjur", union(tan)),
                     ("guverte", top_skin(ar) ^ box(100, 160, -20, 20, TOP - 0.5, TOP + 0.02))]

    # ---- ana direk
    d = sym(74.5, 91.5, 5.6, 4.3, ROOF, 33.0, 78.0, 89.5)
    d += sym(78.0, 89.4, 4.2, 3.1, 32.98, 41.0, 79.8, 87.6)
    for z, u0, u1, w in ((33.0, 76.8, 90.6, 5.2), (38.0, 78.4, 89.2, 4.4)):         # platformlar
        c = (u0 + u1) / 2
        d += sym(c - 3.6, c + 3.6, 1.8, w, z - w + 1.8 - 0.01, z, u0, u1)
        d += sym(u0, u1, w, w, z - 0.02, z + 0.8)
    d += cyl(83.7, 0, 40.9, 46.0, 2.6)
    d += cyl(83.7, 0, 44.9, 46.0, 2.6, 3.3)
    d += cyl(83.7, 0, 45.98, 49.3, 3.3, 3.0)
    d += cyl(83.7, 0, 49.2, 49.9, 1.6)
    d += sym(83.0, 84.6, 1.6, 3.0, 49.6, 51.0) + sym(83.0, 84.6, 3.0, 3.0, 50.98, 53.8)   # tepe radar anteni
    for s in (1, -1):
        d += dome(79.0, s * 3.9, 36.2, 1.5, 33.5)
        d += dome(88.0, s * 3.6, 40.9, 1.05, 38.5)
        d += H(*[(u, s * y, z) for u in (83.2, 84.2) for y, z in
                 ((1.5, 40.0), (6.0, 44.4), (6.0, 45.2), (1.5, 45.2))])           # seren
    d += dome(78.4, 0, 36.2, 2.0, 33.0) + dome(89.3, 0, 35.6, 1.0, 33.0)
    for s in (1, -1):
        for u, y, z in ((86.4, 4.4, 35.4), (86.0, 4.6, 39.6), (83.7, 4.6, 43.6)):        # kademeli kubbecikler
            inner = 2.2
            d += H(*[(uu, s * yy, zz) for uu in (u - 0.7, u + 0.7) for yy, zz in
                     ((inner, z - (y - inner) - 0.6), (y + 0.7, z), (inner, z), (y + 0.7, z - 0.6))])
            d += cyl(u, s * y, z - 0.6, z + 1.3, 0.9, seg=32) + Manifold.sphere(0.9, 32).translate([X(u), s * y, z + 1.3])
        # platform uclarinda kisa dikmeler
        d += cyl(78.8, s * 3.9, 38.7, 40.8, 0.48, seg=16) + cyl(88.8, s * 3.9, 38.7, 40.8, 0.48, seg=16)
        d += cyl(77.4, s * 4.6, 33.7, 36.0, 0.48, seg=16)
    for z, u in ((43.6, 79.2), (47.0, 79.6)):                                             # seyir radari kollari
        d += H(*[(uu, y, zz) for uu, y, zz in
                 ((82.0, -0.4, z - 2.6), (82.0, 0.4, z - 2.6), (u, -2.4, z), (u, 2.4, z), (u + 0.8, -2.4, z),
                  (u + 0.8, 2.4, z), (82.0, -0.4, z), (82.0, 0.4, z))])
        d += box(u, u + 0.6, -2.8, 2.8, z - 0.02, z + 0.6)
    body = d
    for s in (1, -1):
        for z in (30.2, 31.6):
            d -= yan_oluk(body, s, 78.5, 88.5, z, z + 0.45)
        d -= izgara(body, s, 82.0, 34.0, 3.4, 3)
        for u, z in ((80.6, 30.8), (86.6, 35.6), (81.4, 39.0)):               # seyir feneri, kutu
            d += yan_kutu(body, s, u, u + 1.0, z, z + 0.9)
    for s in (1, -1):                                                                     # isim levhasi
        d += relief(body, s, side_prism(rrect(80.0, 86.0, 27.6, 29.0, 0.2), s), 0.4)
    for y in (-1.1, 0.65):                                                                # arka yuz merdiveni
        d += H(*[(u + du, y + t, z) for u, z in ((91.3, ROOF), (89.55, 32.9)) for du in (-0.3, 0.45) for t in (0, 0.45)])
    for z in (27.6, 28.9, 30.2, 31.5):
        u = 91.5 - (z - ROOF) * (2.0 / 6.7)
        d += box(u - 0.4, u + 0.4, -1.1, 1.1, z, z + 0.45)
    d -= socket(P_DIREK, ROOF)
    d = d - box(0, 200, -20, 20, -10, ROOF)
    paint["direk"] = []

    # ---- bas topu
    t = H(*[(u, s * y, z) for s in (1, -1) for u, y, z in
            ((30.2, 3.85, TOPZ), (38.6, 3.85, TOPZ), (29.6, 3.85, TOPZ + 1.6), (38.6, 3.85, TOPZ + 2.2),
             (31.6, 3.1, TOPZ + 4.9), (38.6, 3.1, TOPZ + 4.9))])
    t -= socket(P_TOP, TOPZ, TOPPIN + 0.2)
    t += rod((31.0, 0, TOPZ + 2.6), (23.4, 0, TOPZ + 2.6), 0.6)
    t += cyl(33.5, 1.4, TOPZ + 4.85, TOPZ + 5.5, 0.7, seg=24)
    t += rod((31.6, 0, TOPZ + 2.6), (30.0, 0, TOPZ + 2.6), 0.9)
    govde_t = t
    for s in (1, -1):
        t -= engrave(govde_t, s, side_prism(outline(33.4, 36.8, TOPZ + 1.2, TOPZ + 3.8, 0.4), s), 0.3)
        t += yan_kutu(govde_t, s, 37.0, 37.8, TOPZ + 1.6, TOPZ + 3.0)
    t += box(34.6, 37.0, -2.0, 0.2, TOPZ + 4.8, TOPZ + 5.35)                  # ust kapak
    t += rod((25.0, 0, TOPZ + 2.6), (24.2, 0, TOPZ + 2.6), 0.85)              # namlu bilezigi
    paint["top"] = []

    # ---- kama (iki govde yarisini hizalar)
    zk = DEEP - 0.2
    k = Manifold.batch_hull([slab(grow(KEY, -CH), -zk), slab(KEY, -zk + CH)])
    k += KEY.extrude(2 * (zk - CH) + 0.02).translate([0, 0, -zk + CH - 0.01])
    k += Manifold.batch_hull([slab(KEY, zk - CH - 0.01), slab(grow(KEY, -CH), zk - 0.01)])
    paint["kama"] = []

    parts = {"1_alt_govde": a, "2_ust_govde": g, "3_on_ust_yapi": on, "4_arka_ust_yapi": ar,
             "5_ana_direk": d, "6_bas_topu": t, "7_kama": k}
    paint = dict(zip(parts, (paint[x] for x in ("alt", "ust", "on", "arka", "direk", "top", "kama"))))
    base = dict.fromkeys(parts, "gri")
    base["1_alt_govde"] = base["7_kama"] = "kirmizi"
    return {n: merge(m) for n, m in parts.items()}, paint, base


def layers(m, paint, base):
    """Parcayi renk hacimlerine bol (cakismasiz, sirayla)."""
    out, rest = {}, m
    for col, reg in paint:
        take = merge(rest ^ reg)
        if take.volume() > 1e-4:
            out[col] = out[col] + take if col in out else take
        rest -= reg
    rest = merge(rest)
    out[base] = out[base] + rest if base in out else rest
    return out


# ------------------------------------------------------------ stand
STL_NAME = "TCG İSTANBUL"
BASE_Z = KEEL - 8.0
SX0, SX1, SW, SH = 28.0, 178.0, 44.0, 10.0      # u araligi, derinlik, yukseklik


def signature(uR, y, z):
    """Sag alt kosede OTS: 2.0 yuksek, 5.0 genis, 0.4 cizgi, 0.4 kabartma."""
    w, h, t = 1.4, 2.0, 0.4
    m = (h - t) / 2
    glyphs = [[(0, 0, w, t), (0, h - t, w, h), (0, 0, t, h), (w - t, 0, w, h)],
              [(0, h - t, w, h), ((w - t) / 2, 0, (w + t) / 2, h)],
              [(0, 0, w, t), (0, m, w, m + t), (0, h - t, w, h), (0, m, t, h), (w - t, 0, w, m + t)]]
    out = []
    for i, rs in enumerate(glyphs):
        for a, b, c, d in rs:
            # on yuz sancaga bakar: okuma yonu basa dogru (u azalir)
            out.append(box(uR + 5.0 - i * 1.8 - c, uR + 5.0 - i * 1.8 - a, y - 0.4, y + 0.05, z + b, z + d))
    return out


def stand(lower):
    f = 0.4
    s = sym(SX0 + f, SX1 - f, SW / 2 - f, SW / 2, BASE_Z - SH, BASE_Z - SH + f, SX0, SX1)
    s += sym(SX0, SX1, SW / 2, SW / 2, BASE_Z - SH + f - 0.01, BASE_Z)
    posts = union([box(49, 63, -7.5, 7.5, BASE_Z - 0.01, KEEL + 2.6), box(132, 144, -8, 8, BASE_Z - 0.01, KEEL + 3.2)])
    room = union(lower.translate([0, dy, dz]) for dy, dz in ((0, 0), (0.18, -0.18), (-0.18, -0.18), (0, -0.18)))
    posts -= room + socket(P_STAND, KEEL)        # pim yuvasinda besik artigi kalmasin
    s += posts + pin(P_STAND, KEEL - 0.18, PIN)
    cs, _ = text_cs(STL_NAME, 5.6)
    uc = (SX0 + SX1) / 2
    y = -SW / 2
    zt = BASE_Z - SH + 1.9
    txt = [cs.extrude(0.45).rotate([90, 0, 0]).translate([X(uc), y + 0.05, zt])]
    txt += signature(SX0 + 2.5, y, BASE_Z - SH + 1.2)
    txt = union(txt)
    s += txt
    return merge(s), txt


# ------------------------------------------------------------ disa aktarma
def mat(a):
    return np.array(a, float)


def place(flip, z):
    """flip: X ekseninde 180 derece (ters baski)."""
    return [[1, 0, 0, 0], [0, -1, 0, 0], [0, 0, -1, z]] if flip else [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, z]]


NAMES = ["1_alt_govde", "2_ust_govde", "3_on_ust_yapi", "4_arka_ust_yapi", "5_ana_direk", "6_bas_topu", "7_kama"]
STAND = "8_stand"
PRINT = {
    "1_alt_govde": place(True, 0.0), "2_ust_govde": place(False, 0.0), "3_on_ust_yapi": place(False, -SEAM),
    "4_arka_ust_yapi": place(False, -SEAM), "5_ana_direk": place(False, -ROOF),
    # top arka yuzunde, namlu yukari: model -X ekseni degil +X (burun) yukari
    "6_bas_topu": [[0, 0, -1, TOPZ], [0, 1, 0, 0], [1, 0, 0, -X(38.2)]],
    "7_kama": place(False, DEEP - 0.2), STAND: place(False, -(BASE_Z - SH)),
}
# takma sirasi ve sokulme yonu
ORDER = [("1_alt_govde", (0, 0, 1)), ("7_kama", (0, 0, 1)), ("2_ust_govde", (0, 0, 1)),
         ("3_on_ust_yapi", (0, 0, 1)), ("4_arka_ust_yapi", (0, 0, 1)), ("5_ana_direk", (0, 0, 1)),
         ("6_bas_topu", (0, 0, 1))]
# (ad, pimli parca, soketli parca, kesit, agiz z, yon, pim boyu, derinlik)
JOINTS = [
    ("kama-alt govde", "7_kama", "1_alt_govde", KEY, 0.0, -1, DEEP - 0.2, DEEP),
    ("kama-ust govde", "7_kama", "2_ust_govde", KEY, 0.0, 1, DEEP - 0.2, DEEP),
    ("ust govde-on yapi", "2_ust_govde", "3_on_ust_yapi", P_ON, SEAM, 1, PIN, DEEP),
    ("ust govde-arka yapi", "2_ust_govde", "4_arka_ust_yapi", P_ARKA, SEAM, 1, PIN, DEEP),
    ("on yapi-direk", "3_on_ust_yapi", "5_ana_direk", P_DIREK, ROOF, 1, PIN, DEEP),
    ("ust govde-top", "2_ust_govde", "6_bas_topu", P_TOP, TOPZ, 1, TOPPIN, TOPPIN + 0.2),
    ("stand-alt govde", STAND, "1_alt_govde", P_STAND, KEEL, 1, PIN - 0.18, DEEP),
]
EXPLODE = {"1_alt_govde": [0, 0, -24], "7_kama": [0, 0, -9], "2_ust_govde": [0, 0, 6],
           "3_on_ust_yapi": [0, 0, 34], "4_arka_ust_yapi": [0, 0, 34], "5_ana_direk": [0, 0, 56],
           "6_bas_topu": [0, 0, 26], STAND: [0, 0, -40]}


def write_stl(m, path):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float32)
    t = np.asarray(mesh.tri_verts)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    d = np.zeros(len(t), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3), ("c", "<f4", 3), ("x", "<u2")])
    d["n"], d["a"], d["b"], d["c"] = n, a, b, c
    with open(path, "wb") as f:
        f.write(b"TCG ISTANBUL 1:600".ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        f.write(d.tobytes())


def clean(m):
    """float32'ye yuvarlaninca cakisan noktalari onceden birlestir."""
    mesh = m.to_mesh()
    v = np.round(np.asarray(mesh.vert_properties)[:, :3].astype(float) * 1000) / 1000
    t = np.asarray(mesh.tri_verts)
    uv, inv = np.unique(v, axis=0, return_inverse=True)
    t = inv.reshape(-1)[t]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]
    from manifold3d import Mesh
    r = Manifold(Mesh(vert_properties=uv.astype(np.float32), tri_verts=t.astype(np.uint32)))
    return r if not r.is_empty() else m


def main(out):
    stl, lay = os.path.join(out, "renksiz_STL"), os.path.join(out, "_katman")
    for d in (stl, lay):
        os.makedirs(d, exist_ok=True)
    parts, paint, base = build()
    st, txt = stand(parts["1_alt_govde"])
    parts[STAND] = st
    paint[STAND] = [("yazi", txt - box(SX0 - 1, SX1 + 1, -SW / 2 - 0.02, SW, -99, 99))]
    base[STAND] = "stand"
    half = box(-20, 220, -60, 0, -60, 90)
    for n in NAMES + [STAND]:
        m = parts[n]
        pm = m.transform(PRINT[n])
        bb = pm.bounding_box()
        pm = clean(pm.simplify(0.004).translate([0, 0, -bb[2]]))
        bb = pm.bounding_box()
        print(f"{n}: hacim={pm.volume():.0f} parca={len(pm.decompose())} "
              f"boyut={[round(bb[i + 3] - bb[i], 1) for i in range(3)]} zmin={bb[2]:.3f}")
        write_stl(pm, os.path.join(stl, f"{n}.stl"))
        for col, lm in layers(m, paint[n], base[n]).items():
            write_stl(lm, os.path.join(lay, f"{n}__{col}.stl"))
        write_stl(m - half, os.path.join(lay, f"kesit__{n}.stl"))
    # renkli modelde iki ust yapi arasindaki 0,2 mm ayrim parlak gorunmesin
    write_stl(sym(103.89, 104.11, 11.9, 10.55, SEAM, TOP - 0.05), os.path.join(lay, "dolgu.stl"))
    json.dump({"names": NAMES, "stand": STAND, "explode": EXPLODE, "L": L},
              open(os.path.join(lay, "yerlesim.json"), "w"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
