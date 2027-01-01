"""make_figures.py: every figure of the paper, drawn from the files in this folder and in ../results/analysis only.
    python3 -B make_figures.py            all figures whose files are there
    python3 -B make_figures.py idea ...   only these"""
import csv, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "..", "results_seyir", "tables"); sys.path.insert(0, HERE)
ANA = os.environ.get("CP4_ANALYSIS", os.path.join(HERE, "..", "study", "results", "analysis")); OUT = os.environ.get("FIGURE_FOLDER", HERE)       # output of ../../code/analyse.py; the two variables are for rehearsals
import figstyle as fs
import matplotlib.patches as mp
from matplotlib.ticker import FixedLocator, FuncFormatter
WIDE = 4.8                                                                  # inches, the text width of the page
BLUE, AMBER, RED = fs.SLOTS[0]["color"], fs.SLOTS[1]["color"], fs.SLOTS[3]["color"]           # one meaning in all figures: certain answers, possible answers, the core
GRAY, DARK = "#666666", "#2f2f2f"                                          # what is not ours: neutral


def rows(name, folder=RES):
    with open(os.path.join(folder, name), newline="") as f: return [{k: (float(v) if v and v.lstrip("-").replace(".", "", 1).replace("e-", "", 1).isdigit() else v) for k, v in r.items()} for r in csv.DictReader(f)]


def rect(ax, a, b, **k): return ax.add_patch(mp.Rectangle(a, b[0] - a[0], b[1] - a[1], **k))


def say(ax, text, xy, color=fs.INK, ha="center", va="center", **k): return ax.text(*xy, text, color=color, ha=ha, va=va, fontsize=7.5, **k)


def km(ax, x, y, above=0):
    ax.plot([x, x + 1000], [y, y], color=fs.INK, lw=1.4, solid_capstyle="butt")
    if above: say(ax, "1 km", (x + 500, y + above), va="bottom")
    else: say(ax, "1 km", (x + 1080, y), ha="left")


