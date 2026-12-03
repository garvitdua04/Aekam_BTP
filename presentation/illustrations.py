"""
Original illustrations for the introductory slides.

    python -m presentation.illustrations   ->  presentation/figures/intro_*.png

Every axis is in inches and every figure is placed 1:1 on its slide, so font sizes here
are the real sizes on the slide. The topology figures are drawn from src.layout (the
actual v2 testbed), not by hand.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
from matplotlib.transforms import Affine2D

from src.layout import build_topology

OUT = Path(__file__).resolve().parent / "figures"

NAVY, INK, MUTED = "#14213D", "#191919", "#5F6670"
BLUE, ORANGE, TEAL = "#257DE0", "#F47230", "#008F74"
AMBER, RED, TRACK = "#F2A600", "#D63B3B", "#9AA3AE"
CARD, ICE, WHITE = "#EEF3FA", "#CADCFC", "#FFFFFF"
PURPLE = "#7A4FC9"

plt.rcParams["font.family"] = ["Calibri", "DejaVu Sans"]


# ---------------------------------------------------------------- primitives
def canvas(w, h, face="white"):
    fig = plt.figure(figsize=(w, h), facecolor=face)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=240, facecolor=fig.get_facecolor())
    plt.close(fig)


def rbox(ax, x, y, w, h, fc, ec="none", r=0.06, lw=1.2, z=2, **kw):
    p = FancyBboxPatch((x + r, y + r), w - 2 * r, h - 2 * r, boxstyle=f"round,pad={r}",
                       fc=fc, ec=ec, lw=lw, zorder=z, **kw)
    ax.add_patch(p)
    return p


def arrow(ax, p, q, color=INK, lw=1.8, ms=13, z=5, ls="-", rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=ms, color=color, lw=lw,
                                 linestyle=ls, shrinkA=0, shrinkB=0, zorder=z,
                                 connectionstyle=f"arc3,rad={rad}"))


def label(ax, x, y, s, size=12, color=INK, ha="center", va="center", bold=False, z=9):
    ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, zorder=z,
            fontweight="bold" if bold else "normal", linespacing=1.15)


def num(ax, x, y, s, color=NAVY, r=0.15, size=12):
    ax.add_patch(Circle((x, y), r, fc=color, ec=WHITE, lw=1.3, zorder=20))
    ax.text(x, y - 0.008, str(s), color=WHITE, fontsize=size, fontweight="bold", ha="center",
            va="center", zorder=21)


def leader(ax, tip, txt, s, ha="left", size=12):
    ax.plot([tip[0], txt[0]], [tip[1], txt[1]], color=MUTED, lw=1, zorder=8)
    ax.add_patch(Circle(tip, 0.03, fc=MUTED, ec="none", zorder=9))
    label(ax, txt[0] + (0.06 if ha == "left" else -0.06), txt[1], s, size=size, ha=ha)


def vehicle(ax, x, y, heading=0, s=0.36, color=BLUE, loaded=True, z=10):
    """Top view of an OHT; `heading` in degrees, 0 = east."""
    t = Affine2D().rotate_deg(heading).translate(x, y) + ax.transData
    w, h = s, s * 0.66
    ax.add_patch(FancyBboxPatch((-w / 2 + .03, -h / 2 + .03), w - .06, h - .06, boxstyle="round,pad=0.03",
                                fc=color, ec=WHITE, lw=1.1, transform=t, zorder=z))
    if loaded:
        q = h * 0.56
        ax.add_patch(Rectangle((-w * 0.28, -q / 2), q, q, fc=AMBER, ec=WHITE, lw=0.7, transform=t, zorder=z + 1))
    ax.add_patch(Polygon([(w * .22, -h * .24), (w * .42, 0), (w * .22, h * .24)], fc=WHITE, ec="none",
                         transform=t, zorder=z + 1))


def burst(ax, x, y, r=0.26, color=RED, z=14):
    import math
    pts = [((r if k % 2 == 0 else r * .55) * math.cos(math.pi * k / 9 + .2) + x,
            (r if k % 2 == 0 else r * .55) * math.sin(math.pi * k / 9 + .2) + y) for k in range(18)]
    ax.add_patch(Polygon(pts, fc=color, ec=WHITE, lw=1.2, zorder=z))
    ax.text(x, y - 0.01, "!", color=WHITE, fontsize=r * 56, fontweight="bold", ha="center", va="center", zorder=z + 1)


def foup_side(ax, x, y, w=0.6, z=6, wafers=5):
    """Small side view of a FOUP, (x, y) = bottom centre."""
    h = w * 0.86
    rbox(ax, x - w / 2, y, w, h, AMBER, ec="#B97F00", r=min(.05, w * .1), z=z)
    for i in range(wafers):
        yy = y + h * (0.2 + 0.6 * i / max(1, wafers - 1))
        ax.plot([x - w * .33, x + w * .33], [yy, yy], color=WHITE, lw=1.3, zorder=z + 1)
    ax.add_patch(Rectangle((x - w * .2, y + h), w * .4, w * .09, fc="#B97F00", ec="none", zorder=z))
    return y + h + w * .09


def oht_side(ax, x, ytrack, w=0.95, drop=0.0, foup=True, fw=0.6, z=6, color=BLUE):
    """Side view of an OHT hanging from a track at height ytrack; hoist lowered by `drop`."""
    for dx in (-w * .28, w * .28):
        ax.add_patch(Circle((x + dx, ytrack + .09), .06, fc=NAVY, ec=WHITE, lw=.8, zorder=z + 1))
        ax.plot([x + dx, x + dx], [ytrack + .06, ytrack - .12], color=NAVY, lw=2.4, zorder=z)
    rbox(ax, x - w / 2, ytrack - .42, w, .32, color, z=z + 1)
    top = ytrack - .42
    grip = top - .12 - drop
    for dx in (-.14, .14):
        ax.plot([x + dx, x + dx], [top, grip], color=MUTED, lw=1.5, zorder=z)
    ax.add_patch(Rectangle((x - .2, grip - .05), .4, .07, fc=NAVY, ec="none", zorder=z + 2))
    if foup:
        fh = fw * .95
        foup_side(ax, x, grip - .05 - fh, fw, z=z)
    return grip


# ---------------------------------------------------------------- slide 2: process in a nutshell
def process():
    W, H = 12.13, 2.75
    fig, ax = canvas(W, H)
    names = ["Deposit film", "Lithography", "Etch", "Dope", "Polish", "Inspect"]
    subs = ["add a thin layer", "print the pattern", "remove exposed film", "implant ions", "flatten the surface",
            "measure, find defects"]
    tw, gap = 1.68, 0.41
    SUB, FILM, RES = "#8C96A3", "#5AA0EC", "#E58FB0"
    for i, (nm, sb) in enumerate(zip(names, subs)):
        x = i * (tw + gap)
        rbox(ax, x, 0.95, tw, 1.75, CARD, r=.08)
        cx, b = x + tw / 2, 1.12
        L, w = x + .22, tw - .44
        ax.add_patch(Rectangle((L, b), w, .34, fc=SUB, ec="none", zorder=3))
        fy = b + .34
        def film(top_h, col, y0, cut=True):
            if not cut:
                ax.add_patch(Rectangle((L, y0), w, top_h, fc=col, ec="none", zorder=3)); return
            for a, c in ((0, .28), (.44, .62), (.78, 1)):
                ax.add_patch(Rectangle((L + a * w, y0), (c - a) * w, top_h, fc=col, ec="none", zorder=3))
        if i == 0:
            film(.16, FILM, fy, cut=False)
            for dx, dy in ((.1, .5), (.3, .75), (.5, .45), (.7, .8), (.88, .55), (.2, .95), (.6, 1.0)):
                ax.add_patch(Circle((L + dx * w, fy + dy), .04, fc=FILM, ec="none", zorder=4))
                arrow(ax, (L + dx * w, fy + dy - .05), (L + dx * w, fy + dy - .2), FILM, 1, 6)
        elif i == 1:
            film(.16, FILM, fy, cut=False)
            film(.12, RES, fy + .16, cut=False)
            for a, c in ((0, .28), (.44, .62), (.78, 1)):
                ax.add_patch(Rectangle((L + a * w, fy + .72), (c - a) * w, .07, fc=NAVY, ec="none", zorder=4))
            for dx in (.36, .70):
                ax.add_patch(Rectangle((L + (dx - .08) * w, fy + .28), .16 * w, .78, fc="#FFD34D", alpha=.75, ec="none", zorder=3))
        elif i == 2:
            film(.16, FILM, fy)
            film(.12, RES, fy + .16)
            for dx in (.36, .70):
                arrow(ax, (L + dx * w, fy + .95), (L + dx * w, fy + .05), TEAL, 2, 11)
        elif i == 3:
            film(.16, FILM, fy)
            for dx in (.36, .70):
                ax.add_patch(Rectangle((L + (dx - .08) * w, fy - .13), .16 * w, .13, fc=ORANGE, ec="none", zorder=4))
                for k in (-.04, .04):
                    arrow(ax, (L + (dx + k) * w, fy + .95), (L + (dx + k) * w, fy + .03), ORANGE, 1.3, 8)
        elif i == 4:
            film(.16, FILM, fy)
            for dx in (.36, .70):
                ax.add_patch(Rectangle((L + (dx - .08) * w, fy - .13), .16 * w, .13, fc=ORANGE, ec="none", zorder=4))
                ax.add_patch(Rectangle((L + (dx - .08) * w, fy), .16 * w, .16, fc=AMBER, ec="none", zorder=4))
            ax.add_patch(Rectangle((L + .05, fy + .2), w - .1, .14, fc=NAVY, ec="none", zorder=4))
            ax.add_patch(Rectangle((cx - .05, fy + .34), .1, .3, fc=NAVY, ec="none", zorder=4))
            arrow(ax, (cx - .33, fy + .66), (cx + .33, fy + .66), MUTED, 1.6, 10, rad=-.5)
        else:
            film(.16, FILM, fy)
            for dx in (.36, .70):
                ax.add_patch(Rectangle((L + (dx - .08) * w, fy - .13), .16 * w, .13, fc=ORANGE, ec="none", zorder=4))
                ax.add_patch(Rectangle((L + (dx - .08) * w, fy), .16 * w, .16, fc=AMBER, ec="none", zorder=4))
            ax.add_patch(Circle((cx, fy + .64), .24, fc=WHITE, ec=NAVY, lw=2.6, zorder=5))
            ax.plot([cx + .17, cx + .4], [fy + .81, fy + 1.04], color=NAVY, lw=4, zorder=4, solid_capstyle="round")
            ax.plot([cx - .1, cx - .02, cx + .12], [fy + .64, fy + .55, fy + .73], color=TEAL, lw=2.6, zorder=6)
        label(ax, cx, .71, nm, 15, NAVY, bold=True, va='baseline')
        label(ax, cx, .48, sb, 12, MUTED, va='baseline')
        if i < 5:
            arrow(ax, (x + tw + .05, 1.8), (x + tw + gap - .05, 1.8), AMBER, 3.2, 17)
    # loop back
    xe, xs = 5 * (tw + gap) + tw / 2, tw / 2
    ax.plot([xe, xe, xs], [.36, .13, .13], color=AMBER, lw=3.2, zorder=3, solid_joinstyle="round")
    arrow(ax, (xs, .13), (xs, .38), AMBER, 3.2, 17)
    ax.text(W / 2, .13, "  repeated layer after layer: every arrow is a move between machines  ", fontsize=13,
            color=NAVY, fontweight="bold", ha="center", va="center", zorder=9,
            bbox=dict(fc=WHITE, ec="none", pad=1.5))
    save(fig, "intro_process")


# ---------------------------------------------------------------- slide 3: FOUP, OHT, path, collision
def foup_oht_path():
    W, H = 12.13, 5.35
    fig, ax = canvas(W, H)
    # panel backgrounds
    rbox(ax, 0, 2.95, 5.0, 2.4, CARD, r=.08, z=0)
    rbox(ax, 5.2, 2.95, 6.93, 2.4, CARD, r=.08, z=0)
    rbox(ax, 0, 0, 12.13, 2.78, CARD, r=.08, z=0)

    # -- FOUP
    label(ax, .18, 5.12, "FOUP: the sealed wafer carrier", 15, NAVY, ha="left", bold=True)
    x, y, w, h = 1.55, 3.14, 1.75, 1.42
    rbox(ax, x, y, w, h, "#FBE3AE", ec="#B97F00", r=.1, lw=2, z=3)
    for i in range(9):
        yy = y + .2 + i * .125
        ax.add_patch(Ellipse((x + w / 2, yy), w * .78, .075, fc="#7FA9D6", ec=WHITE, lw=.8, zorder=4))
    ax.add_patch(Rectangle((x + w / 2 - .13, y + h), .26, .09, fc="#B97F00", zorder=4))
    ax.add_patch(Rectangle((x + w / 2 - .38, y + h + .09), .76, .08, fc="#B97F00", zorder=4))
    ax.add_patch(Rectangle((x + w - .02, y + .08), .1, h - .16, fc="#B97F00", ec="none", zorder=4))
    leader(ax, (x + w / 2 + .3, y + h + .13), (3.6, 4.74), "top flange,\ngripped by hoist", size=12)
    leader(ax, (x + w + .05, y + .88), (3.6, 4.08), "front door, opens\nonly at a tool", size=12)
    leader(ax, (x + w * .74, y + .32), (3.6, 3.4), "up to 25 wafers\n(300 mm)", size=12)
    leader(ax, (x + .04, y + .75), (1.28, 3.9), "clean air\ninside", ha="right", size=12)

    # -- OHT
    label(ax, 5.38, 5.12, "OHT: the vehicle that carries it", 15, NAVY, ha="left", bold=True)
    ty = 4.72
    ax.add_patch(Rectangle((5.45, ty), 6.4, .08, fc=TRACK, ec="none", zorder=4))
    oht_side(ax, 6.1, ty + .03, fw=.58)
    arrow(ax, (6.66, 4.43), (7.3, 4.43), BLUE, 2.4, 14)
    label(ax, 6.55, 3.9, "travels along the\nceiling track", 12, MUTED, ha="left")
    oht_side(ax, 9.55, ty + .03, drop=.42, fw=.5)
    # tool + load port
    ax.add_patch(Rectangle((5.45, 3.08), 6.4, .035, fc=MUTED, ec="none", zorder=3))
    rbox(ax, 10.05, 3.11, 1.6, 1.12, "#C5CFDC", ec=MUTED, r=.05, z=3)
    label(ax, 10.85, 3.68, "process\ntool", 13, NAVY, bold=True)
    ax.add_patch(Rectangle((9.22, 3.11), .83, .16, fc=TEAL, ec="none", zorder=4))
    arrow(ax, (9.15, 4.12), (9.15, 3.4), BLUE, 2.0, 12)
    label(ax, 9.04, 3.82, "hoist lowers\nthe FOUP", 12, MUTED, ha="right")
    label(ax, 9.14, 3.2, "load port", 12, TEAL, ha="right", bold=True)

    # -- plan view: typical path + potential collision
    label(ax, .18, 2.55, "Seen from above: a typical delivery, and where it can go wrong", 15, NAVY, ha="left", bold=True)
    y1, yt = .62, 1.95
    def tr(pts):
        ax.plot(*zip(*pts), color="#C3CAD3", lw=9, zorder=1, solid_joinstyle="round", solid_capstyle="round")
    tr([(.6, y1), (11.5, y1)])
    for xa, xb in ((1.5, 3.2), (4.9, 6.6), (8.6, 10.3)):
        tr([(xa, y1), (xa, yt), (xb, yt), (xb, y1)])
    for xx in (1.0, 3.95, 7.5, 11.0):
        arrow(ax, (xx - .1, y1), (xx + .1, y1), WHITE, 1.6, 9, z=2)
    def port(px, py, s=""):
        ax.add_patch(Rectangle((px - .12, py - .12), .24, .24, fc=TEAL, ec=WHITE, lw=1.2, zorder=7))
    port(3.2, 1.42); port(6.6, 1.7); port(8.6, 1.62)
    ax.plot([3.2, 3.2, 8.6, 8.6], [1.2, y1 + .05, y1 + .05, 1.35], color=BLUE, lw=3, zorder=4)
    arrow(ax, (8.6, 1.2), (8.6, 1.48), BLUE, 3, 15)
    ax.plot([6.6, 6.6, 8.1], [1.2, y1 - .05, y1 - .05], color=ORANGE, lw=3, zorder=3, ls=(0, (3, 1.2)))
    arrow(ax, (10.1, y1 - .05), (10.95, y1 - .05), ORANGE, 3, 15)
    ax.plot([8.1, 10.2], [y1 - .05, y1 - .05], color=ORANGE, lw=3, zorder=3, ls=(0, (3, 1.2)))
    vehicle(ax, 5.55, y1, 0, .48)
    vehicle(ax, 6.6, 1.12, -90, .48, color=ORANGE)
    burst(ax, 6.6, y1, .25)
    label(ax, 3.4, 1.42, "pick-up", 12, TEAL, ha="left", bold=True)
    label(ax, 8.8, 1.62, "drop-off", 12, TEAL, ha="left", bold=True)
    label(ax, 5.55, 1.02, "vehicle A", 12, BLUE, bold=True)
    label(ax, 6.36, 1.3, "vehicle B", 12, ORANGE, ha="right", bold=True)
    label(ax, 6.6, .2, "both need this junction at the same moment: potential collision", 13, RED, bold=True)
    save(fig, "intro_foup_oht")


# ---------------------------------------------------------------- slide 4: AMHS components
def amhs():
    W, H = 6.95, 3.95
    fig, ax = canvas(W, H)
    rbox(ax, 0, 0, W, H, CARD, r=.08, z=0)
    # dispatch
    rbox(ax, 2.3, 3.22, 2.35, .56, NAVY, r=.07, z=5)
    label(ax, 3.475, 3.5, "Dispatch system", 14, WHITE, bold=True)
    # track (perspective: near + far)
    ty = 2.32
    ax.add_patch(Rectangle((.3, ty), 6.35, .09, fc=TRACK, ec="none", zorder=4))
    for xx in (.6, 2.55, 4.5, 6.35):
        ax.plot([xx, xx], [ty + .09, ty + .3], color=TRACK, lw=2.2, zorder=3)
    ax.plot([.3, 6.65], [ty + .3, ty + .3], color="#C3CAD3", lw=4, zorder=2)
    label(ax, 6.65, ty + .46, "ceiling", 12, MUTED, ha="right")
    oht_side(ax, 1.6, ty + .03, drop=.48, fw=.46)
    oht_side(ax, 3.6, ty + .03, fw=.46)
    arrow(ax, (4.16, 2.04), (4.62, 2.04), BLUE, 2.2, 13)
    oht_side(ax, 5.6, ty + .03, foup=False)
    for xx in (1.6, 3.6, 5.6):
        x0 = 2.6 if xx < 2 else (3.475 if xx < 4 else 4.35)
        ax.plot([x0, xx], [3.22, ty + .14], color=NAVY, lw=1.3, ls=(0, (3, 2)), zorder=6)
    # floor, tools, ports
    ax.add_patch(Rectangle((.2, .2), 6.55, .05, fc=MUTED, ec="none", zorder=3))
    label(ax, 6.65, .42, "fab floor", 12, MUTED, ha="right")
    for tx, nm, px, occupied in ((2.05, "Tool A", 1.22, False), (4.55, "Tool B", 3.72, True)):
        rbox(ax, tx, .25, 1.15, .98, "#C5CFDC", ec=MUTED, r=.05, z=3)
        label(ax, tx + .575, .74, nm, 14, NAVY, bold=True)
        ax.add_patch(Rectangle((px, .25), .83, .22, fc=TEAL, ec="none", zorder=4))
        if occupied:
            foup_side(ax, px + .42, .47, .46)
    num(ax, .36, ty + .045, 1)
    num(ax, 3.6 - .58, ty - .23, 2)
    num(ax, 1.06, .36, 3)
    num(ax, 2.3, 3.5, 4)
    save(fig, "intro_amhs")

    # OHT versus mobile robot
    for name, kind in (("intro_oht_constrained", "oht"), ("intro_amr_free", "amr")):
        fig, ax = canvas(1.9, 1.12, CARD)
        if kind == "oht":
            for pts in ([(.15, .28), (1.75, .28)], [(.15, .84), (1.75, .84)], [(.55, .28), (.55, .84)], [(1.35, .28), (1.35, .84)]):
                ax.plot(*zip(*pts), color="#B4BDC8", lw=7, solid_capstyle="round", zorder=1)
            ax.plot([.25, .55, .55, 1.35], [.28, .28, .84, .84], color=BLUE, lw=2.4, zorder=3)
            arrow(ax, (1.2, .84), (1.7, .84), BLUE, 2.4, 12)
            vehicle(ax, .3, .28, 0, .3, loaded=False)
        else:
            for a in range(0, 360, 45):
                import math
                c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
                arrow(ax, (.95 + .2 * c, .56 + .2 * s_), (.95 + (.62 if a % 180 == 0 else .46) * c, .56 + .46 * s_), MUTED, 1.7, 10)
            ax.add_patch(Circle((.95, .56), .16, fc=MUTED, ec=WHITE, lw=1.2, zorder=10))
        save(fig, name)


# ---------------------------------------------------------------- slides 5/6: real v2 graph
def _draw_graph(ax, g, tx, ty, keep, lw, arrows=True, arrow_every=3, ms=8, port=.12, fork=.07):
    for u, v in g.edges:
        if not (keep(u) and keep(v)):
            continue
        ax.plot([tx(u[0]), tx(v[0])], [ty(u[1]), ty(v[1])], color="#C3CAD3", lw=lw, zorder=1, solid_capstyle="round")
        if arrows and (u[0] + u[1]) % arrow_every == 0 and not any(
                g.nodes[k][a] for k in (u, v) for a in ("fork", "merge", "port")):
            dx, dy = v[0] - u[0], v[1] - u[1]
            mx, my = (tx(u[0]) + tx(v[0])) / 2, (ty(u[1]) + ty(v[1])) / 2
            arrow(ax, (mx - .07 * dx, my - .07 * dy), (mx + .09 * dx, my + .09 * dy), "#5F6670", .9, ms, z=2)
    for n in g.nodes:
        if not keep(n):
            continue
        if g.nodes[n]["port"]:
            ax.add_patch(Rectangle((tx(n[0]) - port / 2, ty(n[1]) - port / 2), port, port, fc=TEAL, ec=WHITE, lw=.8, zorder=6))
        elif g.nodes[n]["fork"]:
            ax.add_patch(Circle((tx(n[0]), ty(n[1])), fork, fc=ORANGE, ec=WHITE, lw=.8, zorder=6))


def topology_section():
    g = build_topology()
    W, H = 6.95, 5.2
    fig, ax = canvas(W, H)
    sc = .262
    tx = lambda x: .3 + sc * x
    ty = lambda y: .32 + sc * (y + .2) * .92
    keep = lambda n: n[0] <= 24 and n[1] >= 0
    _draw_graph(ax, g, tx, ty, keep, lw=6.5, arrow_every=2, port=.19, fork=.085)

    def route(path, color, off, ls="-", z=4, head=True):
        xs, ys = [tx(p[0]) + off for p in path], [ty(p[1]) + off for p in path]
        ax.plot(xs, ys, color=color, lw=2.6, ls=ls, zorder=z, solid_joinstyle="round")
        if head:
            arrow(ax, (xs[-2], ys[-2]), (xs[-1], ys[-1]), color, 2.6, 13, z=7)

    # routes computed on the real graph
    a = nx.shortest_path(g, (2, 9), (18, 9))
    b = nx.shortest_path(g, (10, 9), (23, 9))
    shared = [n for n in a if n in set(b)]
    ax.plot([tx(n[0]) for n in shared], [ty(n[1]) for n in shared], color="#F7B5B5", lw=17, zorder=0, solid_capstyle="round")
    route(a, BLUE, .035)
    route(b, PURPLE, -.035)
    label(ax, tx(2) - .13, ty(9), "A", 14, BLUE, ha="right", bold=True)
    label(ax, tx(10) - .13, ty(9), "B", 14, PURPLE, ha="right", bold=True)
    # numbered callouts (match the list on the slide)
    num(ax, tx(1), ty(6) + .22, 1)
    num(ax, tx(21.5), ty(2) + .23, 2)
    num(ax, tx(4) + .2, ty(4) - .22, 3)
    num(ax, tx(12.5), ty(16) + .22, 4)
    num(ax, tx(15) + .25, ty(14), 5)
    num(ax, tx(16.5), ty(6) + .27, 6, RED)
    print("route A cells", len(a) - 1, "route B", len(b) - 1, "shared cells", len(shared))
    save(fig, "intro_topology_section")


def topology_full():
    g = build_topology()
    W, H = 6.5, 4.15
    fig, ax = canvas(W, H)
    sc = .127
    tx = lambda x: .14 + sc * x
    ty = lambda y: .06 + sc * .98 * (y + 13)
    _draw_graph(ax, g, tx, ty, lambda n: True, lw=2.6, arrows=False, port=.1, fork=.048)
    save(fig, "intro_topology_full")


def graph_terms():
    W, H = 5.3, 2.0
    fig, ax = canvas(W, H, CARD)
    P = {"a": (.5, 1.35), "b": (1.6, 1.35), "c": (2.7, 1.35), "d": (3.8, 1.35), "e": (2.7, .45), "f": (3.8, .45), "g": (4.85, .45)}
    E = [("a", "b"), ("b", "c"), ("c", "d"), ("c", "e"), ("e", "f"), ("f", "g")]
    path = {("a", "b"), ("b", "c"), ("c", "e"), ("e", "f"), ("f", "g")}
    import math
    for u, v in E:
        (x1, y1), (x2, y2) = P[u], P[v]
        d = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / d, (y2 - y1) / d
        on = (u, v) in path
        arrow(ax, (x1 + .2 * ux, y1 + .2 * uy), (x2 - .2 * ux, y2 - .2 * uy), BLUE if on else TRACK, 3.4 if on else 2, 16 if on else 13)
    for k, (x, y) in P.items():
        on = k != "d"
        ax.add_patch(Circle((x, y), .17, fc=BLUE if on else WHITE, ec=BLUE if on else TRACK, lw=2, zorder=6))
    label(ax, .5, 1.72, "node", 14, NAVY, bold=True)
    label(ax, 1.05, 1.08, "edge", 14, NAVY, bold=True)
    label(ax, 2.7, 1.72, "fork", 14, ORANGE, bold=True)
    ax.add_patch(Circle(P["c"], .23, fc="none", ec=ORANGE, lw=2.4, zorder=7))
    label(ax, 1.35, .45, "path = all blue\nnodes, in order", 14, BLUE, bold=True)
    save(fig, "intro_graph_terms")


# ---------------------------------------------------------------- slide 7: four physical constraints
def challenges():
    W, H = 2.9, 2.75
    RAIL = "#4A5B7E"

    def tile():
        fig, ax = canvas(W, H, NAVY)
        return fig, ax

    def rail(ax, pts, color=RAIL):
        ax.plot(*zip(*pts), color=color, lw=15, zorder=1, solid_joinstyle="round", solid_capstyle="butt")

    # 1 no overtaking
    fig, ax = tile()
    rail(ax, [(0, 1.35), (W, 1.35)])
    for x in (.32, .86, 1.40):
        vehicle(ax, x, 1.35, 0, .46)
    vehicle(ax, 2.0, 1.35, 0, .5, color=RED)
    ax.plot([1.82, 2.18], [1.75, 2.11], color=RED, lw=5, zorder=12, solid_capstyle="round")
    ax.plot([1.82, 2.18], [2.11, 1.75], color=RED, lw=5, zorder=12, solid_capstyle="round")
    label(ax, 2.0, 2.4, "stalled", 14, WHITE, bold=True)
    label(ax, 1.45, .75, "everyone behind must wait", 14, ICE)
    arrow(ax, (2.4, 1.35), (2.85, 1.35), "#8FA3CC", 2, 12)
    save(fig, "intro_c1")

    # 2 congestion
    fig, ax = tile()
    rail(ax, [(0, 1.35), (W, 1.35)])
    rail(ax, [(1.6, 2.75), (1.6, 1.35)])
    rail(ax, [(1.6, 0), (1.6, 1.35)])
    ax.add_patch(Circle((1.6, 1.35), .62, fc=RED, alpha=.28, ec="none", zorder=2))
    ax.add_patch(Circle((1.6, 1.35), .4, fc=RED, alpha=.4, ec="none", zorder=2))
    for x in (.3, .86):
        vehicle(ax, x, 1.35, 0, .46)
    for y in (2.0, 2.52):
        vehicle(ax, 1.6, y, -90, .46, color=ORANGE)
    for y in (.7, .18):
        vehicle(ax, 1.6, y, 90, .46, color="#35C4A5")
    burst(ax, 1.6, 1.35, .27)
    label(ax, .72, 2.35, "one junction,\nthree queues", 14, ICE)
    arrow(ax, (2.2, 1.35), (2.8, 1.35), "#8FA3CC", 2, 12)
    save(fig, "intro_c2")

    # 3 turning
    fig, ax = tile()
    rail(ax, [(0, .65), (1.9, .65), (1.9, 2.75)])
    vehicle(ax, .45, .65, 0, .48)
    t = 1.9, .65
    vehicle(ax, 1.9, .65, 45, .5, color=ORANGE)
    vehicle(ax, 1.9, 2.1, 90, .48)
    for r in (.36, .48, .60):
        from matplotlib.patches import Arc
        ax.add_patch(Arc(t, 2 * r, 2 * r, theta1=-75, theta2=-15, color=ORANGE, lw=2.2, zorder=5))
    arrow(ax, (.78, .65), (1.3, .65), "#8FA3CC", 2, 12)
    label(ax, .82, 1.85, "straight cell\n1 tick", 14, ICE)
    label(ax, .82, 1.2, "90° turn: 2 ticks", 14, "#FFB38A", bold=True)
    save(fig, "intro_c3")

    # 4 dynamic conditions
    fig, ax = tile()
    rail(ax, [(0, .6), (W, .6)])
    rail(ax, [(0, 2.05), (W, 2.05)])
    rail(ax, [(.75, .6), (.75, 2.05)])
    rail(ax, [(2.2, .6), (2.2, 2.05)])
    vehicle(ax, .3, .6, 0, .44)
    ax.plot([.55, 2.2, 2.2], [.6, .6, 1.0], color="#8FB8F2", lw=2.6, ls=(0, (2, 1.4)), zorder=4)
    ax.plot([.75, .75, 2.1], [.68, 2.05, 2.05], color="#35C4A5", lw=3, zorder=4)
    arrow(ax, (2.0, 2.05), (2.45, 2.05), "#35C4A5", 3, 15)
    ax.add_patch(Rectangle((2.0, 1.14), .4, .32, fc=RED, ec=WHITE, lw=1.2, zorder=8))
    label(ax, 2.2, 1.3, "×", 20, WHITE, bold=True)
    label(ax, 1.47, 1.3, "track\nblocked", 14, "#FF9E9E", bold=True)
    ax.add_patch(Circle((2.62, 2.05), .17, fc=AMBER, ec=WHITE, lw=1.4, zorder=8))
    label(ax, 2.62, 2.045, "+", 18, WHITE, bold=True)
    label(ax, 2.78, 2.47, "new job", 14, "#FFD77A", ha="right", bold=True)
    label(ax, .12, 2.47, "re-plan", 14, "#6FE0C8", ha="left", bold=True)
    save(fig, "intro_c4")


# ---------------------------------------------------------------- slide 8: alone vs together
def coordination():
    W, H = 5.95, 2.6
    for name, together in (("intro_alone", False), ("intro_together", True)):
        fig, ax = canvas(W, H, CARD)
        y0, y1, xm = 1.12, 1.95, 3.2
        def rail(pts):
            ax.plot(*zip(*pts), color="#C3CAD3", lw=13, zorder=1, solid_joinstyle="round", solid_capstyle="butt")
        rail([(0, y0), (W, y0)])
        rail([(xm, 0), (xm, y0)])
        rail([(1.75, y0), (1.75, y1), (4.5, y1), (4.5, y0)])
        ax.add_patch(Circle((1.75, y0), .1, fc=ORANGE, ec=WHITE, lw=1, zorder=5))
        arrow(ax, (5.55, y0), (5.85, y0), WHITE, 2, 11, z=3)
        if not together:
            ax.add_patch(Circle((xm, y0), .42, fc=RED, alpha=.22, ec="none", zorder=2))
            for x in (.28, .8, 1.32, 2.14, 2.67):
                vehicle(ax, x, y0, 0, .48)
            for y in (.64, .08):
                vehicle(ax, xm, y, 90, .48, color=ORANGE)
            burst(ax, xm, y0, .24)
            vehicle(ax, 4.15, y0, 0, .48, color=ORANGE)
            label(ax, 3.12, y1 + .34, "the longer route stays empty", 14, MUTED)
            label(ax, 2.85, .4, "everyone meets\nat one junction", 14, RED, ha="right", bold=True)
        else:
            vehicle(ax, .45, y0, 0, .48)
            vehicle(ax, 1.75, 1.55, 90, .48, color=BLUE)
            for x in (2.6, 3.6):
                vehicle(ax, x, y1, 0, .48)
            vehicle(ax, 5.15, y0, 0, .48)
            vehicle(ax, xm, .45, 90, .48, color=ORANGE)
            vehicle(ax, 3.85, y0, 0, .48, color=ORANGE)
            label(ax, 3.12, y1 + .34, "blue vehicles accept a slightly longer route", 14, TEAL, bold=True)
            label(ax, 2.85, .4, "the junction\nkeeps moving", 14, TEAL, ha="right", bold=True)
        save(fig, name)


def build_all():
    process()
    foup_oht_path()
    amhs()
    topology_section()
    topology_full()
    graph_terms()
    challenges()
    coordination()


if __name__ == "__main__":
    build_all()
