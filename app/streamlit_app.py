"""Gender Gap Mobility: interactive dashboards on the gender gap in economic mobility across U.S. counties.

Run locally:  streamlit run app/streamlit_app.py
"""
from __future__ import annotations

import os

from pathlib import Path

import importlib
import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def _reload_if_updated() -> None:
    """Streamlit Cloud keeps imported modules in memory across a redeploy, so a new page script could call an old
    `ui` or `mobilitygap`. Reload any of them whose file changed since it was loaded (submodules first)."""
    order = ["mobilitygap.data", "mobilitygap.analysis", "mobilitygap", "ui"]
    for name in order:
        mod = sys.modules.get(name)
        path = getattr(mod, "__file__", None)
        if mod is None or path is None:
            continue
        stamp = os.path.getmtime(path) if name != "mobilitygap" else max(
            os.path.getmtime(p) for p in Path(path).parent.glob("*.py"))
        if getattr(mod, "_loaded_stamp", None) != stamp:
            mod = importlib.reload(mod)
            mod._loaded_stamp = stamp


_reload_if_updated()
import ui  # noqa: E402

for _name in ("mobilitygap.data", "mobilitygap.analysis", "mobilitygap", "ui"):     # stamp fresh imports too
    _m = sys.modules.get(_name)
    if _m is not None and not hasattr(_m, "_loaded_stamp"):
        _p = _m.__file__
        _m._loaded_stamp = os.path.getmtime(_p) if _name != "mobilitygap" else max(
            os.path.getmtime(p) for p in Path(_p).parent.glob("*.py"))
from ui import BLUE, BOYS, GIRLS, GROUP_COLORS, GROUP_DASH, GROUP_SYMBOLS, INK, MUTED, mg

st.set_page_config(page_title="Gender Gap Mobility", page_icon=str(Path(__file__).with_name("blank_icon.png")),
                   layout="wide")
ui.inject_css()
OUTCOME, RACE = ui.settings()
G = ui.gaps(RACE, OUTCOME)
UNIT = ui.OUTCOME_UNITS[OUTCOME]
SHORT = ui.OUTCOME_SHORT[OUTCOME]
WHO = "" if RACE == "pooled" else f"{mg.RACES[RACE]} "
GAP_AXIS = f"Gap ({ui.gap_words(OUTCOME)})"
NAMES = G.set_index("countyfips")["name"].sort_values()


def better_share(d: pd.DataFrame) -> float:
    return float(ui.girls_better(d["gap"], OUTCOME).mean())


X_LABELS = {"spend_apr": "April 2020 card spending change", "revenue_apr": "April 2020 small-business revenue change"}
TERM_LABELS = {"Intercept": "Intercept", **X_LABELS, **{v[1]: v[0] for v in mg.CONTROLS.values()}}
FAV, UNFAV = ui.favour_words(OUTCOME)


def headline_numbers() -> dict:
    """Everything the overview cards and the memo quote, computed once per version of the committed data."""
    return _headline_numbers(ui._stamp("counties.csv"))


@st.cache_data(show_spinner=False)
def _headline_numbers(stamp: float) -> dict:
    c = ui.counties()
    base = mg.gap_frame(c)
    t = mg.mean_gap_tests(base)
    prof = mg.outcome_profile(c)
    black = mg.outcome_profile(c, "black")
    hvo = mg.household_vs_own(c)
    d = mg.regression_sample(base)
    rt = mg.robustness_table(d)
    sup = mg.suppression(c)
    prec = mg.precision_table(base)
    sh, _ = mg.shrink(base)
    gg = mg.add_groups(sh)
    return {"t": t, "prof": prof, "black": black, "hvo": hvo, "rt": rt, "sup": sup, "prec": prec,
            "shock": mg.shock_table(gg), "base": sh, "d": d}


# ═══ 1. Overview ════════════════════════════════════════════════════════════════════════════════════
def overview() -> None:
    ui.hero("U.S. counties · children born 1978–83 · low-income families",
            "Where do boys from low-income families fall behind girls?",
            "Using the Opportunity Atlas, this compares the adult outcomes of <strong>boys and girls who grew up in "
            "the same county</strong>, in families at the 25th income percentile: household and own income, work, "
            "marriage and incarceration. It asks how precisely each county's gap is known, what the private-sector "
            "data of 2020 add, whose outcomes are withheld for privacy, and what a policymaker can conclude. "
            'Colour key: <span class="legend-chip chip-girls">purple = girls ahead</span> '
            '<span class="legend-chip chip-boys">green = boys ahead</span>.')

    h = headline_numbers()
    prof, black, hvo = h["prof"], h["black"], h["hvo"]
    ui.takeaway(
        f"Girls from low-income families end up in <strong>higher-income households</strong> than boys in "
        f"{prof.iloc[0]['Share where girls are ahead or higher']:.0%} of counties, but mostly through marriage: on "
        f"<strong>their own earnings, boys still out-rank girls</strong> almost everywhere. The exception is Black "
        f"children, whose boys trail girls on their own earnings and work as well.")

    t = mg.mean_gap_tests(G, OUTCOME)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Counties compared", f"{len(G):,}",
              help="Counties with both a boys' and a girls' estimate for this race and outcome.")
    c2.metric(f"Counties where {WHO}{ui.ahead_words(OUTCOME)}", f"{better_share(G):.0%}")
    c3.metric("Average gap, per county", ui.fmt_gap(t["mean_gap"], OUTCOME),
              help=f"95% CI {t['gap_lo']:+.2f} to {t['gap_hi']:+.2f}. Every county counts once.")
    c4.metric("Average gap, per child", ui.fmt_gap(t["wmean_gap"], OUTCOME),
              help=f"95% CI {t['wgap_lo']:+.2f} to {t['wgap_hi']:+.2f}. Counties weighted by their children with "
                   "below-median-income parents.")

    ui.section("The map", f"Each county's gap in {WHO}{SHORT} ({ui.OUTCOME_WHEN[OUTCOME]}). Raw estimates "
               "from small counties are noisy, so the default view adjusts each one for its reliability: precise "
               "counties keep their own estimate, noisy ones are pulled toward the average for counties of their size.")
    a, b, c = st.columns([1, 1.2, 1])
    adjusted = a.toggle("Adjust for reliability", value=True, key="map_adjusted",
                        help="Empirical Bayes: reliability = signal variance / (signal variance + SE²).")
    relative = b.radio("Colour each county by", ["Who is ahead", "Distance from the national average"],
                       horizontal=True, key="map_relative",
                       help="Who is ahead: 0 is the dividing line. Distance from the average: shows where the gap is "
                            "unusually large or small, which matters when nearly every county leans the same way.")
    states = ["All states"] + sorted(G["stateabbrev"].unique())
    state = c.selectbox("Zoom to a state", states, key="map_state")
    col = "gap_adj" if adjusted else "gap"
    m = G.copy()
    centre = 0.0
    if relative.startswith("Distance"):
        centre = float(mg.wmean(G["gap"], G["w"]))
        m["shown"] = m[col] - centre
        label = f"Gap minus the national per-child average ({centre:+.1f})"
    else:
        m["shown"] = m[col]
        label = f"Gap ({UNIT})"
    zmax = float(np.nanpercentile((m["shown"]).abs(), 95))
    fig = ui.county_map(m, "shown", f"{'Reliability-adjusted' if adjusted else 'Raw'} gap in {WHO}{SHORT}, "
                        "boys − girls" + (", relative to the national average" if centre else ""), label,
                        zmax=zmax, state=None if state == "All states" else state)
    if OUTCOME == "jail":                                   # more incarceration of boys = girls ahead = purple
        fig.update_traces(colorscale=ui.DIVERGING_REVERSED)
    view = m if state == "All states" else m[m["stateabbrev"] == state]
    ui.show(fig, view[["name", "gap", "gap_se", "gap_adj", "reliability", "w"]]
            .rename(columns={"name": "County", "gap": "Gap", "gap_se": "Standard error", "gap_adj": "Adjusted gap",
                             "reliability": "Reliability", "w": "Low-income children (2000)"})
            .sort_values("Adjusted gap", key=lambda s: mg.favour_key(s, OUTCOME)).round(2),
            note=f"{GAP_AXIS}. Purple = more in girls' favour, green = more in boys' favour"
                 + (" than the national average" if centre else "") + ". Grey = close to "
                 + ("the average." if centre else "0.") + " Counties without both estimates are blank.")

    ui.section("What the data say")
    st.markdown('<div class="cards-label">Headline findings · all races unless stated</div>', unsafe_allow_html=True)
    sh = h["shock"]
    full = h["rt"].iloc[2]
    q1 = h["prec"].iloc[0]
    cards = [
        ui.finding(f"{prof.loc['Household income rank', 'Share where girls are ahead or higher']:.0%}",
                   "of counties: low-income girls reach a higher household income rank than boys",
                   f"By {abs(prof.loc['Household income rank', 'Gap per child']):.1f} points for the average child, "
                   "and most in big urban counties."),
        ui.finding(f"{1 - prof.loc['Individual income rank', 'Share where girls are ahead or higher']:.0%}",
                   "of counties: boys out-rank girls on their own earnings",
                   f"By {prof.loc['Individual income rank', 'Gap per child']:.1f} points per child. Girls marry more "
                   f"({hvo.loc['Girls', 'Married in 2015 (%)']:.0f}% vs {hvo.loc['Boys', 'Married in 2015 (%)']:.0f}%) "
                   f"and their spouses rank far higher ({hvo.loc['Girls', 'Spouse' + chr(39) + 's own income rank (if married)']:.0f} "
                   f"vs {hvo.loc['Boys', 'Spouse' + chr(39) + 's own income rank (if married)']:.0f})."),
        ui.finding(f"{black.loc['Employment rate', 'Gap per child']:+.0f} pp",
                   "employment gap between Black boys and Black girls",
                   f"Black boys trail Black girls on their own earnings too "
                   f"({black.loc['Individual income rank', 'Gap per child']:+.1f} points), and are incarcerated "
                   f"{black.loc['Incarceration rate', 'Gap per child']:.0f} points more often."),
        ui.finding(f"{sh.iloc[0]['Card spending (%)']:.0f}% vs {sh.iloc[2]['Card spending (%)']:.0f}%",
                   "April 2020 card spending: counties most vs. least in girls' favour",
                   f"The link disappears once pre-2020 county traits are held fixed (slope "
                   f"{full['Slope']:+.3f}, p = {full['p-value']:.2f}): richer, denser, more educated counties had both "
                   "bigger drops and bigger gaps."),
        ui.finding(f"{q1['noise_share']:.0%}", "of the spread in small counties' gaps is sampling noise",
                   "So raw county rankings mostly rank luck. The maps and rankings here adjust for reliability."),
        ui.finding(f"{h['sup']['share']:.0%}", "of counties: Black boys' outcome is withheld for privacy",
                   f"{h['sup']['by_size'].iloc[0]['share_suppressed']:.0%} of the smallest counties, so the children "
                   "least likely to be counted are Black boys in small rural places."),
    ]
    for row in (cards[:3], cards[3:]):
        cols = st.columns(3)
        for c_, html_ in zip(cols, row):
            c_.markdown(html_, unsafe_allow_html=True)
        st.write("")

    with st.expander("How to use these dashboards", expanded=False):
        st.markdown(
            "- **Sidebar:** pick the outcome (household or own income, employment, marriage, incarceration) and the "
            "race of the children compared. Every dashboard updates, and the address bar keeps your choice so you can "
            "share the view.\n"
            "- **The gap:** how big it is, how it varies, and how household income differs from own earnings.\n"
            "- **Precision:** confidence intervals for any county, and why small counties should not be ranked raw.\n"
            "- **The 2020 shock:** what card and small-business data saw in 2020, and which counties they miss.\n"
            "- **Who's invisible:** where the Atlas withholds estimates to protect privacy.\n"
            "- **Regression lab:** add controls, weights and fixed effects to see whether the 2020 link survives.\n"
            "- **County explorer:** everything about one county, and how it compares.\n"
            "- **Policy memo:** what a policymaker can and cannot conclude, and the methods behind it all.\n\n"
            "Every chart has a **Show the numbers** table underneath it.")