def draw(ax, x, y, name, color, ls="-", marker="o", lw=1.3, ms=4.2, face=None, z=3, lo=None, hi=None, band=True):
    """One series in a colour of the paper. It is entered for the audit file as the lines of figstyle are. lo, hi: ends of the interval, as a pale band or as bars."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if lo is not None:
        lo, hi = np.asarray(lo, float), np.asarray(hi, float); assert np.all(lo <= y) and np.all(hi >= y), name
        if band: ax.fill_between(x, lo, hi, color=color, alpha=.15, lw=0, zorder=z - 1)
        else: ax.errorbar(x, y, yerr=[y - lo, hi - y], fmt="none", ecolor=color, elinewidth=.9, capsize=2, capthick=.9, zorder=z - .5)
    l, = ax.plot(x, y, color=color, ls=ls, lw=lw, marker=marker, ms=ms, markerfacecolor=face or color, markeredgecolor=color if face else "white", markeredgewidth=1.0 if face else .6, zorder=z, label=name); fs._reg(ax)["lines"].append((name, l)); return l


def idea():
    """One ship after its report; the zone among the ships; what one page keeps of its four ships."""
    T, S = rows("example_track.csv"), rows("example_ships.csv"); a = np.array([0.0, 3200.0]); b = a + 3000.0
    lo, hi = (np.array([[r[p + "_x"], r[p + "_y"]] for r in S]) for p in ("lo", "hi")); inside = np.all((lo >= a) & (hi <= b), 1); meets = np.all((lo <= b) & (hi >= a), 1) & ~inside; page = [2, 6, 8, 31]
    fig, ax = fs.new(WIDE, 1.45, 1, 3); w, h = 5500.0, 4700.0
    for x in ax: x.set_xticks([]); x.set_yticks([]); x.set_aspect("equal"); [s.set_visible(False) for s in x.spines.values()]
    # (a) one ship
    x = ax[0]; box = {r["age_s"]: r for r in T if r["kind"] == "box"}; tr = np.array([[r["x"], r["y"]] for r in T if r["kind"] == "track" and r["age_s"] <= 180]); L, H = ([box[180.0][p + "_x"], box[180.0][p + "_y"]] for p in ("lo", "hi")); u = (H[0] - L[0]) / 3400
    for s, t in ((180.0, fs.TINT[1]), (120.0, "#ead39f"), (60.0, "#dcb866")): r = box[s]; rect(x, (r["lo_x"], r["lo_y"]), (r["hi_x"], r["hi_y"]), fc=t, ec=AMBER, lw=.8); say(x, "%d min" % (s / 60), (r["lo_x"] + 60 * u, r["lo_y"] + 50 * u), ha="left", va="bottom")
    x.plot(tr[:-4, 0], tr[:-4, 1], color=fs.INK, lw=1.3); x.plot(*tr[0], "o", color=fs.INK, ms=3.4); x.annotate("", tr[-1], tr[-6], arrowprops=dict(arrowstyle="-|>", color=fs.INK, lw=1.0, mutation_scale=7, shrinkA=0, shrinkB=0))
    q = (H[0] - 60 * u, (box[120.0]["hi_y"] + H[1]) / 2); say(x, "true course", q, ha="right"); x.plot([tr[-1][0] + 25 * u, q[0] - 620 * u], [tr[-1][1] + 60 * u, q[1] - 170 * u], color=fs.SOFT, lw=.7); m = np.array([(L[0] + H[0]) / 2, (L[1] + H[1]) / 2 - 170 * u]); k = 3400 * u * .56; km(x, L[0], L[1] - 330 * u); x.set_xlim(m[0] - k * w / h, m[0] + k * w / h); x.set_ylim(m[1] - k, m[1] + k)
    # (b) the zone
    x = ax[1]; rect(x, a, b, fc=fs.TINT[0], ec="none")
    for i in np.flatnonzero(meets): rect(x, lo[i], hi[i], fc="none", ec=AMBER, lw=1.1)
    for i in np.flatnonzero(inside): rect(x, lo[i], hi[i], fc=BLUE, ec="none", alpha=.55); rect(x, lo[i], hi[i], fc="none", ec=BLUE, lw=1.0)
    rect(x, a, b, fc="none", ec=BLUE, lw=1.7); say(x, "zone", (a[0], b[1] + 60), ha="left", va="bottom"); say(x, "certain", (a[0] + 100, b[1] - 70), ha="left", va="top", color=BLUE); say(x, "possible", (5330, 6040), ha="right", va="bottom", color=AMBER); km(x, 0, 2330, 60)
    # (c) one page
    x = ax[2]; o0, o1, c0, c1 = lo[page].min(0), hi[page].max(0), lo[page].max(0), hi[page].min(0); rect(x, a, b, fc=fs.TINT[0], ec="none")
    for i in page: rect(x, lo[i], hi[i], fc="none", ec=AMBER, lw=.8)
    rect(x, c0, c1, fc=RED, ec=RED, lw=1.0); rect(x, o0, o1, fc="none", ec=fs.INK, lw=1.4, ls=(0, (4, 2))); rect(x, a, b, fc="none", ec=BLUE, lw=1.7); say(x, "core", (c0 + c1) / 2, color="white"); say(x, "zone", (a[0], b[1] + 60), ha="left", va="bottom"); say(x, "outer box", (o1[0], o1[1] + 70), ha="right", va="bottom")
    for x in ax[1:]:                                                                      # a frame, so that a box that leaves the map reads as cut by the map
        x.set_xlim(-120, w - 120); x.set_ylim(2150, 2150 + h); [(s.set_visible(True), s.set_color("#b5b5b5"), s.set_linewidth(.6)) for s in x.spines.values()]
    for x, l, t in zip(ax, "abc", ("One ship", "Two kinds of answers", "One index page")): fs.panel(x, l, t)
    fs.save(fig, os.path.join(OUT, "idea"), data=S + T, source="example_ships.csv, example_track.csv",
            alt="Three maps. Left: three nested squares around the last report of a ship, for one, two and three minutes, and the true course that turns away inside them. Middle: a square zone; the boxes of four ships lie inside it, the boxes of six ships cross its edge. Right: four of these six ships with a dashed box around them and a filled rectangle that all four boxes share; the rectangle reaches out of the zone.")


def plane():
    """The four ships of one page on the west-east axis: left their boxes as intervals over the zone, with the outer box and the core; right the same boxes as points (lower side, upper side), with the rectangle that their entry allows, now and two minutes later."""
    D = rows("example_page.csv"); P = {d: np.array([[r["lo_x"] / 1000, r["hi_x"] / 1000] for r in D if r["later_s"] == d]) for d in (0.0, 120.0)}; a, b = 0.0, 3.0
    fig, (x, y) = fs.new(WIDE, 1.5, 1, 2, width_ratios=(1, 1.02)); Q = P[0.0][np.argsort(P[0.0][:, 0])]; lo, hi = Q[:, 0], Q[:, 1]; n = len(Q)
    # (a) intervals
    x.axvspan(a, b, fc=fs.TINT[0], ec="none", zorder=0)
    for i, (l, h) in enumerate(Q): x.plot([l, h], [n - i] * 2, color=AMBER, lw=3.2, solid_capstyle="butt", zorder=3)
    for q, u, v, c in ((0.0, lo.min(), hi.max(), fs.INK), (-1.0, lo.max(), hi.min(), RED)): x.plot([u, v], [q] * 2, color=c, lw=4.4, solid_capstyle="butt", zorder=3)
    for v, i in ((lo.max(), int(np.argmax(lo))), (hi.min(), int(np.argmin(hi)))): x.plot([v, v], [-1, n - i], color=RED, lw=.9, ls=(0, (1.2, 1.6)), zorder=4)
    say(x, "zone", (.12, n + .72), ha="left", color=BLUE); say(x, "four boxes", (Q[0, 1] + .15, n), ha="left", color=AMBER); say(x, "outer box", (hi.max() + .15, 0), ha="left"); say(x, "core", (hi.min() + .15, -1), ha="left", color=RED)
    x.set_xlim(-.35, 7.3); x.set_ylim(-1.7, n + 1.3); x.set_yticks([]); x.spines["left"].set_visible(False); x.set_xticks(range(0, 7, 1)); x.set_xlabel("West to east (km)"); fs.panel(x, "a", "As intervals")
    # (b) points
    x0, x1, y0, y1 = -.6, 4.2, 1.5, 6.7
    y.add_patch(mp.Polygon([(x0, a), (b, a), (b, y1), (x0, y1)], closed=True, fc=fs.TINT[1], ec="none", alpha=.55)); y.add_patch(mp.Polygon([(a, y0), (y0, y0), (b, b), (a, b)], closed=True, fc="#b9c4f7", ec=BLUE, lw=1.0)); y.fill([y0, x1, x1], [y0, y0, x1], fc="white", ec="none", zorder=2); y.plot([y0, x1], [y0, x1], color=fs.SOFT, lw=.7, zorder=3)
    C = {d: (p.min(0), p.max(0)) for d, p in P.items()}; (c0, c1), (d0, d1) = C[0.0], C[120.0]
    y.add_patch(mp.Rectangle(d0, *(d1 - d0), fc="none", ec=GRAY, lw=1.0, ls=(0, (3, 2)), zorder=4)); y.add_patch(mp.Rectangle(c0, *(c1 - c0), fc="none", ec=fs.INK, lw=1.2, zorder=5)); y.plot(Q[:, 0], Q[:, 1], "o", color=AMBER, ms=4, zorder=6)
    for u, v, c in (((c0[0], c1[1]), (d0[0], d1[1]), fs.INK), ((c1[0], c0[1]), (d1[0], d0[1]), RED)): y.annotate("", v, u, arrowprops=dict(arrowstyle="-|>", color=c, lw=1.2, mutation_scale=8, shrinkA=0, shrinkB=0), zorder=8); y.plot(*u, "s", color=c, ms=5.5, zorder=9)
    say(y, "outer box", (d0[0] - .08, d1[1] + .06), ha="right"); say(y, "core", (c1[0] + .2, c0[1] - .02), ha="left", color=RED, zorder=9); say(y, "certain", (1.02, 2.5), color=BLUE); say(y, "possible", (-.45, 3.55), ha="left", color=AMBER)
    y.set_xlim(x0, x1); y.set_ylim(y0, y1); y.set_xticks(range(0, 5)); y.set_yticks((2, 4, 6)); y.set_xlabel("Lower side (km)"); y.set_ylabel("Upper side (km)"); fs.panel(y, "b", "As points, and two minutes later")
    fs.save(fig, os.path.join(OUT, "plane"), data=D, source="example_page.csv", alt="Left: four horizontal bars, the boxes of four ships from west to east, over a tinted strip, the zone from 0 to 3 kilometers. All four begin inside the strip and end east of it. Below them a long bar, the outer box, and a short one, the core, from the last beginning to the first end; it also ends outside of the strip. Right: the same boxes as points with the lower side on the horizontal and the upper side on the vertical axis. They lie in a rectangle with the outer box at its upper left and the core at its lower right corner. The field of certain answers lies below the rectangle. Two minutes later the rectangle, drawn dashed, has moved up and to the left, away from that field.")


def waiting(fig, axes, name):
    """A frame without any value: the runs that fill it are not back."""
    for x in np.ravel(axes): x.set_xticks([]); x.set_yticks([]); say(x, "open", (.5, .5), color=fs.SOFT, transform=x.transAxes)
    fs.save(fig, os.path.join(OUT, name), data=[dict(state="open")], alt="Empty frame. The figure waits for the runs.")


def ours():
    """The method of the paper after rule R1 of the plan: the weighted insertion, or the plain tree with the core."""
    n = json.load(open(os.path.join(ANA, "numbers.json")))["numbers"]; return "core, weighted" if n["ships.rule.gaps_won"]["value"] >= 2 else "core"


NAMES = ["enclosing rectangle", "shortest side", "time buckets", "corner points"]
def families(R, value):
    """Best member of each family of rivals by the mean of a value; returns {printed name: name in the files}."""
    m = lambda q: np.mean([r[value] for r in R if r["method"] == q]) if any(r["method"] == q for r in R) else np.inf
    return {"core": ours(), NAMES[0]: min(("rectangle", "rectangle, best path"), key=m), NAMES[1]: min(("shortest side", "shortest side, weighted"), key=m), NAMES[2]: "time buckets", NAMES[3]: min(("corner points", "corner points, best path"), key=m)}


LOOK = {"core": dict(color=RED, lw=1.9, z=6), "enclosing rectangle": dict(color=GRAY, ls=(0, (5, 1.8)), marker="s", ms=3.8), "shortest side": dict(color="#a02496", ls=(0, (1.2, 1.2)), marker="v"),
        "time buckets": dict(color=DARK, ls=(0, (6, 1.5, 1.2, 1.5)), marker="D", ms=3.6), "corner points": dict(color="#e08a73", lw=.9, marker="^", ms=6.6, face="none", z=7)}      # the corner points as open triangles around the marks of our tree, so that both are seen
def lines(ax, R, x, y, fam, scale, ticks, words=None):
    for n, q in fam.items():
        d = sorted((r[x] * scale, r[y]) for r in R if r["method"] == q)
        if d: draw(ax, *zip(*d), name="ours" if n == "core" else n, **LOOK[n])
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xticks(ticks); ax.set_xticklabels(words or ["%.3g" % k for k in ticks]); ax.minorticks_off(); ax.yaxis.set_major_locator(FixedLocator((1, 3, 10, 30))); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "%g" % v)); fs.grid(ax)


def named(ax, letter):
    """The series of a further panel get its letter in the audit file, so that every drawn line has a name of its own."""
    ax._fs["lines"] = [("%s (%s)" % (n, letter), l) for n, l in ax._fs["lines"]]


def cost():
    """Pages against the side of the zone and time against the number of ships, for both kinds of answers."""
    fig, ax = fs.new(WIDE, 1.55, 1, 4); K = ("certain", "possible"); ax[1].sharey(ax[0]); ax[3].sharey(ax[2]); [x.tick_params(labelleft=False) for x in ax[1::2]]
    for x, l, t in zip(ax, "abcd", ("Pages, certain", "Pages, possible", "Time, certain", "Time, possible")): fs.panel(x, l, t)
    ax[0].set_ylabel("Pages per query"); ax[2].set_ylabel("\u00b5s per query"); [x.set_xlabel("Zone side (km)") for x in ax[:2]]; [x.set_xlabel("Ships (1,000)") for x in ax[2:]]
    if not all(os.path.exists(os.path.join(ANA, f)) for f in ("by_side.csv", "time_trees.csv")): return waiting(fig, ax, "cost")
    P = [r for r in rows("by_side.csv", ANA) if r["source"] == "ships" and r["part"] == "main" and r["gap_min"] == 30 and r["side"] > 0]; T = [r for r in rows("time_trees.csv", ANA) if r["gap_min"] == 15]; f = {q: families([r for r in P if r["query"] == q and r["side"] <= 20000], "pages") for q in K}; g = {q: families([r for r in T if r["query"] == q], "us") for q in K}; many = sorted({r["live"] / 1000 for r in T})
    for x, q in zip(ax[:2], K): lines(x, [r for r in P if r["query"] == q], "side", "pages", f[q], 1e-3, (1, 5, 50))
    for x, q in zip(ax[2:], K): lines(x, [r for r in T if r["query"] == q], "live", "us", g[q], 1e-3, many, ["%.0f" % k for k in many])
    ax[0].set_ylim(2.5, 37); ax[2].set_ylim(.8, 12); [x.set_xlim(.8, 62) for x in ax[:2]]; [x.set_xlim(many[0] / 1.18, many[-1] * 1.18) for x in ax[2:]]; fig.get_layout_engine().set(wspace=.05)
    for x, l in zip(ax, "abcd"): named(x, l)
    h, n = ax[0].get_legend_handles_labels(); fig.legend(h, [{"ours": "core (ours)", "enclosing rectangle": "rectangle"}.get(k, k) for k in n], ncols=5, loc="outside lower center", columnspacing=1.0, handlelength=1.9, handletextpad=.4, fontsize=7.2)
    fs.save(fig, os.path.join(OUT, "cost"), data=[dict(panel="pages", x=r["side"], query=r["query"], method=r["method"], y=r["pages"]) for r in P if r["method"] in f[r["query"]].values()] + [dict(panel="time", x=r["live"], query=r["query"], method=r["method"], y=r["us"]) for r in T if r["method"] in g[r["query"]].values()], source="by_side.csv and time_trees.csv from analyse.py",
            alt="Four line charts side by side. Left two: pages per query against the side of the zone, for certain and for possible answers. Right two: microseconds per query against the number of ships in thousands. One line per method.")


def interval():
    """What the interval between two reports does to the pages of our tree and to the correctness of the answers."""
    fig, ax = fs.new(WIDE, 1.55, 1, 3, width_ratios=(1.42, .72, 1.15)); ax[1].sharey(ax[0]); ax[1].tick_params(labelleft=False)
    for x, l, t in zip(ax, "abc", ("Ships", "Aircraft", "Wrong or missing (%)")): fs.panel(x, l, t)
    ax[0].set_ylabel("Our pages / theirs"); fig.supxlabel("Minutes between two reports (logarithmic scale)", fontsize=8.5)
    if not all(os.path.exists(os.path.join(ANA, f)) for f in ("curves.csv", "answers_ships.csv")): return waiting(fig, ax, "interval")
    C, A = rows("curves.csv", ANA), sorted((r for r in rows("answers_ships.csv", ANA) if r["side"] == 5000), key=lambda r: r["gap_min"]); S = (("certain, best tree", "vs_best", dict(color=BLUE, lw=1.8, z=6)), ("certain, rectangle", "vs_rect", dict(color=BLUE, ls=(0, (1.2, 1.4)), lw=1.1, face="white", z=5)), ("possible, rectangle", "possible", dict(color=AMBER, ls=(0, (5, 1.6)), marker="s", z=4)))
    for x, src in zip(ax, ("ships", "aircraft")):
        d = sorted((r for r in C if r["source"] == src and r["part"] == "main"), key=lambda r: r["gap_min"]); x.axhline(1.0, color=fs.SOFT, lw=.8, ls=(0, (4, 2.6)), zorder=2)
        for n, k, s in S: draw(x, [r["gap_min"] for r in d], [r[k + "_r"] for r in d], n, **dict(s, **({"ls": "none"} if src == "aircraft" else {})), lo=[r[k + "_lo"] for r in d], hi=[r[k + "_hi"] for r in d], band=src == "ships")      # two intervals were measured for aircraft: marks, no line
    u = [r["gap_min"] for r in A]; E = (("last reported place", "last", dict(color=DARK, marker="D", ms=3.6, z=4)), ("extrapolated place", "dead", dict(color="#7a7a7a", ls=(0, (4, 1.8)), marker="^", z=4)), ("certain list", "certain_wrong", dict(color=BLUE, lw=1.8, z=6)), ("possible list", "possible_missed", dict(color=BLUE, lw=1.8, z=5)))
    for n, k, s in E: draw(ax[2], u, [100 * r[k] for r in A], n, **s, lo=[100 * r[k + "_lo"] for r in A], hi=[100 * r[k + "_hi"] for r in A])
    for x, v in zip(ax, ((1, 5, 15, 30, 60), (5, 15), (1, 5, 15, 30, 60))): x.set_xscale("log"); x.set_xticks(v); x.set_xticklabels(["%g" % k for k in v]); x.minorticks_off(); fs.grid(x)
    ax[1].set_xlim(3.4, 22); ax[0].set_ylim(0, 1.3); ax[0].set_yticks((0, .5, 1)); ax[2].set_ylim(-.6, 12.4); ax[2].set_yticks((0, 5, 10)); kw = dict(handlelength=1.9, handletextpad=.4, borderaxespad=.15, labelspacing=.2, fontsize=8)
    say(ax[0], "possible, to rectangle", (64, 1.12), ha="right", va="bottom")
    for w, q, e in (("certain, to best\ntree without cores", (1.02, .63), (11, .765)), ("certain, to rectangle", (1.02, .22), (28, .5))): say(ax[0], w, q, ha="left", linespacing=1.05); ax[0].plot([{"certain, to rectangle": 13.2}.get(w, 7.9), e[0]], [q[1] + (.02 if "best" in w else .01), e[1]], color=fs.SOFT, lw=.7, zorder=3)
    h, n = ax[2].get_legend_handles_labels(); ax[2].legend(h[:3], ["last reported place", "extrapolated place", "both our lists"], loc="upper left", **kw)
    for x, l in zip(ax, "abc"): named(x, l)
    fs.save(fig, os.path.join(OUT, "interval"), data=[r for r in C if r["part"] == "main"] + A, source="curves.csv and answers_ships.csv from analyse.py", alt="Three charts against the minutes between two reports. Left, ships: pages of our tree divided by those of a tree without cores. For certain answers against the best such tree the ratio falls from about 1 at one and five minutes to 0.6 at sixty, against the enclosing rectangle to 0.3; for possible answers against the rectangle it stays near 1. Middle, aircraft at five and fifteen minutes: about 0.5 for certain answers against the best tree, near 1 for possible ones. Right: the share of wrong or missing answers rises to about seven percent for last reported and for extrapolated places and stays at zero for both our lists.")


FIGURES = dict(idea=idea, plane=plane, cost=cost, interval=interval)

if __name__ == "__main__":
    for n in sys.argv[1:] or [n for n in FIGURES if n in ("idea", "plane") or os.path.isdir(ANA)]:      # the plots of the runs are drawn as soon as their results are here
        FIGURES[n](); print("figs/%s" % n)
