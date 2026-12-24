"""make_figures.py: every figure of the paper, drawn from the files in this folder and in ../results/analysis only.
    python3 -B make_figures.py            all figures whose files are there
    python3 -B make_figures.py idea ...   only these"""
import csv, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "..", "results_seyir", "tables"); sys.path.insert(0, HERE)
ANA = os.environ.get("CP4_ANALYSIS", os.path.join(HERE, "..", "study", "results", "analysis")); OUT = os.environ.get("FIGURE_FOLDER", HERE)       # output of ../../code/analyse.py; the two variables are for rehearsals
import figstyle as fs
import matplotlib.patches as mp
from matplotlib.ticker import FuncFormatter, LogLocator
WIDE = 4.8                                                                  # inches, the text width of LNCS
BLUE, AMBER, RED = fs.SLOTS[0]["color"], fs.SLOTS[1]["color"], fs.SLOTS[3]["color"]


def rows(name, folder=RES):
    with open(os.path.join(folder, name), newline="") as f: return [{k: (float(v) if v and v.lstrip("-").replace(".", "", 1).replace("e-", "", 1).isdigit() else v) for k, v in r.items()} for r in csv.DictReader(f)]


def rect(ax, a, b, **k): return ax.add_patch(mp.Rectangle(a, b[0] - a[0], b[1] - a[1], **k))


def say(ax, text, xy, color=fs.INK, ha="center", va="center", **k): return ax.text(*xy, text, color=color, ha=ha, va=va, fontsize=7.5, **k)


def km(ax, x, y, above=0):
    ax.plot([x, x + 1000], [y, y], color=fs.INK, lw=1.4, solid_capstyle="butt")
    if above: say(ax, "1 km", (x + 500, y + above), va="bottom")
    else: say(ax, "1 km", (x + 1080, y), ha="left")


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
    say(x, "true course", (tr[-1][0] + 40 * u, (box[120.0]["hi_y"] + H[1]) / 2)); m = np.array([(L[0] + H[0]) / 2, (L[1] + H[1]) / 2 - 170 * u]); k = 3400 * u * .56; km(x, L[0], L[1] - 330 * u); x.set_xlim(m[0] - k * w / h, m[0] + k * w / h); x.set_ylim(m[1] - k, m[1] + k)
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
    """The four ships of one page as points (lower side, upper side) of the west-east axis, with the rectangle that their entry allows."""
    D = rows("example_page.csv"); a, b = 0.0, 3.0; fig, ax = fs.new(WIDE, 1.32, 1, 2, sharey=True); x0, x1, y0, y1 = -1.4, 4.2, 1.5, 6.6
    for x, d, l, t in zip(ax, (0.0, 120.0), "ab", ("At the query", "Two minutes later")):
        P = np.array([[r["lo_x"] / 1000, r["hi_x"] / 1000] for r in D if r["later_s"] == d]); c0, c1 = P.min(0), P.max(0)
        x.add_patch(mp.Polygon([(x0, a), (b, a), (b, b), (max(b, y1), y1), (x0, y1)], closed=True, fc=fs.TINT[1], ec="none", alpha=.55)); x.add_patch(mp.Polygon([(a, max(a, y0)), (max(a, y0), max(a, y0)), (b, b), (a, b)], closed=True, fc="#b9c4f7", ec=BLUE, lw=1.0))
        x.fill([y0, x1, x1], [y0, y0, x1], fc="white", ec="none", zorder=2); x.plot([y0, x1], [y0, x1], color=fs.SOFT, lw=.7, zorder=3)
        x.add_patch(mp.Rectangle(c0, *(c1 - c0), fc="none", ec=fs.INK, lw=1.2, zorder=4)); x.plot(P[:, 0], P[:, 1], "o", color=AMBER, ms=4, zorder=5); x.plot(c0[0], c1[1], "s", color=fs.INK, ms=5.5, zorder=6); x.plot(c1[0], c0[1], "s", color=RED, ms=5.5, zorder=6)
        say(x, "outer box", (c0[0] - .12, c1[1] + .16), ha="center", va="bottom"); say(x, "core", (c1[0] + .16, c0[1] - .02), ha="left", va="center", color=RED, zorder=7); say(x, "certain", (1.02, 2.62), color=BLUE); say(x, "possible", (-.62, 3.6), color=AMBER)
        x.set_xlim(x0, x1); x.set_ylim(y0, y1); x.set_xlabel("Lower side (km)"); fs.panel(x, l, t)
    ax[0].set_ylabel("Upper side (km)")
    fs.save(fig, os.path.join(OUT, "plane"), data=D, source="example_page.csv", alt="Two diagrams with the lower side of a box on the horizontal and its upper side on the vertical axis. Four points lie in a rectangle. Its upper left corner is the outer box, its lower right corner the core. The field of certain answers lies below the rectangle. In the second diagram the rectangle has moved up and to the left.")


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