# ═══ 2. The gap ═════════════════════════════════════════════════════════════════════════════════════
def gap_takeaway(t: dict) -> str:
    share = better_share(G)
    lean = ("girls" if share >= .5 else "boys")
    side = share if share >= .5 else 1 - share
    if OUTCOME == "married":
        return (f"{WHO}girls are married more often than {WHO}boys in {share:.0%} of counties, by "
                f"{abs(t['wmean_gap']):.1f} points for the average child.")
    return (f"In {side:.0%} of counties {WHO}{lean} do better on "
            f"{SHORT}; for the average child the gap is <strong>{ui.fmt_gap(t['wmean_gap'], OUTCOME)}</strong>. "
            "It is widest in the biggest counties, and the long tails are mostly small, noisy ones.")


def the_gap() -> None:
    ui.page_title("The gap, county by county",
                  f"How far {WHO}boys and girls from low-income families end up apart, in {SHORT} "
                  f"({ui.OUTCOME_WHEN[OUTCOME]}), and how much that depends on which counties you count.")
    t = mg.mean_gap_tests(G, OUTCOME)
    ui.takeaway(gap_takeaway(t))
    tabs = st.tabs(["Distribution", "Own vs. household income", "Boys vs. girls", "By county size", "By race",
                    "Is it real?"])

    with tabs[0]:
        per_child = st.radio("Count", ["Each county once", "Each low-income child"], horizontal=True,
                             key="hist_weight", help="Per child: each county counts by its number of children with "
                                                     "below-median-income parents, so Los Angeles outweighs a county "
                                                     "of 300.")
        child = per_child.startswith("Each low")
        d = G[G["w"].notna()] if child else G
        lo, hi = np.nanpercentile(G["gap"], [0.5, 99.5])
        fig = go.Figure()
        ahead = ui.girls_better(d["gap"], OUTCOME)
        names = ("Girls higher", "Boys higher") if OUTCOME == "married" else ("Girls ahead", "Boys ahead")
        for who, part, color, shape in [(names[0], d[ahead], GIRLS, ""), (names[1], d[~ahead], BOYS, "/")]:
            fig.add_trace(go.Histogram(
                x=part["gap"], y=part["w"] if child else None, histfunc="sum" if child else "count",
                histnorm=None, xbins=dict(start=np.floor(lo), end=np.ceil(hi), size=0.5), name=who,
                marker=dict(color=color, line=dict(color="white", width=1),
                            pattern=dict(shape=shape, fgcolor="white", fillmode="overlay", solidity=0.25)),
                hovertemplate=f"{who}<br>Gap %{{x}}<br>%{{y:,.0f}} " + ("children" if child else "counties")
                              + "<extra></extra>"))
        fig.update_layout(barmode="stack", legend=dict(orientation="h", y=1.1, x=0))
        med = mg.wquantile(d["gap"], d["w"], .5) if child else d["gap"].median()
        fig.add_vline(x=0, line=dict(color=INK, width=1.5))
        fig.add_vline(x=med, line=dict(color=INK, width=2, dash="dash"))
        fig.add_annotation(x=med, y=1, yref="paper", text=f"Median {med:+.1f}", showarrow=False,
                           xanchor="right" if med < 0 else "left", yanchor="top", font=dict(color=INK),
                           bgcolor="white", xshift=-4 if med < 0 else 4)
        ui.layout(fig, f"How the {WHO}gap in {SHORT} is spread across counties",
                  "Low-income children" if child else "Counties", 400, GAP_AXIS)
        fig.update_xaxes(range=[lo, hi])
        unit = "Low-income children" if child else "Counties"
        counts, edges = np.histogram(d["gap"].clip(lo, hi), bins=np.arange(np.floor(lo), np.ceil(hi) + .5, .5),
                                     weights=d["w"] if child else None)
        ui.show(fig, pd.DataFrame({"Gap from": edges[:-1], "Gap to": edges[1:], unit: counts.round()})
                .loc[lambda t_: t_[unit] > 0],
                note="Solid line: no gap. Dashed line: the median. Hatched bars: boys ahead. The long tails are "
                     "mostly small, noisy counties (see Precision).")

    with tabs[1]:
        st.write("Household income adds a spouse's earnings to one's own, so it mixes two things: how much a person "
                 "earns, and whether and whom they marry. Comparing the outcomes side by side separates them.")
        prof = mg.outcome_profile(ui.counties(), RACE)
        fig = go.Figure()
        for name, color, sym in [("Gap per county", BLUE, "circle"), ("Gap per child", GIRLS, "diamond")]:
            fig.add_trace(go.Scatter(x=prof[name], y=prof.index, mode="markers", name=name.replace("Gap ", "").capitalize(),
                                     marker=dict(size=14, color=color, symbol=sym, line=dict(color="white", width=1.5)),
                                     hovertemplate="%{y}: %{x:+.2f}<extra></extra>"))
        fig.add_vline(x=0, line=dict(color=INK, width=1))
        ui.layout(fig, f"{WHO}boys − girls on every outcome", "", 330,
                  "Gap in points (ranks) or percentage points (rates)")
        fig.update_yaxes(autorange="reversed", showgrid=False)
        ui.show(fig, prof.drop(columns="key").reset_index().round(3),
                note="Ranks and rates are both on a 0–100 scale. For income and employment, below 0 = girls ahead; "
                     "for incarceration, above 0 = boys incarcerated more; for marriage, below 0 = girls married more "
                     "often. Each outcome uses the counties where it is published.")

        hvo = mg.household_vs_own(ui.counties(), RACE)
        cols = ["Own income rank", "Household income rank", "Married in 2015 (%)", "Spouse's own income rank (if married)"]
        fig = go.Figure()
        for who, color, pat in [("Boys", BOYS, "/"), ("Girls", GIRLS, "")]:
            fig.add_trace(go.Bar(x=cols, y=hvo.loc[who, cols], name=f"{WHO}{who.lower()}".capitalize(),
                                 marker=dict(color=color, pattern=dict(shape=pat, fgcolor="white", fillmode="overlay",
                                                                       solidity=0.25)),
                                 text=[f"{v:.0f}" for v in hvo.loc[who, cols]], textposition="outside",
                                 textfont=dict(color=INK), hovertemplate="%{x}: %{y:.1f}<extra>" + who + "</extra>"))
        ui.layout(fig, f"Why household and own income tell different stories ({WHO}children, per child)",
                  "Rank or %", 380)
        fig.update_layout(barmode="group", yaxis_range=[0, max(75, float(hvo.loc[["Boys", "Girls"], cols].max().max()) + 10)])
        ui.show(fig, hvo.round(2).rename_axis("").reset_index(),
                note=f"{hvo.attrs['counties']:,} counties with every estimate for both sexes, weighted by low-income "
                     "children. The spouse's rank is their own individual income rank, among those married in 2015.")
        g_own = hvo.loc["Gap: boys − girls", "Own income rank"]
        g_hh = hvo.loc["Gap: boys − girls", "Household income rank"]
        st.markdown(
            f"On their **own earnings**, {WHO}boys rank **{g_own:+.1f}** points relative to girls; on "
            f"**household income** the gap is **{g_hh:+.1f}**. "
            + ("The swing comes from marriage: girls are married more often, and their spouses earn far more than "
               "boys' spouses do, so a household measure credits girls with their partners' pay."
               if g_own > 0 > g_hh else
               "Here the two measures point the same way: boys are behind on their own earnings as well, so the "
               "household gap is not just a matter of marriage."))

        sz = mg.gap_by_size(ui.counties(), race=RACE)
        fig = go.Figure()
        for (name, color, dash, sym) in zip(sz.columns, [GIRLS, BOYS, BLUE, ui.PINK], ["solid", "dash", "dot", "dashdot"],
                                            ["circle", "diamond", "square", "triangle-up"]):
            fig.add_trace(go.Scatter(x=sz.index.astype(str), y=sz[name], name=name, mode="lines+markers",
                                     line=dict(color=color, width=2.5, dash=dash), marker=dict(size=9, symbol=sym),
                                     hovertemplate="%{x}: %{y:+.2f}<extra>" + name + "</extra>"))
        fig.add_hline(y=0, line=dict(color=INK, width=1))
        ui.layout(fig, f"{WHO}boys − girls by county size", "Mean gap (each county once)", 400,
                  "County size: fifths of the low-income child count")
        fig.update_layout(legend=dict(y=1.14, yanchor="bottom"), margin=dict(t=50))
        own, emp = sz["Individual income rank"], sz["Employment rate"]
        ui.show(fig, sz.round(2).rename_axis("County size").reset_index(),
                note=f"From the smallest to the largest fifth of counties, the own-income gap moves from "
                     f"{own.iloc[0]:+.1f} to {own.iloc[-1]:+.1f} points and the employment gap from {emp.iloc[0]:+.1f} "
                     f"to {emp.iloc[-1]:+.1f}: boys do relatively worse on their own earnings in bigger counties, which "
                     "is where girls' household advantage is largest.")

    with tabs[2]:
        fig = go.Figure()
        for r, sym, col in zip(mg.REGIONS, ["circle", "square", "diamond", "triangle-up"], [GIRLS, BLUE, BOYS, ui.PINK]):
            s = G[G["region"] == r]
            fig.add_trace(go.Scatter(
                x=s["girls"], y=s["boys"], mode="markers", name=r,
                marker=dict(size=np.clip(np.sqrt(s["w"].fillna(s["w"].median())) / 9, 3, 26), color=col, opacity=.55,
                            symbol=sym, line=dict(color="white", width=.5)),
                customdata=np.c_[s["name"], s["gap"].round(2)],
                hovertemplate="<b>%{customdata[0]}</b><br>Girls %{x:.1f}, boys %{y:.1f}<br>Gap %{customdata[1]}<extra></extra>"))
        lo, hi = np.nanpercentile(pd.concat([G["boys"], G["girls"]]), [0.3, 99.7])
        fig.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", name="Boys = girls",
                                 line=dict(color=INK, width=1.5, dash="dash"), hoverinfo="skip"))
        ui.layout(fig, f"{WHO}boys vs. girls in the same county (dot size = low-income children)",
                  f"Boys' {SHORT}", 560, f"Girls' {SHORT}")
        fig.update_xaxes(range=[lo, hi]); fig.update_yaxes(range=[lo, hi], scaleanchor="x")
        ui.show(fig, G[["name", "region", "girls", "boys", "gap", "w"]].rename(columns={
            "name": "County", "region": "Region", "girls": "Girls", "boys": "Boys", "gap": "Gap",
            "w": "Low-income children (2000)"}).round(2),
            note=f"Correlation between boys and girls across counties: {G['boys'].corr(G['girls']):.2f}. "
                 "Places that are good for one tend to be good for the other; the gap is a shift on top of that. "
                 "Marker shape shows the region.")

    with tabs[3]:
        st.write("Counties split by their number of children with below-median-income parents. Within each group, "
                 "every county counts once.")
        tab = mg.size_table(G, outcome=OUTCOME)
        d = G[G["w"].notna()].assign(size=lambda x: mg.analysis.size_groups(x))
        ci = d.groupby("size", observed=True)["gap"].agg(["mean", "sem"])
        fig = go.Figure(go.Bar(
            x=[f"{k}<br><b>{v:+.2f}</b>" for k, v in zip(tab.index.astype(str), tab["mean_gap"])], y=tab["mean_gap"],
            marker=dict(color=[GIRLS, BLUE, BOYS],
                                                                    pattern=dict(shape=["", "/", "."], fgcolor="white", fillmode="overlay", solidity=0.25)),
            error_y=dict(type="data", array=1.96 * ci["sem"], color=INK, thickness=1.5, width=6),
            hovertemplate="%{y:+.2f}<extra></extra>"))
        ui.layout(fig, f"Average {WHO}gap in {SHORT} by county size", f"Mean gap ({UNIT})", 380)
        ui.show(fig, tab.reset_index().rename(columns={
            "size": "County size", "counties": "Counties", "median_children": "Median children",
            "mean_gap": "Mean gap", "median_gap": "Median gap", "sd_gap": "SD of gap",
            "share_girls_ahead": f"Share where {ui.ahead_words(OUTCOME)}"}).round(3),
            note="Bars show 95% confidence intervals. Bars are also patterned so groups differ by more than colour.")
        st.dataframe(mg.summary_table(G).round(2).rename_axis("Statistic"), width="stretch")
        st.caption("Per county: every county counts once (the typical place). Per child: counties weighted by their "
                   "low-income children (where the typical child grew up). The two differ because the biggest "
                   "counties have the biggest gaps.")

    with tabs[4]:
        rg = mg.race_gaps(ui.counties(), OUTCOME)
        fig = go.Figure()
        for name, col, sym in [("Mean gap (per county)", BLUE, "circle"), ("Mean gap (per child)", GIRLS, "diamond")]:
            fig.add_trace(go.Scatter(x=rg[name], y=rg.index, mode="markers",
                                     name=name.replace("Mean gap ", "").strip("()").capitalize(),
                                     marker=dict(size=14, color=col, symbol=sym, line=dict(color="white", width=1.5)),
                                     hovertemplate="%{y}: %{x:+.2f}<extra></extra>"))
        fig.add_vline(x=0, line=dict(color=INK, width=1))
        ui.layout(fig, f"The gender gap in {SHORT} within each race", "", 330, GAP_AXIS)
        fig.update_yaxes(autorange="reversed", showgrid=False)
        ui.show(fig, rg.reset_index().round(3),
                note="Each race is measured on the counties where both its boys' and girls' estimates are published, "
                     "so the sets of counties differ.")

    with tabs[5]:
        st.write("Is the average gap more than chance? Each county contributes both a boys' and a girls' estimate, so "
                 "the paired test is the right one.")
        rows = pd.DataFrame([
            ("Mean, boys", f"{t['mean_boys']:.2f}"), ("Mean, girls", f"{t['mean_girls']:.2f}"),
            ("Mean gap (per county), 95% CI", f"{t['mean_gap']:+.2f} [{t['gap_lo']:+.2f}, {t['gap_hi']:+.2f}]"),
            ("Mean gap (per child), 95% CI", f"{t['wmean_gap']:+.2f} [{t['wgap_lo']:+.2f}, {t['wgap_hi']:+.2f}]"),
            ("Paired t-test (same county)", f"t = {t['paired_t']:.1f}, p = {t['paired_p']:.1e}"),
            ("Correlation, boys and girls", f"{t['corr']:.2f}"),
        ], columns=["Statistic", "Value"])
        st.dataframe(rows, hide_index=True, width="stretch")
        st.caption("The tests describe counties, not children, and take each county's estimate as given. The per-child "
                   "interval weights counties by their low-income children and uses robust (HC1) standard errors.")


