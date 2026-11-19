"""House style + icon helpers for the slide diagrams.

Style follows the `scientific-figure-making` skill from
github.com/ChenLiu-1996/figures4papers (PALETTE, apply_publication_style,
finalize_figure). Diagrams are drawn at true slide size, in millimetres, so
font sizes in points are what the audience sees.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import (  # noqa: E402
    Arc, Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle, Wedge,
)

# --- palette (figures4papers house palette) --------------------------------
PALETTE = {
    "blue_main": "#0F4D92",
    "blue_secondary": "#3775BA",
    "green_1": "#DDF3DE", "green_2": "#AADCA9", "green_3": "#8BCF8B",
    "red_1": "#F6CFCB", "red_2": "#E9A6A1", "red_strong": "#B64342",
    "neutral": "#CFCECE", "highlight": "#FFD700",
    "teal": "#42949E", "violet": "#9A4D8E",
}
GRAY = {"g1": "#767676", "g2": "#4D4D4D", "g3": "#272727"}
GREEN_DARK = "#3C8A43"  # darker step of the green family, for readable text
WHITE = "#FFFFFF"
MM = 1 / 25.4


@dataclass(frozen=True)
class FigureStyle:
    font_size: float = 5.5
    axes_linewidth: float = 0.8
    use_tex: bool = False
    font_family: tuple[str, ...] = ("Arial", "DejaVu Sans", "sans-serif")


def apply_publication_style(style: FigureStyle | None = None) -> None:
    style = style or FigureStyle()
    plt.rcParams.update({
        "font.family": list(style.font_family),
        "font.size": style.font_size,
        "axes.spines.right": False,
        "axes.spines.top": False,
        "axes.linewidth": style.axes_linewidth,
        "legend.frameon": False,
        "text.usetex": style.use_tex,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,  # embed TrueType so Vietnamese glyphs stay text
    })


def create_canvas(w_mm: float, h_mm: float):
    fig = plt.figure(figsize=(w_mm * MM, h_mm * MM))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w_mm)
    ax.set_ylim(0, h_mm)
    ax.set_aspect("equal")
    ax.set_axis_off()
    return fig, ax


def finalize_figure(fig, out_path, formats=("pdf", "png"), dpi=300):
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    saved = []
    for fmt in formats:
        p = out.with_suffix("." + fmt)
        fig.savefig(p, dpi=dpi, facecolor="white")
        saved.append(p)
    plt.close(fig)
    return saved


# --- primitives --------------------------------------------------------------
def rbox(ax, x, y, w, h, r=0.6, fc=WHITE, ec=GRAY["g2"], lw=0.6, ls="-", z=3, alpha=1.0):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                       fc=fc, ec=ec, lw=lw, ls=ls, zorder=z, alpha=alpha)
    ax.add_patch(p)
    return p


def text(ax, x, y, s, size=5.5, color=GRAY["g3"], weight="normal", ha="center",
         va="center", z=8, bg=None, style="normal", rot=0, ls=1.15):
    kw = {}
    if bg:
        kw["bbox"] = dict(boxstyle="round,pad=0.18,rounding_size=0.4", fc=bg, ec="none")
    return ax.text(x, y, s, fontsize=size, color=color, fontweight=weight, ha=ha, va=va,
                   zorder=z, fontstyle=style, rotation=rot, linespacing=ls, **kw)


def caption(ax, x, y, title, sub=None, color=GRAY["g3"], size=5.6, sub_size=4.6, ha="center"):
    """Bold title with an optional grey sub-line, anchored at its top."""
    text(ax, x, y, title, size=size, color=color, weight="bold", ha=ha, va="top")
    if sub:
        text(ax, x, y - size * 0.42, sub, size=sub_size, color=GRAY["g1"], ha=ha, va="top")


def arrow(ax, p0, p1, color=GRAY["g2"], lw=0.7, style="-|>", ls="-", rad=0.0, ms=5, z=2,
          shrink=0.0):
    a = FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=ms, lw=lw, color=color,
                        linestyle=ls, connectionstyle=f"arc3,rad={rad}", shrinkA=shrink,
                        shrinkB=shrink, zorder=z, capstyle="round", joinstyle="round")
    ax.add_patch(a)
    return a


def line(ax, xs, ys, color=GRAY["g2"], lw=0.7, ls="-", z=2):
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, zorder=z, solid_capstyle="round")


def layer_box(ax, x, y, w, h, color, tint, title):
    rbox(ax, x, y, w, h, r=1.6, fc=tint, ec=color, lw=0.8, ls=(0, (3, 1.6)), z=0)
    text(ax, x + 1.6, y + h - 1.9, title, size=5.4, color=WHITE, weight="bold", ha="left",
         z=9, bg=color)


def pill(ax, x, y, s, color, size=4.6, fc=None):
    text(ax, x, y, s, size=size, color=WHITE if fc is None else color, weight="bold",
         bg=fc or color)


def badge(ax, x, y, n, color, r=1.15, size=4.6):
    ax.add_patch(Circle((x, y), r, fc=color, ec=WHITE, lw=0.5, zorder=9))
    text(ax, x, y - 0.05, str(n), size=size if n < 10 else size * 0.84, color=WHITE, weight="bold",
         z=10)


# --- icons (cx, cy = centre, s = nominal width in mm) -----------------------
def icon_chip(ax, cx, cy, s, title="ESP32", sub="DevKit V1"):
    b = s * 0.78
    n = 6
    pin = s * 0.11
    for i in range(n):
        t = -b * 0.36 + i * (b * 0.72 / (n - 1))
        for (x0, y0, x1, y1) in [
            (cx + t, cy + b / 2, cx + t, cy + b / 2 + pin),
            (cx + t, cy - b / 2, cx + t, cy - b / 2 - pin),
            (cx - b / 2, cy + t, cx - b / 2 - pin, cy + t),
            (cx + b / 2, cy + t, cx + b / 2 + pin, cy + t),
        ]:
            line(ax, [x0, x1], [y0, y1], color=GRAY["g1"], lw=1.0, z=3)
    rbox(ax, cx - b / 2, cy - b / 2, b, b, r=s * 0.06, fc=GRAY["g3"], ec=GRAY["g3"], z=4)
    i = b * 0.74
    rbox(ax, cx - i / 2, cy - i / 2, i, i, r=s * 0.04, fc="#3A3A3A", ec="#8A8A8A", lw=0.4, z=5)
    ax.add_patch(Circle((cx - i / 2 + s * 0.06, cy + i / 2 - s * 0.06), s * 0.022,
                        fc="#9A9A9A", ec="none", zorder=6))
    text(ax, cx, cy + s * 0.07, title, size=6.6, color=WHITE, weight="bold", z=7)
    text(ax, cx, cy - s * 0.13, sub, size=4.4, color="#D8D8D8", z=7)


def icon_dip(ax, cx, cy, w, h, label):
    for k in range(5):
        x = cx - w * 0.38 + k * (w * 0.76 / 4)
        for y0 in (cy + h / 2, cy - h / 2 - h * 0.2):
            ax.add_patch(Rectangle((x - w * 0.035, y0), w * 0.07, h * 0.2, fc="#A8A8A8",
                                   ec="none", zorder=3))
    rbox(ax, cx - w / 2, cy - h / 2, w, h, r=0.4, fc=GRAY["g2"], ec=GRAY["g3"], lw=0.5, z=4)
    ax.add_patch(Wedge((cx - w / 2, cy), h * 0.2, -90, 90, fc="#7C7C7C", ec="none", zorder=5))
    text(ax, cx + w * 0.04, cy, label, size=4.4, color=WHITE, weight="bold", z=6)


def icon_door_sensor(ax, cx, cy, s):
    w, h = s * 0.3, s * 0.62
    gap = s * 0.1
    # magnet (N/S halves)
    x0 = cx - gap / 2 - w
    ax.add_patch(Rectangle((x0, cy), w, h / 2, fc=PALETTE["red_strong"], ec=GRAY["g3"], lw=0.5, zorder=4))
    ax.add_patch(Rectangle((x0, cy - h / 2), w, h / 2, fc=PALETTE["blue_secondary"], ec=GRAY["g3"],
                           lw=0.5, zorder=4))
    text(ax, x0 + w / 2, cy + h / 4, "N", size=3.6, color=WHITE, weight="bold", z=5)
    text(ax, x0 + w / 2, cy - h / 4, "S", size=3.6, color=WHITE, weight="bold", z=5)
    # reed switch body
    x1 = cx + gap / 2
    rbox(ax, x1, cy - h / 2, w, h, r=0.4, fc=WHITE, ec=GRAY["g3"], lw=0.5, z=4)
    line(ax, [x1 + w / 2, x1 + w / 2], [cy - h * 0.3, cy - h * 0.02], color=GRAY["g2"], lw=0.5, z=5)
    line(ax, [x1 + w / 2, x1 + w / 2], [cy + h * 0.02, cy + h * 0.3], color=GRAY["g2"], lw=0.5, z=5)
    # field lines
    for d in (0.18, 0.3):
        ax.add_patch(Arc((cx, cy), gap * 0.9 + s * d, h * (0.5 + d), theta1=-40, theta2=40,
                         color=PALETTE["red_2"], lw=0.45, zorder=3))


def icon_ir_sensor(ax, cx, cy, s):
    w, h = s * 0.62, s * 0.36
    x0 = cx - w / 2 + s * 0.1
    rbox(ax, x0, cy - h / 2, w, h, r=h * 0.45, fc=GRAY["g2"], ec=GRAY["g3"], lw=0.5, z=4)
    for k in range(3):
        xx = x0 + w * (0.45 + k * 0.15)
        line(ax, [xx, xx], [cy - h / 2, cy + h / 2], color="#6A6A6A", lw=0.4, z=5)
    ax.add_patch(Circle((x0 + h * 0.4, cy), h * 0.3, fc=PALETTE["red_2"], ec=GRAY["g3"],
                        lw=0.4, zorder=5))
    for k, r in enumerate((0.22, 0.34, 0.46)):
        ax.add_patch(Arc((x0 + h * 0.2, cy), s * r, s * r * 1.15, theta1=140, theta2=220,
                         color=PALETTE["red_strong"], lw=0.55, zorder=4, alpha=1 - k * 0.25))
    line(ax, [x0 + w, x0 + w + s * 0.12], [cy, cy - s * 0.08], color=GRAY["g2"], lw=0.6)


def icon_keypad(ax, cx, cy, s):
    w, h = s * 0.82, s * 0.92
    rbox(ax, cx - w / 2, cy - h / 2, w, h, r=0.6, fc="#F2F2F2", ec=GRAY["g2"], lw=0.55, z=4)
    k = w * 0.16
    for i in range(4):
        for j in range(4):
            x = cx - w / 2 + w * 0.1 + i * (w * 0.8 - k) / 3
            y = cy - h / 2 + h * 0.09 + j * (h * 0.82 - k) / 3
            fc = PALETTE["red_1"] if i == 3 else WHITE
            rbox(ax, x, y, k, k, r=0.25, fc=fc, ec=GRAY["g1"], lw=0.35, z=5)


def icon_padlock(ax, cx, cy, s):
    bw, bh = s * 0.62, s * 0.46
    ax.add_patch(Arc((cx, cy + s * 0.04), s * 0.4, s * 0.56, theta1=0, theta2=180,
                     color=GRAY["g1"], lw=1.6, zorder=3))
    line(ax, [cx - s * 0.2, cx - s * 0.2], [cy + s * 0.04, cy - s * 0.05], color=GRAY["g1"], lw=1.6)
    line(ax, [cx + s * 0.2, cx + s * 0.2], [cy + s * 0.04, cy - s * 0.05], color=GRAY["g1"], lw=1.6)
    rbox(ax, cx - bw / 2, cy - s * 0.42, bw, bh, r=0.6, fc=PALETTE["highlight"], ec=GRAY["g3"],
         lw=0.55, z=4)
    ax.add_patch(Circle((cx, cy - s * 0.17), s * 0.065, fc=GRAY["g3"], ec="none", zorder=5))
    ax.add_patch(Rectangle((cx - s * 0.025, cy - s * 0.31), s * 0.05, s * 0.13, fc=GRAY["g3"],
                           ec="none", zorder=5))


def icon_lcd(ax, cx, cy, s):
    w, h = s, s * 0.56
    rbox(ax, cx - w / 2, cy - h / 2, w, h, r=0.5, fc=GRAY["g2"], ec=GRAY["g3"], lw=0.5, z=4)
    iw, ih = w * 0.84, h * 0.7
    ax.add_patch(Rectangle((cx - iw / 2, cy - ih / 2), iw, ih, fc=PALETTE["green_2"],
                           ec="none", zorder=5))
    for r, frac in enumerate((0.8, 0.55, 0.7, 0.4)):
        y = cy + ih / 2 - ih * (0.2 + r * 0.2)
        line(ax, [cx - iw * 0.42, cx - iw * 0.42 + iw * 0.84 * frac], [y, y], color="#2F6B34",
             lw=0.55, z=6)


def icon_buzzer(ax, cx, cy, s):
    ax.add_patch(Circle((cx - s * 0.1, cy), s * 0.26, fc=GRAY["g3"], ec=GRAY["g3"], zorder=4))
    ax.add_patch(Circle((cx - s * 0.1, cy), s * 0.08, fc="#8A8A8A", ec="none", zorder=5))
    for k, r in enumerate((0.42, 0.62)):
        ax.add_patch(Arc((cx - s * 0.1, cy), s * r * 1.2, s * r * 1.2, theta1=-40, theta2=40,
                         color=GRAY["g2"], lw=0.6, zorder=4, alpha=1 - k * 0.35))


def icon_led(ax, cx, cy, s):
    w = s * 0.62
    rbox(ax, cx - w / 2, cy - w / 2, w, w, r=0.5, fc="#F2F2F2", ec=GRAY["g2"], lw=0.5, z=4)
    cols = [PALETTE["red_strong"], GREEN_DARK, PALETTE["blue_secondary"], PALETTE["highlight"]]
    for k, c in enumerate(cols):
        x = cx + (-1 if k % 2 == 0 else 1) * w * 0.22
        y = cy + (1 if k < 2 else -1) * w * 0.22
        ax.add_patch(Circle((x, y), w * 0.15, fc=c, ec=GRAY["g3"], lw=0.3, zorder=5))


def icon_router(ax, cx, cy, s, color=PALETTE["teal"]):
    w, h = s, s * 0.34
    for sx in (-1, 1):
        line(ax, [cx + sx * w * 0.32, cx + sx * w * 0.4], [cy + h / 2, cy + h / 2 + s * 0.34],
             color=GRAY["g2"], lw=1.2, z=3)
    rbox(ax, cx - w / 2, cy - h / 2, w, h, r=0.8, fc=color, ec="#2B6A72", lw=0.6, z=4)
    for k in range(4):
        ax.add_patch(Circle((cx - w * 0.3 + k * w * 0.12, cy), s * 0.03, fc=PALETTE["green_2"],
                            ec="none", zorder=5))
    for k, r in enumerate((0.2, 0.36, 0.52)):
        ax.add_patch(Arc((cx, cy + h / 2 + s * 0.05), s * r, s * r, theta1=50, theta2=130,
                         color=color, lw=0.8, zorder=3, alpha=1 - k * 0.22))
    ax.add_patch(Circle((cx, cy + h / 2 + s * 0.05), s * 0.025, fc=color, ec="none", zorder=3))


def icon_cloud(ax, cx, cy, s, label="MQTT", sub="BROKER", label_size=8.2):
    u = s / 2
    shapes = [
        Circle((cx - u * 0.48, cy - u * 0.05), u * 0.36),
        Circle((cx - u * 0.08, cy + u * 0.22), u * 0.46),
        Circle((cx + u * 0.42, cy + u * 0.02), u * 0.38),
        FancyBboxPatch((cx - u * 0.84, cy - u * 0.42), u * 1.68, u * 0.52,
                       boxstyle=f"round,pad=0,rounding_size={u * 0.22}"),
    ]
    import copy
    for sh in shapes:
        a = copy.copy(sh)
        a.set(fc=WHITE, ec=GRAY["g3"], lw=1.6, zorder=3)
        ax.add_patch(a)
    for sh in shapes:
        b = copy.copy(sh)
        b.set(fc=WHITE, ec="none", zorder=3.5)
        ax.add_patch(b)
    text(ax, cx, cy + u * 0.02, label, size=label_size, color=GRAY["g3"], weight="bold", z=6)
    text(ax, cx, cy - u * 0.28, sub, size=3.8, color=GRAY["g2"], weight="bold", z=6)


def icon_server(ax, cx, cy, w, h, color=PALETTE["blue_main"]):
    rbox(ax, cx - w / 2 + w * 0.08, cy - h / 2 - h * 0.02, w, h, r=0.6, fc="#0A3566", ec="none", z=3)
    rbox(ax, cx - w / 2, cy - h / 2, w, h, r=0.6, fc=color, ec="#0A3566", lw=0.6, z=4)
    for k in range(5):
        y = cy + h * 0.32 - k * h * 0.15
        ax.add_patch(Rectangle((cx - w * 0.34, y - h * 0.03), w * 0.5, h * 0.06,
                               fc=PALETTE["blue_secondary"], ec="none", zorder=5))
        ax.add_patch(Circle((cx + w * 0.28, y), w * 0.05, fc=PALETTE["green_2"], ec="none", zorder=5))
    ax.add_patch(Rectangle((cx - w * 0.34, cy - h * 0.4), w * 0.68, h * 0.03,
                           fc=PALETTE["blue_secondary"], ec="none", zorder=5))


def _cylinder(ax, cx, cy, w, h, fc, top, ec=GRAY["g2"], z=4):
    eh = w * 0.32
    ax.add_patch(Ellipse((cx, cy - h / 2), w, eh, fc=fc, ec=ec, lw=0.55, zorder=z))
    ax.add_patch(Rectangle((cx - w / 2, cy - h / 2), w, h, fc=fc, ec="none", zorder=z + 0.1))
    line(ax, [cx - w / 2, cx - w / 2], [cy - h / 2, cy + h / 2], color=ec, lw=0.55, z=z + 0.2)
    line(ax, [cx + w / 2, cx + w / 2], [cy - h / 2, cy + h / 2], color=ec, lw=0.55, z=z + 0.2)
    ax.add_patch(Arc((cx, cy), w, eh, theta1=180, theta2=360, color=ec, lw=0.45, zorder=z + 0.2))
    ax.add_patch(Ellipse((cx, cy + h / 2), w, eh, fc=top, ec=ec, lw=0.55, zorder=z + 0.3))


def icon_database(ax, cx, cy, s, n=2):
    w, h = s * 0.62, s * 0.55
    if n == 2:
        _cylinder(ax, cx + s * 0.2, cy + s * 0.12, w, h, PALETTE["green_2"], PALETTE["green_1"], z=3)
        _cylinder(ax, cx - s * 0.12, cy - s * 0.06, w, h, PALETTE["green_3"], PALETTE["green_1"], z=4)
    else:
        _cylinder(ax, cx, cy, w, h, PALETTE["green_3"], PALETTE["green_1"])


def icon_envelope(ax, cx, cy, s, fc=WHITE, ec=GRAY["g2"], notify=False):
    w, h = s, s * 0.64
    rbox(ax, cx - w / 2, cy - h / 2, w, h, r=0.5, fc=fc, ec=ec, lw=0.6, z=4)
    line(ax, [cx - w / 2 + 0.3, cx, cx + w / 2 - 0.3], [cy + h / 2 - 0.3, cy - h * 0.06, cy + h / 2 - 0.3],
         color=ec, lw=0.6, z=5)
    line(ax, [cx - w / 2 + 0.3, cx - w * 0.14], [cy - h / 2 + 0.3, cy + h * 0.06], color=ec, lw=0.45, z=5)
    line(ax, [cx + w / 2 - 0.3, cx + w * 0.14], [cy - h / 2 + 0.3, cy + h * 0.06], color=ec, lw=0.45, z=5)
    if notify:
        ax.add_patch(Circle((cx + w / 2, cy + h / 2), s * 0.15, fc=PALETTE["red_strong"], ec=WHITE,
                            lw=0.5, zorder=6))
        text(ax, cx + w / 2, cy + h / 2 - 0.05, "1", size=4.2, color=WHITE, weight="bold", z=7)


def icon_monitor(ax, cx, cy, s, kind="form"):
    w, h = s, s * 0.62
    y0 = cy - h / 2 + s * 0.12
    ax.add_patch(Polygon([(cx - s * 0.08, y0), (cx + s * 0.08, y0), (cx + s * 0.12, y0 - s * 0.14),
                          (cx - s * 0.12, y0 - s * 0.14)], fc=GRAY["g2"], ec="none", zorder=3))
    rbox(ax, cx - s * 0.22, y0 - s * 0.17, s * 0.44, s * 0.04, r=0.2, fc=GRAY["g2"], ec="none", z=3)
    rbox(ax, cx - w / 2, y0, w, h, r=0.5, fc=GRAY["g3"], ec=GRAY["g3"], z=4)
    iw, ih = w * 0.88, h * 0.82
    sx, sy = cx - iw / 2, y0 + (h - ih) / 2
    ax.add_patch(Rectangle((sx, sy), iw, ih, fc=WHITE, ec="none", zorder=5))
    ax.add_patch(Rectangle((sx, sy + ih * 0.84), iw, ih * 0.16, fc=PALETTE["violet"], ec="none", zorder=6))
    if kind == "form":
        for k in range(3):
            y = sy + ih * (0.62 - k * 0.2)
            rbox(ax, sx + iw * 0.12, y, iw * 0.76, ih * 0.11, r=0.15, fc="#EFEFEF", ec=GRAY["g1"],
                 lw=0.3, z=6)
        rbox(ax, sx + iw * 0.55, sy + ih * 0.06, iw * 0.33, ih * 0.12, r=0.15, fc=PALETTE["blue_main"],
             ec="none", z=6)
    else:
        bars = [0.35, 0.6, 0.45, 0.72]
        cols = [PALETTE["blue_main"], PALETTE["green_3"], PALETTE["red_strong"], PALETTE["teal"]]
        for k, (b, c) in enumerate(zip(bars, cols)):
            ax.add_patch(Rectangle((sx + iw * (0.12 + k * 0.2), sy + ih * 0.1), iw * 0.13,
                                   ih * 0.7 * b, fc=c, ec="none", zorder=6))


def icon_phone(ax, cx, cy, s, ls="-", ec=GRAY["g3"]):
    w, h = s * 0.5, s
    rbox(ax, cx - w / 2, cy - h / 2, w, h, r=0.9, fc=ec if ls == "-" else WHITE, ec=ec, lw=0.7,
         ls=ls, z=4)
    iw, ih = w * 0.8, h * 0.74
    ax.add_patch(Rectangle((cx - iw / 2, cy - ih / 2 + h * 0.03), iw, ih,
                           fc=WHITE if ls == "-" else "#F4F4F4", ec="none", zorder=5))
    for k in range(3):
        y = cy + ih * 0.3 - k * ih * 0.2
        line(ax, [cx - iw * 0.32, cx + iw * (0.32 - 0.12 * k)], [y, y], color=PALETTE["green_3"],
             lw=0.9, z=6)
    ax.add_patch(Circle((cx, cy - h * 0.42), s * 0.035, fc=GRAY["g1"], ec="none", zorder=6))


def icon_bolt(ax, cx, cy, s):
    pts = [(0.1, 0.5), (-0.22, 0.02), (-0.02, 0.02), (-0.12, -0.5), (0.22, 0.06), (0.02, 0.06)]
    ax.add_patch(Polygon([(cx + x * s, cy + y * s) for x, y in pts], fc=PALETTE["highlight"],
                         ec=GRAY["g3"], lw=0.5, zorder=4))


def icon_person(ax, cx, cy, s, color, cap=None):
    ax.add_patch(Wedge((cx, cy - s * 0.48), s * 0.42, 0, 180, fc=color, ec="none", zorder=4))
    ax.add_patch(Circle((cx, cy + s * 0.12), s * 0.22, fc=color, ec=WHITE, lw=0.6, zorder=5))
    if cap:
        ax.add_patch(Wedge((cx, cy + s * 0.2), s * 0.24, 0, 180, fc=cap, ec="none", zorder=6))
        ax.add_patch(Rectangle((cx, cy + s * 0.18), s * 0.32, s * 0.05, fc=cap, ec="none", zorder=6))


def icon_parcel(ax, cx, cy, s):
    rbox(ax, cx - s / 2, cy - s / 2, s, s * 0.82, r=0.25, fc="#C8955A", ec="#7A5530", lw=0.5, z=6)
    ax.add_patch(Rectangle((cx - s * 0.08, cy - s / 2), s * 0.16, s * 0.82, fc="#E9D3B0", ec="none",
                           zorder=7))


def icon_locker(ax, cx, cy, s):
    w, h = s, s * 1.0
    x0, y0 = cx - w / 2, cy - h / 2
    rbox(ax, x0, y0, w, h, r=0.7, fc="#DCE6F2", ec=GRAY["g2"], lw=0.6, z=4)
    dw, dh = w * 0.3, h * 0.42
    for i in range(2):
        for j in range(2):
            x = x0 + w * 0.05 + i * (dw + w * 0.03)
            y = y0 + h * 0.05 + j * (dh + h * 0.04)
            rbox(ax, x, y, dw, dh, r=0.3, fc=WHITE, ec=GRAY["g1"], lw=0.45, z=5)
            line(ax, [x + dw * 0.78, x + dw * 0.78], [y + dh * 0.38, y + dh * 0.62], color=GRAY["g2"],
                 lw=0.7, z=6)
    px = x0 + w * 0.72
    ax.add_patch(Rectangle((px, y0 + h * 0.62), w * 0.23, h * 0.18, fc=PALETTE["green_2"],
                           ec=GRAY["g2"], lw=0.35, zorder=5))
    for i in range(3):
        for j in range(3):
            ax.add_patch(Rectangle((px + w * 0.02 + i * w * 0.07, y0 + h * 0.18 + j * h * 0.11),
                                   w * 0.05, h * 0.07, fc=WHITE, ec=GRAY["g1"], lw=0.3, zorder=5))
