import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
BG = "#0d1117"; FG = "#e6edf3"; GRID = "#30363d"; ACC = ["#58a6ff", "#f78166", "#3fb950", "#d2a8ff", "#ffa657", "#79c0ff", "#ff7b72"]
def setup():
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": FG, "axes.labelcolor": FG,
        "xtick.color": FG, "ytick.color": FG, "axes.edgecolor": GRID, "grid.color": GRID, "font.size": 12, "axes.titlesize": 14,
        "axes.titleweight": "bold", "legend.facecolor": "#161b22", "legend.edgecolor": GRID, "font.family": "DejaVu Sans",
        "axes.prop_cycle": matplotlib.cycler(color=ACC)})
def tag(fig):
    fig.text(0.995, 0.008, "@VibeChiefEngr", ha="right", va="bottom", fontsize=10, color="#8b949e", alpha=0.9)
setup()