# ═══ 3. Precision ═══════════════════════════════════════════════════════════════════════════════════
DEFAULT_COUNTIES = [24033, 24031, 24510, 6037, 17031, 56027]


def precision() -> None:
    ui.page_title("How precisely do we know each county's gap?",
                  "Every Atlas number is an estimate from a finite number of children. The gap's standard error "
                  "combines the boys' and girls' errors: SE = √(SE²boys + SE²girls); 95% CI = gap ± 1.96 × SE.")
    p_tab = mg.precision_table(G)
    ui.takeaway(f"Big counties' gaps are known to within about ±{p_tab.iloc[-1]['median_ci_width'] / 2:.1f} {UNIT}; "
                f"the smallest counties' to within ±{p_tab.iloc[0]['median_ci_width'] / 2:.1f}, so "
                f"{p_tab.iloc[0]['noise_share']:.0%} of their spread is noise. Rank counties on the adjusted gap.")
    tabs = st.tabs(["Compare counties", "Small counties are noisy", "Rankings: raw vs. adjusted"])

    with tabs[0]:
        default = [f for f in DEFAULT_COUNTIES if f in NAMES.index]
        pick = st.multiselect("Counties to show", list(NAMES.index), default=default, format_func=NAMES.get,
                              key="ci_pick", max_selections=15,
                              help="Type to search. Up to 15 counties.")
        if not pick:
            st.info("Choose at least one county above to see its confidence interval.")
        else:
            d = G.set_index("countyfips").loc[pick].reset_index()
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=d["gap"], y=d["name"], mode="markers", name="Raw estimate (95% CI)",
                                     error_x=dict(type="data", array=1.96 * d["gap_se"], color=GIRLS, thickness=2, width=6),
                                     marker=dict(size=11, color=GIRLS, symbol="circle"),
                                     customdata=np.c_[d["ci_low"], d["ci_high"], d["w"]],
                                     hovertemplate="%{y}: %{x:+.2f} [%{customdata[0]:+.2f}, %{customdata[1]:+.2f}]"
                                                   "<br>%{customdata[2]:,.0f} children<extra></extra>"))
            fig.add_trace(go.Scatter(x=d["gap_adj"], y=d["name"], mode="markers", name="Reliability-adjusted",
                                     marker=dict(size=12, color=BOYS, symbol="diamond-open", line=dict(width=2.5)),
                                     hovertemplate="%{y}: adjusted %{x:+.2f}<extra></extra>"))
            fig.add_vline(x=0, line=dict(color=INK, width=1))
            fig.add_vline(x=G["gap"].median(), line=dict(color=MUTED, width=1.5, dash="dash"),
                          annotation_text=f"Median county {G['gap'].median():+.1f}", annotation_position="top",
                          annotation_font_color=INK)
            ui.layout(fig, f"{WHO}gap with 95% confidence intervals", "", 120 + 46 * len(d), GAP_AXIS)
            fig.update_yaxes(autorange="reversed", showgrid=False)
            ui.show(fig, d[["name", "boys", "girls", "gap", "gap_se", "ci_low", "ci_high", "gap_adj", "w"]].rename(
                columns={"name": "County", "boys": "Boys", "girls": "Girls", "gap": "Gap", "gap_se": "SE",
                         "ci_low": "95% CI low", "ci_high": "95% CI high", "gap_adj": "Adjusted gap",
                         "w": "Low-income children (2000)"}).round(2))

        st.markdown('<h2 class="chart-title">Do two counties really differ?</h2>', unsafe_allow_html=True)
        a, b = st.columns(2)
        ca = a.selectbox("First county", list(NAMES.index), index=list(NAMES.index).index(24033) if 24033 in NAMES.index else 0,
                         format_func=NAMES.get, key="cmp_a")
        cb = b.selectbox("Second county", list(NAMES.index), index=list(NAMES.index).index(24031) if 24031 in NAMES.index else 1,
                         format_func=NAMES.get, key="cmp_b")
        if ca == cb:
            st.warning("Pick two different counties to compare.")
        else:
            r = mg.compare(G, ca, cb)
            verdict = ("**They differ** at the 5% level." if abs(r["z"]) > 1.96 else
                       "**We can't tell them apart**: the difference is within what sampling noise could produce.")
            st.markdown(f"{r['a']} minus {r['b']}: **{r['diff']:+.2f}** {UNIT} (SE {r['se']:.2f}, "
                        f"95% CI {r['lo']:+.2f} to {r['hi']:+.2f}; z = {r['z']:.2f}, p = {r['p']:.3f}). {verdict}")

    with tabs[1]:
        p = p_tab
        d = G[G["w"].notna()].assign(size=lambda x: mg.analysis.size_groups(x, "quintiles"))
        med = d.groupby("size", observed=True).agg(x=("w", "median"), y=("gap_se", "median"))
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=d["w"], y=d["gap_se"], mode="markers", name="One county",
                                 marker=dict(size=5, color=BLUE, opacity=.35), customdata=d["name"],
                                 hovertemplate="%{customdata}<br>%{x:,.0f} children, SE %{y:.2f}<extra></extra>"))
        fig.add_trace(go.Scatter(x=med["x"], y=med["y"], mode="lines+markers", name="Median of each size fifth",
                                 line=dict(color=GIRLS, width=3), marker=dict(size=11, symbol="diamond", color=GIRLS),
                                 hovertemplate="%{x:,.0f} children: median SE %{y:.2f}<extra></extra>"))
        ui.layout(fig, "Smaller counties have far noisier gaps", f"Standard error of the gap ({UNIT}, log scale)",
                  440, "Low-income children in the county (log scale)")
        fig.update_xaxes(type="log"); fig.update_yaxes(type="log")
        ui.show(fig, p.reset_index().rename(columns={
            "size": "Size fifth", "counties": "Counties", "median_children": "Median children",
            "median_se": "Median SE", "median_ci_width": "Median CI width", "sd_gap": "SD of gap",
            "share_ci_excludes_0": "Share whose CI excludes 0", "noise_share": "Share of spread that is noise"}).round(3))
        q1, q5 = p.iloc[0], p.iloc[-1]
        st.markdown(f"In the smallest fifth of counties the median confidence interval is **{q1['median_ci_width']:.1f}** "
                    f"{UNIT} wide, against **{q5['median_ci_width']:.1f}** in the largest. Sampling noise accounts for "
                    f"about **{q1['noise_share']:.0%}** of the spread of gaps among the smallest counties and "
                    f"**{q5['noise_share']:.0%}** among the largest, so the extreme gaps are mostly noise.")

    with tabs[2]:
        st.write("Rank counties by their raw gap and the top and bottom fill up with tiny counties, by chance. "
                 "Adjusting for reliability fixes that: only counties whose estimates are both extreme *and* precise "
                 "stay at the ends.")
        n = st.slider("How many counties", 5, 25, 10, key="rank_n")
        a, b = st.columns(2)
        cols = ["name", "gap", "gap_se", "gap_adj", "w"]
        ren = {"name": "County", "gap": "Raw gap", "gap_se": "SE", "gap_adj": "Adjusted gap", "w": "Children"}
        def side(d, c):
            return d.assign(_k=mg.favour_key(d[c], OUTCOME)).nsmallest(n, "_k")
        a.markdown(f'<h2 class="chart-title">{FAV}, by raw gap</h2>', unsafe_allow_html=True)
        a.dataframe(side(G, "gap")[cols].rename(columns=ren).round(2), hide_index=True, width="stretch")
        b.markdown(f'<h2 class="chart-title">{FAV}, adjusted</h2>', unsafe_allow_html=True)
        b.dataframe(side(G, "gap_adj")[cols].rename(columns=ren).round(2), hide_index=True, width="stretch")
        info = mg.shrink(mg.gap_frame(ui.counties(), RACE, OUTCOME))[1]
        st.caption(f"Adjusted gap = size-group mean + reliability × (raw − size-group mean), with reliability = "
                   f"signal variance ÷ (signal variance + SE²). Size-group means run from "
                   f"{info['priors'].iloc[0]:+.2f} (smallest fifth) to {info['priors'].iloc[-1]:+.2f} (largest): "
                   f"shrinking toward them, rather than one national mean, avoids pulling small counties toward the "
                   f"big-county gap. Of the total spread across counties (SD {info['total_sd']:.2f}), the part that "
                   f"is real signal has SD {info['signal_sd']:.2f}.")


