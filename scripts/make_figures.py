"""Static figures and tables for the README and REPORT.

    python scripts/make_figures.py

Writes reports/figures/*.png and reports/tables/*.csv. Every figure separates groups by shape, line style or
hatching as well as colour, so it reads in greyscale and for colour-blind readers.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import mobilitygap as mg  # noqa: E402

FIG, TAB = ROOT / "reports/figures", ROOT / "reports/tables"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)
GIRLS, BOYS, BLUE, ACCENT, INK, MUTED = "#a00498", "#048243", "#0485d1", "#6a1fb0", "#1d1b2e", "#565a6e"
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "axes.titleweight": "bold",
                     "axes.titlesize": 13, "figure.dpi": 150, "savefig.bbox": "tight"})


def save(fig, name):
    fig.savefig(FIG / f"{name}.png", facecolor="white")
    plt.close(fig)
    print("wrote", f"reports/figures/{name}.png")


def table(df, name, digits=3):
    df.round(digits).to_csv(TAB / f"{name}.csv")
    print("wrote", f"reports/tables/{name}.csv")


c = mg.load_counties()
g = mg.gap_frame(c)
g, info = mg.shrink(g)

# 1. Distribution of the gap -------------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8, 4.2))
bins = np.arange(-10, 10.5, 0.5)
x = g["gap"].clip(-10, 9.99)
ax.hist(x[x < 0], bins=bins, color=GIRLS, edgecolor="white", label="Girls ahead")
ax.hist(x[x >= 0], bins=bins, color=BOYS, edgecolor="white", hatch="///", label="Boys ahead")
ax.axvline(0, color=INK, lw=1.2)
ax.axvline(g["gap"].median(), color=INK, lw=1.6, ls="--")
ax.annotate(f"Median {g['gap'].median():+.1f}", (g["gap"].median(), ax.get_ylim()[1] * .95), ha="right",
            xytext=(-4, 0), textcoords="offset points")
ax.set(title="Girls out-rank boys in 81% of counties", xlabel="Gap in adult income rank, boys − girls (percentile points)",
       ylabel="Counties")
ax.legend(frameon=False)
save(fig, "gap_distribution")

# 2. Boys vs girls ------------------------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(6, 6))
s = np.sqrt(g["w"].fillna(g["w"].median())) / 6
ax.scatter(g["girls"], g["boys"], s=s, color=ACCENT, alpha=.35, linewidths=0)
lim = [g[["boys", "girls"]].min().min() - 1, g[["boys", "girls"]].max().max() + 1]
ax.plot(lim, lim, color=INK, lw=1.2, ls="--", label="Boys = girls")
ax.set(xlim=lim, ylim=lim, xlabel="Girls' adult income rank", ylabel="Boys' adult income rank",
       title="Most counties sit below the line: girls ahead")
ax.legend(frameon=False, loc="upper left")
save(fig, "boys_vs_girls")

# 3. Gap and precision by county size -----------------------------------------------------------------------
st_ = mg.size_table(g, "quintiles")
pt = mg.precision_table(g)
fig, axes = plt.subplots(1, 2, figsize=(10, 4))
axes[0].bar(st_.index.astype(str), st_["mean_gap"], color=GIRLS, edgecolor="white")
for i, v in enumerate(st_["mean_gap"]):
    axes[0].annotate(f"{v:+.1f}", (i, v), ha="center", va="bottom", xytext=(0, 6), textcoords="offset points",
                     color="white", fontweight="bold")
axes[0].set(title="The gap widens in bigger counties", ylabel="Mean gap (points)", xlabel="County size quintile")
axes[1].plot(pt.index.astype(str), pt["noise_share"] * 100, color=BLUE, marker="o", ms=8, lw=2)
axes[1].set(title="…and small counties' gaps are mostly noise", ylabel="Share of spread that is noise (%)",
            xlabel="County size quintile", ylim=(0, 100))
for a in axes:
    a.tick_params(axis="x", labelrotation=20)
save(fig, "size_and_precision")

# 4. Raw vs reliability-adjusted ----------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7, 4.5))
ax.scatter(g["gap"], g["gap_adj"], s=10, color=MUTED, alpha=.4, linewidths=0, label="County")
for fips, name in [(24033, "Prince George's, MD"), (48495, "Winkler, TX"), (56027, "Niobrara, WY")]:
    r = g.set_index("countyfips").loc[fips]
    ax.scatter(r["gap"], r["gap_adj"], s=70, marker="D", color=ACCENT, zorder=3)
    ax.annotate(name, (r["gap"], r["gap_adj"]), xytext=(6, 4), textcoords="offset points")
ax.axline((0, 0), slope=1, color=INK, ls="--", lw=1, label="No adjustment")
ax.set(xlabel="Raw gap (points)", ylabel="Reliability-adjusted gap (points)",
       title="Noisy estimates are pulled toward the mean for counties their size")
ax.legend(frameon=False, loc="upper left")
save(fig, "shrinkage")

# 5. Weekly card spending by gap tercile --------------------------------------------------------------------
gg = mg.add_groups(g)
w = mg.weekly_by_group(mg.load_weekly(), gg, "spend")
fig, ax = plt.subplots(figsize=(9, 4.2))
for (grp, d), color, ls, mk in zip(w.groupby("group", observed=True), [GIRLS, BLUE, BOYS], ["-", "--", ":"], ["o", "s", "D"]):
    ax.plot(d["week"], d["value"], color=color, ls=ls, lw=2, marker=mk, markevery=8, ms=6, label=grp)
ax.axhline(0, color=INK, lw=1)
ax.axvspan(pd.Timestamp("2020-04-01"), pd.Timestamp("2020-04-30"), color=ACCENT, alpha=.08)
ax.set(title="Card spending by tercile of the adjusted gap, 2020–21 (population-weighted)",
       ylabel="% change vs. January 2020")
ax.legend(frameon=False, ncol=3, loc="lower right")
save(fig, "spending_by_tercile")

# 6. Withheld estimates by county size ----------------------------------------------------------------------
sup = mg.suppression(c)
fig, ax = plt.subplots(figsize=(7, 4))
bs = sup["by_size"]
ax.barh(bs.index.astype(str), bs["share_suppressed"] * 100, color=ACCENT, edgecolor="white")
for i, v in enumerate(bs["share_suppressed"] * 100):
    ax.annotate(f"{v:.0f}%", (v, i), va="center", xytext=(4, 0), textcoords="offset points")
ax.set(title="Black boys' outcome is withheld mostly in small counties", xlabel="Counties withheld (%)", xlim=(0, 105))
ax.invert_yaxis()
save(fig, "suppression_by_size")

# 7. Regression: slope with and without pre-2020 controls ----------------------------------------------------
d = mg.regression_sample(g)
models = {"(1) No controls": ((), False), "(2) + size, region, mobility": (mg.BASE_CONTROLS, False),
          "(3) + income, density, poverty, college": (mg.FULL_CONTROLS, False),
          "(4) + state fixed effects": (mg.FULL_CONTROLS, True)}
reg = pd.DataFrame({k: mg.coef_row(mg.regress(d, v, se="cluster", state_fe=fe)) for k, (v, fe) in models.items()}).T
rob = mg.robustness_table(d)
fig, ax = plt.subplots(figsize=(8.5, 3.8))
for i, (k, r), mk in zip(range(4), reg.iterrows(), ["o", "s", "D", "^"]):
    ax.errorbar(10 * r["Slope"], i, xerr=[[10 * (r["Slope"] - r["95% CI low"])], [10 * (r["95% CI high"] - r["Slope"])]],
                fmt=mk, color=ACCENT, ms=8, capsize=4, lw=2)
ax.axvline(0, color=INK, lw=1)
ax.set_yticks(range(4), list(reg.index))
ax.invert_yaxis()
ax.set(xlabel="Change in the gap for a 10-point smaller April 2020 drop (points, 95% CI, state-clustered)",
       title="The 2020 link disappears once pre-2020 county traits are held fixed")
save(fig, "regression_slopes")

# 8. Household vs. own income -------------------------------------------------------------------------------
hvo = mg.household_vs_own(c)
cols = ["Own income rank", "Household income rank", "Married in 2015 (%)", "Spouse's own income rank (if married)"]
fig, ax = plt.subplots(figsize=(9, 4.2))
x = np.arange(len(cols))
for off, who, color, hatch in [(-.2, "Boys", BOYS, "///"), (.2, "Girls", GIRLS, "")]:
    bars = ax.bar(x + off, hvo.loc[who, cols], width=.4, color=color, edgecolor="white", hatch=hatch, label=who)
    ax.bar_label(bars, fmt="%.0f", padding=3)
ax.set_xticks(x, ["Own income\nrank", "Household\nincome rank", "Married in\n2015 (%)", "Spouse's own\nincome rank"])
ax.set(title="Boys out-earn girls; girls' household lead comes through marriage", ylabel="Rank or %", ylim=(0, 78))
ax.legend(frameon=False, loc="upper left")
save(fig, "household_vs_own")

# Tables -----------------------------------------------------------------------------------------------------
table(mg.summary_table(g), "summary")
table(st_.join(pt[["median_se", "share_ci_excludes_0", "noise_share"]]), "by_size_quintile")
table(mg.race_gaps(c), "gap_by_race")
table(mg.shock_table(gg), "april2020_by_gap_tercile", 2)
table(pd.concat({"By size": bs, "By region": sup["by_region"]}), "suppression_black_boys")
table(reg, "regression_models", 4)
table(rob.set_index(["Weighting", "Controls"]), "regression_robustness", 4)
table(pd.concat({mg.RACES[r]: mg.outcome_profile(c, r).drop(columns="key") for r in mg.RACES}), "gap_by_outcome_and_race")
table(hvo, "household_vs_own", 2)
top = g[g["w"] >= 1000].nsmallest(15, "gap_adj")[["name", "gap", "gap_se", "reliability", "gap_adj"]]
table(top.set_index("name"), "largest_adjusted_gaps", 2)
