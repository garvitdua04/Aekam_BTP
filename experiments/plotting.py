"""Shared figure style. Colour follows the entity in every figure."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"

COLORS = {
    # routers
    "Static A*": "#8a8a8a",
    "Dynamic A*": "#00b894",
    "Joint-GA": "#f47230",
    "Joint-QiEA": "#257de0",
    # optimisers
    "QiEA (pop 10)": "#257de0",
    "GA (pop 10)": "#f47230",
    "GA (pop 50)": "#f2a600",
    "GA (pop 100)": "#ee7fac",
    "Random search": "#8a8a8a",
}
# ordinal ablation ladder: one hue, light -> dark
ABLATION = ["#a9cdf5", "#6fa9ec", "#257de0", "#1a5aa6", "#103a6e"]


def style():
    plt.rcParams.update({
        "font.size": 11, "axes.titlesize": 12, "axes.labelsize": 11,
        "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
        "ytick.color": TEXT2, "text.color": TEXT, "axes.grid": True,
        "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
        "axes.spines.right": False, "legend.frameon": False, "lines.linewidth": 2,
        "savefig.dpi": 200, "savefig.bbox": "tight", "figure.facecolor": "white",
    })


def save(fig, path):
    fig.savefig(path.with_suffix(".png"))
    fig.savefig(path.with_suffix(".pdf"))
    plt.close(fig)