# ═══ 4. The 2020 shock ══════════════════════════════════════════════════════════════════════════════
SERIES = {"spend": ("Card spending (Affinity)", "spend_apr"),
          "revenue": ("Small-business revenue (Womply)", "revenue_apr"),
          "merchants": ("Open small businesses (Womply)", "merchants_apr")}


def shock() -> None:
    ui.page_title("What firms' data saw in 2020, and what they missed",
                  "Card processors and small-business software firms shared their data during COVID-19. Each value "
                  "is a % change against the county's <em>own</em> January 2020 level (seasonally adjusted), not a "
                  "dollar amount, so it compares changes, not spending levels.")
    a, b, c = st.columns(3)
    by = a.selectbox("Group counties by", list(mg.GROUPINGS), format_func=lambda k: mg.GROUPINGS[k][0], key="shock_by",
                     help="Terciles are cut on all counties in the sample, before any firm coverage. Gap terciles run "
                          "from most to least in girls' favour.")
    series = b.selectbox("Measure", list(SERIES), format_func=lambda k: SERIES[k][0], key="shock_series")
    with c:
        weighted = st.toggle("Weight by population", value=True, key="shock_w",
                             help="On: the change for the average person. Off: the average county.")
        adjusted = st.toggle("Cut gap terciles on the adjusted gap", value=True, key="shock_adj",
                             disabled=by != "gap",
                             help="On: terciles of the reliability-adjusted gap, so the extreme thirds are not filled "
                                  "with small counties whose raw gaps are noise. Off: terciles of the raw gap.")
    gg = mg.add_groups(G, by, OUTCOME, adjusted)
    labels = list(gg["group"].cat.categories)
    col = SERIES[series][1]
    tab = mg.shock_table(gg, weighted)
    metric_col = {"spend": "Card spending (%)", "revenue": "Small-business revenue (%)",
                  "merchants": "Open small businesses (%)"}[series]
    cols = st.columns(3)
    for cc, lab in zip(cols, labels):
        n = int(gg.loc[(gg["group"] == lab), col].notna().sum())
        cc.metric(f"{lab}: April 2020", f"{tab.loc[lab, metric_col]:+.1f}%", help=f"{n:,} counties with data.")

    if by == "gap":
        first, last = tab.loc[labels[0], metric_col], tab.loc[labels[-1], metric_col]
        ui.takeaway(f"{SERIES[series][0].split(' (')[0]} fell {abs(first):.0f}% in the counties most in girls' favour "
                    f"and {abs(last):.0f}% in the least. A real difference, but those counties were also bigger, "
                    "richer and denser before 2020, and that explains it (see the Regression lab).")
    tabs = st.tabs(["Week by week", "April 2020 by county", "Who the data can see"])
    with tabs[0]:
        w = mg.weekly_by_group(ui.weekly(), gg, series, weighted)
        fig = go.Figure()
        for lab, color, dash, sym in zip(labels, GROUP_COLORS, GROUP_DASH, GROUP_SYMBOLS):
            s = w[w["group"] == lab]
            fig.add_trace(go.Scatter(x=s["week"], y=s["value"], name=lab, mode="lines+markers",
                                     line=dict(color=color, width=2.5, dash=dash),
                                     marker=dict(symbol=sym, size=6, color=color, maxdisplayed=26),
                                     hovertemplate="Week of %{x|%b %d, %Y}: %{y:+.1f}%<extra>" + lab + "</extra>"))
        fig.add_hline(y=0, line=dict(color=INK, width=1))
        fig.add_vrect(x0="2020-04-01", x1="2020-04-30", fillcolor="rgba(106,31,176,.08)", line_width=0,
                      annotation_text="April 2020", annotation_position="top left", annotation_font_color=INK)
        ui.layout(fig, f"{SERIES[series][0]} by {mg.GROUPINGS[by][0].lower()}, 2020–21",
                  "% change vs. January 2020", 440)
        fig.update_layout(hovermode="x unified")
        piv = w.pivot(index="week", columns="group", values="value").round(1).reset_index()
        piv["week"] = piv["week"].dt.date
        ui.show(fig, piv, note="Weekly averages of the tracker's 7-day series. Only counties with April 2020 data are "
                               "included, so each line follows the same counties throughout.")

    with tabs[1]:
        d = gg.dropna(subset=[col])
        fig = go.Figure()
        for lab, color, sym in zip(labels, GROUP_COLORS, GROUP_SYMBOLS):
            s = d[d["group"] == lab]
            fig.add_trace(go.Scatter(x=s["gap_adj"], y=s[col], mode="markers", name=lab,
                                     marker=dict(size=np.clip(np.sqrt(s["county_pop2019"]) / 60, 3, 22), color=color,
                                                 symbol=sym, opacity=.5, line=dict(color="white", width=.5)),
                                     customdata=s["name"],
                                     hovertemplate="%{customdata}<br>Adjusted gap %{x:+.2f}, April %{y:+.1f}%<extra></extra>"))
        bins = d.assign(b=pd.qcut(d["gap_adj"], 20, duplicates="drop")).groupby("b", observed=True).agg(
            x=("gap_adj", "mean"), y=(col, "mean"))
        fig.add_trace(go.Scatter(x=bins["x"], y=bins["y"], mode="lines+markers", name="Average of 20 equal-size bins",
                                 line=dict(color=INK, width=2), marker=dict(size=7, color=INK)))
        fig.add_hline(y=0, line=dict(color=MUTED, width=1))
        ui.layout(fig, f"Each county's gap and its April 2020 {SERIES[series][0].split(' (')[0].lower()}",
                  "% change vs. January 2020", 480, "Reliability-adjusted " + GAP_AXIS[0].lower() + GAP_AXIS[1:])
        ui.show(fig, d[["name", "group", "gap", "gap_adj", col, "county_pop2019"]].rename(columns={
            "name": "County", "group": "Group", "gap": "Gap", "gap_adj": "Adjusted gap", col: "April 2020 change (%)",
            "county_pop2019": "Population 2019"}).round(2),
            note=f"Correlation across counties: {d['gap_adj'].corr(d[col]):.2f} (raw gap: {d['gap'].corr(d[col]):.2f}). "
                 "Dot size = 2019 population.")
        an = mg.anova(gg, col)
        st.markdown(f"Unweighted group means {', '.join(f'{m:+.1f}%' for m in an['means'])} "
                    f"(one-way ANOVA F = {an['F']:.1f}, p = {an['p']:.1e}). The groups differ, but the link is weak "
                    "and, as the Regression lab shows, pre-2020 county traits explain it.")
        st.dataframe(tab.round(1), width="stretch")

    with tabs[2]:
        st.write("Both firms mask small counties (Affinity: under $70,000 average daily card spending; Womply: under "
                 "$250,000 monthly small-business revenue or fewer than 3 businesses). Affinity places spending where "
                 "the **cardholder lives**; Womply places revenue where the **business** is, and sees only small "
                 "businesses that accept cards. Cash-paying and unbanked households are invisible to both.")
        cov = pd.concat({"Card spending (Affinity)": mg.coverage_table(G, "spend_apr"),
                         "Small-business revenue (Womply)": mg.coverage_table(G, "revenue_apr")})
        st.dataframe(cov.round(3).rename_axis(["Data source", "Counties"]), width="stretch")
        cg = mg.coverage_by_group(gg)
        fig = go.Figure()
        for name, color, pat in [("Card data: share of children", GIRLS, ""), ("Small-business data: share of children", BOYS, "/")]:
            fig.add_trace(go.Bar(x=cg.index.astype(str), y=100 * cg[name], name=name.split(":")[0],
                                 marker=dict(color=color, pattern=dict(shape=pat, fgcolor="white", fillmode="overlay", solidity=0.25)),
                                 text=[f"{v:.0f}%" for v in 100 * cg[name]], textposition="outside",
                                 textfont=dict(color=INK), hovertemplate="%{x}: %{y:.0f}%<extra></extra>"))
        ui.layout(fig, "Share of each group's low-income children living in counties the data cover",
                  "% of children", 380)
        fig.update_layout(barmode="group", yaxis_range=[0, 110])
        ui.show(fig, cg.reset_index().round(3),
                note="If coverage differs across groups, a comparison of groups is partly a comparison of which "
                     "counties each firm happens to see.")