def lines(ax, R, x, y, fam, scale, ticks):
    for n, q in fam.items():
        d = sorted((r[x] * scale, r[y]) for r in R if r["method"] == q)
        if d: fs.line(ax, *zip(*d), name="ours" if n == "core" else n, context=n == "scan")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xticks(ticks); ax.set_xticklabels(["%.3g" % k for k in ticks]); ax.minorticks_off(); ax.yaxis.set_major_locator(LogLocator(subs=(1, 3))); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "%g" % v)); fs.grid(ax)


def named(ax, letter):
    """The series of a further panel get its letter in the audit file, so that every drawn line has a name of its own."""
    ax._fs["lines"] = [("%s (%s)" % (n, letter), l) for n, l in ax._fs["lines"]]


def cost():
    """Pages against the side of the zone and time against the number of ships, for both kinds of answers."""
    fs.register(*NAMES); fig, ax = fs.new(WIDE, 1.52, 1, 4); K = ("certain", "possible"); ax[1].sharey(ax[0]); ax[3].sharey(ax[2]); [x.tick_params(labelleft=False) for x in ax[1::2]]
    for x, l, t in zip(ax, "abcd", ("Pages, certain", "Pages, possible", "Time, certain", "Time, possible")): fs.panel(x, l, t)
    ax[0].set_ylabel("Pages"); ax[2].set_ylabel("Time (µs)"); [x.set_xlabel("Zone side (km)") for x in ax[:2]]; [x.set_xlabel("Ships (1,000)") for x in ax[2:]]
    if not all(os.path.exists(os.path.join(ANA, f)) for f in ("by_side.csv", "time_trees.csv")): return waiting(fig, ax, "cost")
    P = [r for r in rows("by_side.csv", ANA) if r["source"] == "ships" and r["part"] == "main" and r["gap_min"] == 30 and r["side"] > 0]; T = [r for r in rows("time_trees.csv", ANA) if r["gap_min"] == 15]; f = {q: families([r for r in P if r["query"] == q and r["side"] <= 20000], "pages") for q in K}; g = {q: families([r for r in T if r["query"] == q], "us") for q in K}; many = sorted({r["live"] / 1000 for r in T})
    for x, q in zip(ax[:2], K): lines(x, [r for r in P if r["query"] == q], "side", "pages", f[q], 1e-3, (1, 5, 50))
    for x, q in zip(ax[2:], K): lines(x, [r for r in T if r["query"] == q], "live", "us", g[q], 1e-3, many if len(many) < 4 else [many[0], many[(len(many) - 1) // 2], many[-1]])
    for x, l in zip(ax, "abcd"): named(x, l)
    h, n = ax[0].get_legend_handles_labels(); fig.legend(h, [{"ours": "core (ours)", "enclosing rectangle": "rectangle"}.get(k, k) for k in n], ncols=5, loc="outside lower center", columnspacing=1.0, handlelength=1.9, handletextpad=.4, fontsize=7.2)
    fs.save(fig, os.path.join(OUT, "cost"), data=[dict(panel="pages", x=r["side"], query=r["query"], method=r["method"], y=r["pages"]) for r in P if r["method"] in f[r["query"]].values()] + [dict(panel="time", x=r["live"], query=r["query"], method=r["method"], y=r["us"]) for r in T if r["method"] in g[r["query"]].values()], source="by_side.csv and time_trees.csv from analyse.py",
            alt="Four line charts side by side. Left two: pages per query against the side of the zone, for certain and for possible answers. Right two: microseconds per query against the number of ships in thousands. One line per method.")


def interval():
    """What the interval between two reports does to the pages of our tree and to the correctness of the answers."""
    S = ("certain answers", "possible answers", "extrapolated place", "last reported place"); fs.register(*S[1:], ours=S[0]); fig, ax = fs.new(WIDE, 1.52, 1, 3); ax[1].sharey(ax[0]); ax[1].tick_params(labelleft=False)
    for x, l, t in zip(ax, "abc", ("Pages, ships", "Pages, aircraft", "Errors, ships")): fs.panel(x, l, t)
    ax[1].set_xlabel("Minutes between two reports"); ax[0].set_ylabel("Pages, relative"); ax[2].set_ylabel("Wrong or missing (%)")
    if not all(os.path.exists(os.path.join(ANA, f)) for f in ("curves.csv", "answers_ships.csv")): return waiting(fig, ax, "interval")
    C, A = rows("curves.csv", ANA), sorted((r for r in rows("answers_ships.csv", ANA) if r["side"] == 5000), key=lambda r: r["gap_min"])
    for x, src in zip(ax, ("ships", "aircraft")):
        d = sorted((r for r in C if r["source"] == src and r["part"] == "main"), key=lambda r: r["gap_min"]); u = [r["gap_min"] for r in d]; fs.reference(x, 1.0, "")
        for n, k in zip(S, ("vs_rect", "possible")): fs.line(x, u, [r[k + "_r"] for r in d], [r[k + "_lo"] for r in d], [r[k + "_hi"] for r in d], name=n)
    u = [r["gap_min"] for r in A]
    for n, k in zip(S, ("certain_wrong", "possible_missed", "dead", "last")): fs.line(ax[2], u, [100 * r[k] for r in A], [100 * r[k + "_lo"] for r in A], [100 * r[k + "_hi"] for r in A], name=n)
    for x, v in zip(ax, ((1, 5, 15, 60), (5, 15), (1, 5, 15, 60))): x.set_xscale("log"); x.set_xticks(v); x.set_xticklabels(["%g" % k for k in v]); x.minorticks_off(); fs.grid(x)
    ax[1].set_xlim(3.6, 21)
    for x, l in zip(ax, "abc"): named(x, l)
    ax[0].set_ylim(0, None); h, n = ax[2].get_legend_handles_labels(); fig.legend(h, n, ncols=4, loc="outside lower center", columnspacing=1.0, handlelength=1.9, handletextpad=.4, fontsize=7.2)
    fs.save(fig, os.path.join(OUT, "interval"), data=[r for r in C if r["part"] == "main"] + A, source="curves.csv and answers_ships.csv from analyse.py", alt="Three line charts against the minutes between two reports. Left and middle: pages of our tree divided by the pages of the better enclosing rectangle for ships and aircraft, one line for certain and one for possible answers. Right: share of wrong or missing answers for certain answers, possible answers, extrapolated places, and last reported places.")


FIGURES = dict(idea=idea, plane=plane, cost=cost, interval=interval)

if __name__ == "__main__":
    for n in sys.argv[1:] or [n for n in FIGURES if n in ("idea", "plane") or os.path.isdir(ANA)]:      # the plots of the runs are drawn as soon as their results are here
        FIGURES[n](); print("figs/%s" % n)
