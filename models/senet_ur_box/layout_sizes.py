"""Square size comparison, everything at one scale: the printed 30 mm coupon square against three
flip-top panel sizes with the same proportions, with a US quarter for reference.
-> output/size_compare.png"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

OUT = Path(__file__).resolve().parent / "output"
DIV, QUARTER = 2.0, 24.26
PRINTED = 30.0                      # clear opening of the coupon square that was picked
#          name, panel L, panel W, Senet pitch
OPTIONS = [("A  small", 240, 100, 23, "one piece"),
           ("B  medium", 290, 120, 28, "two halves"),
           ("C  large", 340, 140, 33, "two halves")]
TAN, CREAM, RED = "#ddd6c6", "#fbf8f0", "#b04a2a"


def square(ax, x, y, o, label, ec="#555555", lw=1.2):
    ax.add_patch(Rectangle((x - o / 2, y - o / 2), o, o, fc=CREAM, ec=ec, lw=lw))
    ax.add_patch(Circle((x, y), QUARTER / 2, fc="#c9ced3", ec="#6f7a84", lw=1, alpha=0.75))
    ax.text(x, y, "quarter", ha="center", va="center", fontsize=9)
    ax.text(x, y - 23, label, ha="center", va="top", fontsize=11)


def main():
    fig, (a, b) = plt.subplots(2, 1, figsize=(12, 15), height_ratios=[1, 3.6])
    a.set_title("One square, with a US quarter on it", fontsize=15)
    square(a, -120, 0, PRINTED, "the one you\nprinted: 30", RED, 3)
    for i, (n, ln, wd, s, _) in enumerate(OPTIONS):
        x = -62 + i * 82
        ur = (ln - wd) / 5
        square(a, x, 0, s - DIV, f"{n[0]} Senet\n{s - DIV:.0f}")
        square(a, x + 38, 0, ur - DIV, f"{n[0]} Ur\n{ur - DIV:.0f}")
    a.set_xlim(-145, 175); a.set_ylim(-40, 24)
    y = 0.0
    b.set_title("Whole Senet board, all at one scale", fontsize=15)
    for n, ln, wd, s, how in OPTIONS:
        y -= wd / 2
        b.add_patch(Rectangle((-ln / 2, y - wd / 2), ln, wd, fc=TAN, ec="black", lw=1.4))
        for r in (-1, 0, 1):
            for c in range(10):
                o = s - DIV
                b.add_patch(Rectangle((-4.5 * s + c * s - o / 2, y + r * s - o / 2), o, o, fc=CREAM, ec="#555555", lw=0.8))
        cx = -4.5 * s
        b.add_patch(Circle((cx, y + s), QUARTER / 2, fc="#c9ced3", ec="#6f7a84", lw=1))
        b.text(0, y + wd / 2 + 4, f"{n}: {ln} x {wd} mm, {how}", ha="center", va="bottom", fontsize=13)
        y -= wd / 2 + 26
        print(f"{n}: Senet {s - DIV:.0f}, Ur {(ln - wd) / 5 - DIV:.0f}, Ur border {(ln - 8 * (ln - wd) / 5) / 2:.1f}, "
              f"Senet margins {(ln - 10 * s) / 2:.1f} / {(wd - 3 * s) / 2:.1f}, area vs printed {((s - DIV) / PRINTED) ** 2:.0%}")
    b.set_xlim(-176, 176); b.set_ylim(y + 20, 18)
    for ax in (a, b):
        ax.set_aspect("equal"); ax.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / "size_compare.png", dpi=100)


if __name__ == "__main__":
    main()