# ═══ 5. Who's invisible ═════════════════════════════════════════════════════════════════════════════
def visibility() -> None:
    ui.page_title("Whose outcomes are withheld?",
                  "To protect privacy, the Atlas does not publish an estimate when too few children of a group live in "
                  "a county: a published average of a handful of children could reveal one family's income or "
                  "incarceration. A missing value here means withheld, never zero.")
    a, b, c = st.columns(3)
    race = a.selectbox("Race", ["black", "hisp", "white", "pooled"], format_func=mg.RACES.get, key="vis_race")
    sex = b.selectbox("Sex", ["male", "female", "pooled"], format_func=mg.SEXES.get, key="vis_sex")
    outcome = c.selectbox("Outcome", list(mg.OUTCOME_VARS), format_func=mg.OUTCOME_VARS.get, key="vis_outcome")
    s = mg.suppression(ui.counties(), race, sex, outcome)
    who = f"{mg.RACES[race]} {mg.SEXES[sex].lower()}" if race != "pooled" else mg.SEXES[sex].lower()
    who_pos = who + ("'" if who.endswith("s") else "'s")          # "Black boys'", "boys and girls'"
    k1, k2, k3 = st.columns(3)
    k1.metric("Counties where it is withheld", f"{s['suppressed']:,} of {s['n']:,}")
    k2.metric("Share of counties", f"{s['share']:.1%}")
    k3.metric("Share of the 2019 population living there", f"{s['pop_share_hidden']:.1%}")

    tabs = st.tabs(["Map", "By size and region", "What the hidden counties look like"])
    with tabs[0]:
        d = ui.counties()[["countyfips", "countyname", "stateabbrev"]].merge(s["flags"], on="countyfips")
        d["name"] = d["countyname"] + ", " + d["stateabbrev"]
        d["status"] = d["suppressed"].astype(int)
        d["gap_se"] = 0
        fig = ui.county_map(d, "status", f"Where {who_pos} {mg.OUTCOME_VARS[outcome].lower()} is withheld",
                            "Status", colorscale=[[0, "#e9e6f2"], [0.5, "#e9e6f2"], [0.5, "#4a1380"], [1, "#4a1380"]],
                            zmid=None, zmax=1, customdata=np.c_[d["name"], np.where(d["suppressed"], "Withheld", "Published")],
                            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<extra></extra>")
        fig.update_traces(zmin=0, zmax=1, colorbar=dict(tickvals=[0.25, 0.75], ticktext=["Published", "Withheld"],
                                                        title=dict(text="")))
        ui.show(fig, d[["name", "suppressed"]].rename(columns={"name": "County", "suppressed": "Withheld"}),
                note="Dark = withheld, light = published (contrast 9:1). Hover or use the table for any county.")

    with tabs[1]:
        a, b = st.columns(2)
        for col_, key, title in [(a, "by_size", "By county size (low-income children)"), (b, "by_region", "By Census region")]:
            t = s[key]
            fig = go.Figure(go.Bar(x=t.index.astype(str), y=100 * t["share_suppressed"],
                                   marker=dict(color="#4a1380"), text=[f"{v:.0%}" for v in t["share_suppressed"]],
                                   textposition="outside", textfont=dict(color=INK),
                                   hovertemplate="%{x}: %{y:.0f}% withheld<extra></extra>"))
            ui.layout(fig, title, "% of counties withheld", 360)
            fig.update_yaxes(range=[0, 110])
            with col_:
                ch = s[f"{key}_chi2"]
                ui.show(fig, t.reset_index().round(3),
                        note=f"χ² = {ch['chi2']:.0f}, {ch['dof']} df, p = {ch['p']:.1e}." if pd.notna(ch["chi2"]) else None)

    with tabs[2]:
        base = mg.gap_frame(ui.counties()).merge(s["flags"], on="countyfips")
        base["visible"] = np.where(base["suppressed"], np.nan, 1.0)
        t = mg.coverage_table(base, "visible").rename(index={"Covered": f"{who.capitalize()}: published",
                                                             "Not covered": f"{who.capitalize()}: withheld"})
        st.dataframe(t.round(3).rename_axis(t.index.name or "Group"), width="stretch")
        st.caption("Compared on the all-race boys-minus-girls gap and on size. The withheld counties are small, mostly "
                   "rural places with few children of that group, so a national average built only from published "
                   "counties describes the children in larger, more diverse places.")


# ═══ 6. Regression lab ══════════════════════════════════════════════════════════════════════════════
def regression() -> None:
    ui.page_title("Regression lab: is the 2020 link anything more than what places were already like?",
                  f"Outcome: the county's boys-minus-girls gap in {WHO}{SHORT}. Main regressor: the April 2020 "
                  "change. Add pre-2020 controls, change the weighting and standard errors, and see how much of the "
                  "slope survives.")
    a, b, c = st.columns([1.3, 1, 1.2])
    xvar = a.selectbox("Main regressor", ["spend_apr", "revenue_apr"], format_func=X_LABELS.get, key="reg_x")
    se = b.radio("Standard errors", ["cluster", "HC1"], format_func={"HC1": "Robust (HC1)",
                                                                     "cluster": "Clustered by state"}.get,
                 key="reg_se", help="Clustering allows counties in the same state to share shocks.")
    weights = c.selectbox("Weighting", list(mg.WEIGHTS), format_func=mg.WEIGHTS.get, key="reg_weights",
                          help="Precision weights count each county by how exactly its gap is measured (1 / SE²), "
                               "so noisy small counties count less.")
    chosen = st.multiselect("Controls for your model", list(mg.CONTROLS), default=list(mg.BASE_CONTROLS),
                            format_func=lambda k: mg.CONTROLS[k][0], key="reg_controls")
    fe = st.toggle("Add state fixed effects to your model", value=False, key="reg_fe",
                   help="Compares counties only with others in the same state.")
    d = mg.regression_sample(G, xvar)
    if len(d) < 30:
        st.warning("Too few counties have this regressor for this group. Try card spending or all races.")
        return
    specs = {"(1) No controls": ((), False), "(2) + size, region, mobility": (mg.BASE_CONTROLS, False),
             "(3) + income, density, poverty, college": (mg.FULL_CONTROLS, False),
             "(4) + state fixed effects": (mg.FULL_CONTROLS, True), "Your model": (tuple(chosen), fe)}
    rows = {k: mg.coef_row(mg.regress(d, v, xvar, se, weights, f), xvar) for k, (v, f) in specs.items()}
    res = pd.DataFrame(rows).T
    sd_gap = d["gap"].std()
    base, full, mine = res.iloc[0], res.iloc[2], res.loc["Your model"]
    ui.takeaway(
        f"Without controls, a 10-point smaller April 2020 drop goes with a gap {10 * base['Slope']:+.2f} {UNIT}. "
        f"Holding fixed what counties were already like before 2020, it is <strong>{10 * full['Slope']:+.2f}</strong> "
        f"(95% CI {10 * full['95% CI low']:+.2f} to {10 * full['95% CI high']:+.2f}): "
        + ("the link is explained by pre-2020 differences between places." if full["p-value"] > .05 else
           "some link remains, but it describes places, not an effect of 2020."))

    fig = go.Figure(go.Scatter(
        x=10 * res["Slope"], y=res.index, mode="markers",
        error_x=dict(type="data", symmetric=False, array=10 * (res["95% CI high"] - res["Slope"]),
                     arrayminus=10 * (res["Slope"] - res["95% CI low"]), color=GIRLS, thickness=2, width=6),
        marker=dict(size=13, symbol=["circle", "square", "diamond", "triangle-up", "star"],
                    color=[GIRLS, BLUE, BOYS, ui.PINK, ui.ACCENT]),
        hovertemplate="%{y}: %{x:+.3f}<extra></extra>"))
    fig.add_vline(x=0, line=dict(color=INK, width=1))
    ui.layout(fig, f"Change in the gap for a 10-point smaller April 2020 drop ({UNIT})", "", 360,
              "Slope × 10, with 95% confidence interval")
    fig.update_yaxes(autorange="reversed", showgrid=False)
    ui.show(fig, res.reset_index().rename(columns={"index": "Model"}).round(4),
            note=f"{len(d):,} counties with data and every control, the same in every model. "
                 f"{mg.WEIGHTS[weights]}; {'state-clustered' if se == 'cluster' else 'robust (HC1)'} standard errors. "
                 "Marker shape identifies the model.")
    st.markdown(f"**In plain terms:** in your model, comparing two otherwise similar counties whose April 2020 "
                f"{'spending' if xvar == 'spend_apr' else 'revenue'} fell 10 points apart, the gap differs by "
                f"**{abs(10 * mine['Slope']):.2f}** {UNIT}, which is {abs(10 * mine['Slope']) / sd_gap:.0%} of the "
                f"typical spread between counties (SD {sd_gap:.2f}). The 2020 change explains "
                f"{base['R²']:.1%} of the variation in the gap on its own.")

    tabs = st.tabs(["Robustness", "Your model's coefficients", "Balance", "Why this is not causal"])
    with tabs[0]:
        rt = mg.robustness_table(d, xvar)
        fig = go.Figure()
        order = list(dict.fromkeys(rt["Controls"]))
        for (wlabel, part), color, sym, off in zip(rt.groupby("Weighting", sort=False), [GIRLS, BLUE, BOYS],
                                                   ["circle", "square", "diamond"], [-.22, 0, .22]):
            y = [order.index(cn) + off for cn in part["Controls"]]
            fig.add_trace(go.Scatter(
                x=10 * part["Slope"], y=y, mode="markers", name=wlabel,
                error_x=dict(type="data", symmetric=False, array=10 * (part["95% CI high"] - part["Slope"]),
                             arrayminus=10 * (part["Slope"] - part["95% CI low"]), color=color, thickness=2, width=4),
                marker=dict(size=11, color=color, symbol=sym), customdata=part["Controls"],
                hovertemplate="%{customdata}: %{x:+.3f}<extra>" + wlabel + "</extra>"))
        fig.add_vline(x=0, line=dict(color=INK, width=1))
        ui.layout(fig, "The same slope under every weighting and set of controls", "", 400,
                  "Slope × 10, with 95% confidence interval (state-clustered)")
        fig.update_yaxes(tickvals=list(range(len(order))), ticktext=order, autorange="reversed", showgrid=False)
        ui.show(fig, rt.round(4),
                note="Weighting changes how big the raw link looks; the pre-2020 controls remove it under all three. "
                     "Income, density, poverty and college education are from the Atlas county covariates (2010–16).")
    with tabs[1]:
        fit = mg.regress(d, tuple(chosen), xvar, se, weights, fe)
        coef = pd.DataFrame({"Coefficient": fit.params, "SE": fit.bse, "p-value": fit.pvalues}).round(4)
        coef = coef[~coef.index.str.startswith("C(state)")]
        coef.index = [TERM_LABELS.get(t_, t_.replace("C(region)[T.", "Region: ").rstrip("]")) for t_ in coef.index]
        st.dataframe(coef.rename_axis("Term"), width="stretch")
        st.caption(("State fixed effects are included but not shown. " if fe else "")
                   + (f"Region coefficients are relative to the Midwest. " if "region" in chosen and not fe else "")
                   + f"Correlations: {X_LABELS[xvar].lower()} with log median income {d[xvar].corr(d['log_income']):+.2f}, "
                   f"with log population {d[xvar].corr(d['log_pop']):+.2f}; gap with log median income "
                   f"{d['gap'].corr(d['log_income']):+.2f}, with log population {d['gap'].corr(d['log_pop']):+.2f}.")
    with tabs[2]:
        st.write("If the 2020 drop were as good as random, counties with bigger and smaller drops would look alike on "
                 "traits fixed long before 2020. Standardized differences above about 0.1 signal imbalance.")
        bt = mg.balance_table(d, xvar)
        bt["Balanced?"] = np.where(bt["Std. difference"].abs() < 0.1, "Yes", "No")
        st.dataframe(bt.round(3).rename_axis("Pre-2020 trait"), width="stretch")
        st.caption("Counties with bigger drops were larger, richer, denser and more college-educated, all before 2020. "
                   "That is why controlling for those traits removes the link.")
    with tabs[3]:
        st.markdown(
            f"- **Timing:** the gap describes children born 1978–83, measured {ui.OUTCOME_WHEN[OUTCOME]}. A shock in "
            "April 2020 cannot have caused it; any slope means the 2020 drop is standing in for lasting traits of a "
            "place.\n"
            "- **Confounders:** income, density and education (bigger lockdown drops *and* bigger gaps), region, "
            "industry mix, and local labour markets that shape boys' outcomes.\n"
            + ("- **Measurement:** household income includes a spouse's earnings, so marriage feeds the gap; compare "
               "own income in the sidebar.\n" if OUTCOME == "kfr" else "")
            + "- **Selection:** the regression only sees counties the firm covers, which are larger than the rest.\n\n"
            "A credible causal design is described in the Policy memo: a lottery for an oversubscribed program with "
            "a phased rollout, or the movers design for the effect of places.")


# ═══ 7. County explorer ═════════════════════════════════════════════════════════════════════════════
def explorer() -> None:
    ui.page_title("County explorer", "Everything this analysis knows about one county, and how it compares. "
                                     "Type to search.")
    allc = ui.counties()
    names = (allc["countyname"] + ", " + allc["stateabbrev"]).set_axis(allc["countyfips"]).sort_values()
    fips = st.selectbox("County", list(names.index), index=list(names.index).index(24033), format_func=names.get,
                        key="explore_fips")
    row = allc.set_index("countyfips").loc[fips]
    g = G.set_index("countyfips")
    st.markdown(f'<h2 class="section">{names[fips]}</h2>', unsafe_allow_html=True)
    st.caption(f"{row['statename']} · {row['region']} · commuting zone {row['czname']} · "
               f"{row['county_pop2019']:,.0f} residents (2019) · "
               f"{row['pooled_pooled_count']:,.0f} children with below-median-income parents (2000 Census)")
    if fips in g.index:
        r = g.loc[fips]
        key = mg.favour_key(G["gap_adj"], OUTCOME)
        mine = mg.favour_key(pd.Series([r["gap_adj"]]), OUTCOME).iloc[0]
        rank = int((key < mine).sum()) + 1
        more_fav = (key > mine).mean()
        k = st.columns(4)
        k[0].metric(f"{WHO}boys' {SHORT}".capitalize(), f"{r['boys']:.1f}")
        k[1].metric(f"{WHO}girls' {SHORT}".capitalize(), f"{r['girls']:.1f}")
        k[2].metric("Gap: boys − girls", ui.fmt_gap(r["gap"], OUTCOME),
                    help=f"95% CI {r['ci_low']:+.2f} to {r['ci_high']:+.2f}")
        k[3].metric("Reliability-adjusted gap", ui.fmt_gap(r["gap_adj"], OUTCOME),
                    help=f"Reliability {r['reliability']:.2f}: the weight this county's own estimate gets; the rest "
                         f"comes from the average for counties of its size ({r['prior']:+.2f}).")
        excl = r["ci_low"] > 0 or r["ci_high"] < 0
        if OUTCOME == "married":
            where = (f"Ranked by the reliability-adjusted gap, it is **{rank:,} of {len(G):,}** counties for how far "
                     f"girls' marriage rate exceeds boys' (1 = furthest).")
        else:
            where = (f"Ranked by the reliability-adjusted gap, it is **{rank:,} of {len(G):,}** counties for girls' "
                     f"advantage (1 = most in girls' favour): more in girls' favour than **{more_fav:.{1 if min(more_fav, 1 - more_fav) < .01 else 0}%}** of counties.")
        st.markdown(f"{where} The raw gap's 95% confidence interval runs from {r['ci_low']:+.2f} to "
                    f"{r['ci_high']:+.2f} {UNIT}" + (" and excludes zero." if excl else ", which includes zero."))

        fig = go.Figure()
        fig.add_trace(go.Histogram(x=G["gap_adj"], xbins=dict(size=0.25), name="All counties",
                                   marker=dict(color="#cfc8de", line=dict(color="white", width=.5)),
                                   hovertemplate="Adjusted gap %{x}<br>%{y} counties<extra></extra>"))
        fig.add_vline(x=0, line=dict(color=INK, width=1))
        fig.add_vline(x=r["gap_adj"], line=dict(color=GIRLS, width=3))
        fig.add_annotation(x=r["gap_adj"], y=1, yref="paper", text=names[fips], showarrow=False, yanchor="bottom",
                           font=dict(color=GIRLS, size=13), bgcolor="white")
        lo, hi = np.nanpercentile(G["gap_adj"], [0.5, 99.5])
        ui.layout(fig, f"Where {names[fips]} sits among all counties (reliability-adjusted {WHO}gap)",
                  "Counties", 260, GAP_AXIS)
        fig.update_xaxes(range=[min(lo, r["gap_adj"] - 0.5), max(hi, r["gap_adj"] + 0.5)])
        fig.update_layout(showlegend=False, margin=dict(t=40))
        ui.show(fig, None, note="Grey bars: every county's adjusted gap. Purple line: this county.")

        peers = G[G["w"].notna() & (G["countyfips"] != fips)].copy()
        if pd.notna(r["w"]):
            peers["dist"] = (np.log(peers["w"]) - np.log(r["w"])).abs()
            peers = peers.nsmallest(8, "dist")
            st.markdown('<h2 class="chart-title">Counties of a similar size</h2>', unsafe_allow_html=True)
            show = pd.concat([G[G["countyfips"] == fips], peers])[["name", "w", "gap", "gap_se", "gap_adj"]]
            show["w"] = show["w"].round()
            st.dataframe(show.rename(columns={"name": "County", "w": "Low-income children (2000)", "gap": "Gap",
                                              "gap_se": "SE", "gap_adj": "Adjusted gap"}).round(2),
                         hide_index=True, width="stretch")
            st.caption("The eight counties closest in number of low-income children; the first row is this county.")
    else:
        st.info(f"The Atlas withholds the {WHO}boys' or girls' estimate for this county, so it has no gap for "
                "this group. Try another race in the sidebar.")

    a, b = st.columns(2)
    with a:
        st.markdown('<h2 class="chart-title">Every outcome, all races</h2>', unsafe_allow_html=True)
        rows = []
        for o, lab in mg.OUTCOME_VARS.items():
            bm, gf = row[f"{o}_pooled_male_p25"], row[f"{o}_pooled_female_p25"]
            rows.append({"Outcome": lab, "Boys": bm, "Girls": gf,
                         "Gap": bm - gf if pd.notna(bm) and pd.notna(gf) else np.nan})
        st.dataframe(pd.DataFrame(rows).round(2), hide_index=True, width="stretch")
        st.markdown(f'<h2 class="chart-title">{SHORT.capitalize()} by race</h2>', unsafe_allow_html=True)
        rows = []
        for rc, lab in mg.RACES.items():
            bm, gf = row[f"{OUTCOME}_{rc}_male_p25"], row[f"{OUTCOME}_{rc}_female_p25"]
            rows.append({"Race": lab, "Boys": bm, "Girls": gf, "Gap": bm - gf if pd.notna(bm) and pd.notna(gf) else np.nan,
                         "Status": "published" if pd.notna(bm) and pd.notna(gf) else "withheld (too few children)"})
        st.dataframe(pd.DataFrame(rows).round(2), hide_index=True, width="stretch")
    with b:
        st.markdown('<h2 class="chart-title">April 2020</h2>', unsafe_allow_html=True)
        st.dataframe(pd.DataFrame({
            "Measure": ["Card spending change", "Small-business revenue change", "Open small businesses change"],
            "This county": [row["spend_apr"], row["revenue_apr"], row["merchants_apr"]],
            "All counties (pop.-weighted)": [mg.wmean(allc["spend_apr"], allc["county_pop2019"]),
                                             mg.wmean(allc["revenue_apr"], allc["county_pop2019"]),
                                             mg.wmean(allc["merchants_apr"], allc["county_pop2019"])]}).round(1),
            hide_index=True, width="stretch")
        st.caption("% change vs. January 2020. Blank = the firm masks this county (too little activity to publish).")
        st.markdown('<h2 class="chart-title">Before 2020</h2>', unsafe_allow_html=True)
        st.dataframe(pd.DataFrame({
            "Trait": ["Median household income, 2016", "People per square mile, 2010", "Poverty rate, 2010",
                      "Adults with a college degree, 2010"],
            "This county": [f"${row['med_hhinc2016']:,.0f}", f"{row['popdensity2010']:,.0f}",
                            f"{100 * row['poor_share2010']:.1f}%", f"{100 * row['frac_coll_plus2010']:.1f}%"],
            "Median county": [f"${allc['med_hhinc2016'].median():,.0f}", f"{allc['popdensity2010'].median():,.0f}",
                              f"{100 * allc['poor_share2010'].median():.1f}%",
                              f"{100 * allc['frac_coll_plus2010'].median():.1f}%"]}),
            hide_index=True, width="stretch")

    wk = ui.weekly()
    mine_wk = wk[wk["countyfips"] == fips].dropna(subset=["spend"])
    if len(mine_wk):
        nat = wk.merge(allc[["countyfips", "county_pop2019"]], on="countyfips").dropna(subset=["spend"])
        nat = nat.assign(wx=nat["spend"] * nat["county_pop2019"]).groupby("week")[["wx", "county_pop2019"]].sum()
        nat = (nat["wx"] / nat["county_pop2019"]).rename("spend").reset_index()
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=nat["week"], y=nat["spend"], name="All covered counties", mode="lines",
                                 line=dict(color=MUTED, width=2, dash="dash")))
        fig.add_trace(go.Scatter(x=mine_wk["week"], y=mine_wk["spend"], name=names[fips], mode="lines",
                                 line=dict(color=GIRLS, width=3)))
        fig.add_hline(y=0, line=dict(color=INK, width=1))
        ui.layout(fig, f"Card spending in {names[fips]}, 2020–21", "% change vs. January 2020", 380)
        fig.update_layout(hovermode="x unified")
        out = mine_wk[["week", "spend"]].merge(nat, on="week", suffixes=("", "_all"))
        out["week"] = out["week"].dt.date
        ui.show(fig, out.rename(columns={"week": "Week", "spend": names[fips], "spend_all": "All covered counties"}).round(1))
    st.download_button("Download this county's row (CSV)", allc[allc["countyfips"] == fips].to_csv(index=False),
                       file_name=f"county_{fips:05d}.csv", mime="text/csv")


# ═══ 8. Policy memo & methods ═══════════════════════════════════════════════════════════════════════
def memo() -> None:
    ui.page_title("Policy memo and methods", "What a policymaker can and cannot conclude, and how every number "
                                             "in these dashboards is built.")
    h = headline_numbers()
    c = ui.counties()
    base, t, prof, black, hvo, sup = h["base"], h["t"], h["prof"], h["black"], h["hvo"], h["sup"]
    md = base.set_index("countyfips")
    pg, mo, bc = md.loc[24033], md.loc[24031], md.loc[24510]

    def gap_of(fips: int, outcome: str, race: str = "pooled") -> float:
        return float(mg.gap_frame(c, race, outcome).set_index("countyfips").loc[fips, "gap"])

    r_base, r_full = h["rt"].iloc[0], h["rt"].iloc[2]
    ui.takeaway("Target help at <strong>boys' own work and earnings</strong> where they lag girls on their own "
                "terms, as in Prince George's and Baltimore, and test it with a lottery. Do not use 2020 spending "
                "data to choose places.")
    tabs = st.tabs(["Policy memo", "Data and methods", "Limitations", "Downloads"])
    with tabs[0]:
        st.markdown(f"""
**To:** Maryland Governor's Office for Children and the Prince George's County Council
**Re:** Low-income boys are falling behind girls in Maryland: what the data can and cannot tell you

**Recommendation.** Fund a boys-focused mentoring and summer-jobs program for low-income teens in Prince George's
County and Baltimore City, allocate its slots by lottery, and roll it out in phases so its effect can be measured.

**What the evidence shows.** Among children from low-income families born 1978–83, girls reach a higher adult
*household* income rank than boys in {prof.loc['Household income rank', 'Share where girls are ahead or higher']:.0%}
of U.S. counties *(descriptive)*. Nationally, though, most of that comes from marriage: on their *own* earnings boys
out-rank girls in {1 - prof.loc['Individual income rank', 'Share where girls are ahead or higher']:.0%} of counties,
and girls' household lead reflects that they marry more often and their spouses earn more *(descriptive)*.

Prince George's and Baltimore City are different. Girls lead on household income there
({pg['gap']:+.1f} and {bc['gap']:+.1f} points, against a {base['gap'].median():+.1f} national median), and they
also lead on their **own earnings** ({gap_of(24033, 'kir'):+.1f} and {gap_of(24510, 'kir'):+.1f}), while boys'
**employment rate** is {abs(gap_of(24033, 'working')):.0f} and {abs(gap_of(24510, 'working')):.0f} points lower and
their incarceration rate {gap_of(24033, 'jail'):.0f} and {gap_of(24510, 'jail'):.0f} points higher *(descriptive)*.
These are large counties, so the estimates are precise. Next door in Montgomery, the household gap ({mo['gap']:+.1f})
is almost all marriage: boys and girls earn about the same on their own ({gap_of(24031, 'kir'):+.1f}). Nationally
the pattern is sharpest for Black children, whose boys trail girls on own earnings
({black.loc['Individual income rank', 'Gap per child']:+.1f} points per child) and employment
({black.loc['Employment rate', 'Gap per child']:+.1f} points) *(descriptive)*.

**What it does not show.** None of these numbers shows that a county feature *causes* boys to fall behind. The 2020
card-spending shock predicts the gap only because it tracks what places were already like: without controls a
10-point smaller April 2020 drop goes with a gap {10 * r_base['Slope']:+.2f} points, but holding fixed county size,
income, density, poverty and education it is {10 * r_full['Slope']:+.2f} (p = {r_full['p-value']:.2f})
*(predictive)*. It should not be used to target programs. These children are now in their forties.

**Who is invisible.** To protect privacy, the Atlas withholds estimates for small groups: Black boys' outcome is
missing in {sup['share']:.0%} of U.S. counties and {sup['by_size'].iloc[0]['share_suppressed']:.0%} of the smallest.
Small counties are also noisy, so they should not be ranked on raw numbers; use the reliability-adjusted gaps.

**What we would need next.** (1) A causal design: program slots allocated by lottery and a phased rollout across
school districts *(causal, once run)*. (2) Outcomes by gender for current cohorts from linked school, arrest and
wage records. (3) Privacy-protected access, such as a secure data enclave, so that small groups are counted rather
than withheld.
""")
    with tabs[1]:
        st.markdown(f"""
**Sample.** Opportunity Atlas county file (3,219 rows): drop Puerto Rico (78 rows, no child counts), keep counties
with both a boys' and a girls' household income estimate: **{len(base):,} counties** (50 states + DC). Missing
values are never set to 0. Each other outcome uses the counties where both its estimates are published.

**Outcomes** (children whose parents were at the 25th percentile, shown 0–100). `kfr`: household income rank
(own plus spouse's earnings), 2014–15, ages 31–37. `kir`: individual income rank (own earnings only), 2014–15.
`working`: share with any W-2 earnings in 2015. `married`: share filing as married in 2015. `jail`: share
incarcerated on April 1, 2010. `spouse_rk`: the spouse's own income rank, among those married in 2015. The simple
Atlas file supplies `kfr` and `jail`; the others come from the full county file (Table 5).
Gap = boys − girls of the same race and county; SE = √(SE²boys + SE²girls).

**Weights.** Per-child statistics weight counties by the number of children under 18 in the 2000 Census whose
parents' income was below the national median (the Atlas `count` / `kid_blw_p50_n`, Opportunity Insights'
preferred weight). 2020 averages weight by 2019 population.

**Reliability adjustment.** Empirical Bayes toward the mean gap of counties of the same size (fifths of the child
count): signal variance = Var(gap − size mean) − mean(SE²); reliability = signal ÷ (signal + SE²);
adjusted = size mean + reliability × (gap − size mean).

**2020 shock.** Opportunity Insights Economic Tracker. Affinity card spending (daily, by cardholder's county) and
Womply small-business revenue and open merchants (weekly, by business location), each a % change against the
county's own January 2020 level. April 2020 = mean of April 1–30 (Affinity) or of the weeks ending April 5–26
(Womply). Gap terciles are cut on the reliability-adjusted gap and run from most to least in girls' favour.

**Regression.** Gap on the April 2020 change, with pre-2020 controls from the Atlas county covariates (log median
household income 2016, log density 2010, poverty and college shares 2010) plus log 2019 population, region and
overall mobility; unweighted, population-weighted or precision-weighted (1 / SE²); optional state fixed effects;
HC1 or state-clustered standard errors.

**Inference.** Paired t-tests across counties; one-way ANOVA across terciles; χ² for suppression by size and region.
""")
    with tabs[2]:
        st.markdown(
            "- **Descriptive, not causal.** Every comparison is between county averages.\n"
            "- **Different people, different times.** Outcomes describe adults born 1978–83; the 2020 data describe "
            "everyone who used a card that year.\n"
            "- **Household income and marriage.** A household rank includes a partner's income; compare own income "
            "and the marriage rate before reading it as earnings.\n"
            "- **Employment** counts W-2 wages only, so self-employment and informal work are missed.\n"
            "- **Coverage.** Card data cover about half of counties and small-business data about a quarter; both "
            "miss the smallest counties and cash-paying households.\n"
            "- **Privacy.** Withheld subgroup estimates hide exactly the small populations a policy might target.\n"
            "- **Tracker updates.** The tracker's files can be revised; the committed snapshot fixes these numbers.")
    with tabs[3]:
        st.download_button("Download the county file (CSV)", ui.counties().to_csv(index=False),
                           file_name="counties.csv", mime="text/csv")
        st.download_button(f"Download the current gaps: {WHO}{SHORT} (CSV)", G.to_csv(index=False),
                           file_name=f"gaps_{RACE}_{OUTCOME}.csv", mime="text/csv")


# ── navigation ──────────────────────────────────────────────────────────────────────────────────────
PAGES = [  # (function, title, url path)
    (overview, "Overview", "overview"),
    (the_gap, "The gap", "gap"),
    (precision, "Precision", "precision"),
    (shock, "The 2020 shock", "shock"),
    (visibility, "Who's invisible", "visibility"),
    (regression, "Regression lab", "regression"),
    (explorer, "County explorer", "explorer"),
    (memo, "Policy memo & methods", "memo"),
]
# The test suite opens a given dashboard first by setting MOBILITYGAP_START_PAGE (AppTest cannot switch to
# function pages); everyone else lands on the overview.
start = os.environ.get("MOBILITYGAP_START_PAGE", "overview")
pages = [st.Page(f, title=t, url_path=u, default=(u == start)) for f, t, u in PAGES]
st.navigation(pages).run()
ui.footer()
ui.a11y_helper()
