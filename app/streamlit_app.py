"""Where boys fall behind: interactive dashboards on the gender gap in economic mobility across U.S. counties.

Run locally:  streamlit run app/streamlit_app.py
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from ui import BLUE, BOYS, GIRLS, GROUP_COLORS, GROUP_DASH, GROUP_SYMBOLS, INK, MUTED, mg

st.set_page_config(page_title="Where boys fall behind", page_icon="📍", layout="wide")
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
TERM_LABELS = {"Intercept": "Intercept (Midwest)", **X_LABELS, **{v[1]: v[0] for v in mg.CONTROLS.values()}}


# ═══ 1. Overview ════════════════════════════════════════════════════════════════════════════════════
def overview() -> None:
    ui.hero("U.S. counties · children born 1978–83 · low-income families",
            "Where do boys from low-income families fall behind girls?",
            "Using the Opportunity Atlas, this compares the adult outcomes of <strong>boys and girls who grew up in "
            "the same county</strong>, in families at the 25th income percentile. It then asks how precisely each "
            "county's gap is known, which counties the private-sector data of 2020 can and cannot see, whose outcomes "
            "are withheld for privacy, and what a policymaker can and cannot conclude. Colour key: "
            '<span class="legend-chip chip-girls">purple = girls ahead</span> '
            '<span class="legend-chip chip-boys">green = boys ahead</span>.')

    t = mg.mean_gap_tests(G)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Counties compared", f"{len(G):,}",
              help="Counties with both a boys' and a girls' estimate for this race and outcome.")
    c2.metric(f"Counties where {WHO.lower()}girls do better", f"{better_share(G):.0%}")
    c3.metric("Average gap, per county", ui.fmt_gap(t["mean_gap"], OUTCOME),
              help=f"95% CI {t['gap_lo']:+.2f} to {t['gap_hi']:+.2f}. Every county counts once.")
    c4.metric("Average gap, per child", ui.fmt_gap(t["wmean_gap"], OUTCOME),
              help=f"95% CI {t['wgap_lo']:+.2f} to {t['wgap_hi']:+.2f}. Counties weighted by their low-income children.")

    ui.section("The map", "Each county's gap between boys and girls. Raw estimates from small counties are noisy, "
               "so the default view adjusts each one for its reliability: precise counties keep their own estimate, "
               "noisy ones are pulled toward the national average in proportion to their noise.")
    a, b = st.columns([1, 1])
    adjusted = a.toggle("Adjust for reliability", value=True, key="map_adjusted",
                        help="Empirical Bayes: reliability = signal variance / (signal variance + SE²).")
    states = ["All states"] + sorted(G["stateabbrev"].unique())
    state = b.selectbox("Zoom to a state", states, key="map_state")
    col = "gap_adj" if adjusted else "gap"
    zmax = float(np.nanpercentile(G["gap"].abs(), 95))
    fig = ui.county_map(G, col, f"{'Reliability-adjusted' if adjusted else 'Raw'} gap in {WHO.lower()}{SHORT}, "
                        "boys − girls", f"Gap ({UNIT})", zmax=zmax, state=None if state == "All states" else state)
    view = G if state == "All states" else G[G["stateabbrev"] == state]
    ui.show(fig, view[["name", "gap", "gap_se", "gap_adj", "reliability", "w"]]
            .rename(columns={"name": "County", "gap": "Gap", "gap_se": "Standard error", "gap_adj": "Adjusted gap",
                             "reliability": "Reliability", "w": "Low-income children"})
            .sort_values("Adjusted gap").round(2),
            note=f"{GAP_AXIS}. Grey = close to 0. Counties without both estimates are blank.")

    ui.section("What the data say")
    base = mg.gap_frame(ui.counties())
    t0 = mg.mean_gap_tests(base)
    rg = mg.race_gaps(ui.counties())
    jail = mg.race_gaps(ui.counties(), "jail")
    gg = mg.add_groups(base)
    sh = mg.shock_table(gg)
    sup = mg.suppression(ui.counties())
    cards = [
        ui.finding(f"{t0['share_girls_ahead']:.0%}", "of counties: low-income girls out-rank boys as adults",
                   f"By {abs(t0['mean_gap']):.1f} points in the average county and {abs(t0['wmean_gap']):.1f} for the "
                   f"average child; the gap is largest in big urban counties."),
        ui.finding(f"{rg.loc['Black', 'Mean gap (per child)']:+.1f}", "points: the gap among Black children",
                   f"Larger than any other group's. Black boys' incarceration rate is "
                   f"{jail.loc['Black', 'Mean gap (per child)']:.0f} points above Black girls'."),
        ui.finding(f"{sh.iloc[0]['Card spending (%)']:.0f}% vs {sh.iloc[2]['Card spending (%)']:.0f}%",
                   "April 2020 card spending: girls-far-ahead vs. smallest-gap counties",
                   "A real difference, but it mostly reflects county size: big cities had both bigger 2020 drops "
                   "and bigger gaps. The 2020 shock cannot have caused a gap measured years earlier."),
        ui.finding(f"{sup['share']:.0%}", "of counties: Black boys' outcome is withheld for privacy",
                   f"{sup['by_size'].iloc[0]['share_suppressed']:.0%} of the smallest counties, so the children least "
                   "likely to be counted are Black boys in small rural places."),
    ]
    cols = st.columns(4)
    for c, html_ in zip(cols, cards):
        c.markdown(html_, unsafe_allow_html=True)

    st.write("")
    with st.expander("How to use these dashboards", expanded=False, icon=":material/explore:"):
        st.markdown(
            "- **Sidebar:** pick the outcome (income rank or incarceration) and the race of the children compared. "
            "Every dashboard updates, and the address bar keeps your choice so you can share the view.\n"
            "- **The gap:** how big it is, how it varies, and whether it depends on weighting by children.\n"
            "- **Precision:** confidence intervals for any county, and why small counties should not be ranked.\n"
            "- **The 2020 shock:** what card and small-business data saw in 2020, and which counties they miss.\n"
            "- **Who's invisible:** where the Atlas withholds estimates to protect privacy.\n"
            "- **Regression lab:** add controls and change standard errors to see what the 2020 link survives.\n"
            "- **County explorer:** everything about one county.\n"
            "- **Policy memo:** what a policymaker can and cannot conclude, and the methods behind it all.\n\n"
            "Every chart has a **Show the numbers** table underneath it.")


# ═══ 2. The gap ═════════════════════════════════════════════════════════════════════════════════════
def the_gap() -> None:
    ui.page_title("The gap, county by county",
                  f"How far {WHO.lower()}boys and girls from low-income families end up apart, in {SHORT}, "
                  "and how much that depends on which counties you count.")
    tabs = st.tabs(["Distribution", "Boys vs. girls", "By county size", "By race", "Is it real?"])

    with tabs[0]:
        per_child = st.radio("Count", ["Each county once", "Each low-income child"], horizontal=True,
                             key="hist_weight", help="Per child: each county counts by its number of low-income "
                                                     "children, so Los Angeles outweighs a county of 300.")
        d = G[G["w"].notna()] if per_child.startswith("Each low") else G
        lo, hi = np.nanpercentile(G["gap"], [0.5, 99.5])
        child = per_child.startswith("Each low")
        fig = go.Figure()
        ahead = ui.girls_better(d["gap"], OUTCOME)
        for who, part, color, shape in [("Girls ahead", d[ahead], GIRLS, ""), ("Boys ahead", d[~ahead], BOYS, "/")]:
            fig.add_trace(go.Histogram(
                x=part["gap"], y=part["w"] if child else None, histfunc="sum" if child else "count",
                histnorm=None, xbins=dict(start=np.floor(lo), end=np.ceil(hi), size=0.5), name=who,
                marker=dict(color=color, line=dict(color="white", width=1), pattern=dict(shape=shape, fgcolor="white", fillmode="overlay", solidity=0.25)),
                hovertemplate=f"{who}<br>Gap %{{x}}<br>%{{y:,.0f}} " + ("children" if child else "counties")
                              + "<extra></extra>"))
        fig.update_layout(barmode="stack", legend=dict(orientation="h", y=1.1, x=0))
        med = mg.wquantile(d["gap"], d["w"], .5) if per_child.startswith("Each low") else d["gap"].median()
        fig.add_vline(x=0, line=dict(color=INK, width=1.5))
        fig.add_vline(x=med, line=dict(color=INK, width=2, dash="dash"))
        fig.add_annotation(x=med, y=1, yref="paper", text=f"Median {med:+.1f}", showarrow=False, xanchor="right",
                           yanchor="top", font=dict(color=INK), bgcolor="white", xshift=-4)
        ui.layout(fig, f"How the {WHO.lower()}gap is spread across counties",
                  "Low-income children" if child else "Counties", 400, GAP_AXIS)
        fig.update_xaxes(range=[lo, hi])
        unit = "Low-income children" if child else "Counties"
        counts, edges = np.histogram(d["gap"].clip(lo, hi), bins=np.arange(np.floor(lo), np.ceil(hi) + .5, .5),
                                     weights=d["w"] if child else None)
        ui.show(fig, pd.DataFrame({"Gap from": edges[:-1], "Gap to": edges[1:], unit: counts.round()})
                .loc[lambda t: t[unit] > 0],
                note="Solid line: no gap. Dashed line: the median. Hatched bars: boys ahead. The long tails are mostly small, noisy counties "
                     "(see Precision).")

    with tabs[1]:
        fig = go.Figure()
        for r, sym, col in zip(mg.REGIONS, ["circle", "square", "diamond", "triangle-up"], [GIRLS, BLUE, BOYS, "#da467d"]):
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
            "w": "Low-income children"}).round(2),
            note=f"Correlation between boys and girls across counties: {G['boys'].corr(G['girls']):.2f}. "
                 "Places that are good for one are good for the other; the gap is a shift on top of that. "
                 "Marker shape shows the region.")

    with tabs[2]:
        st.write("Counties split by their number of low-income children. Within each group, every county counts once.")
        tab = mg.size_table(G, outcome=OUTCOME)
        d = G[G["w"].notna()].assign(size=lambda x: mg.analysis.size_groups(x))
        ci = d.groupby("size", observed=True)["gap"].agg(["mean", "sem"])
        fig = go.Figure(go.Bar(
            x=tab.index.astype(str), y=tab["mean_gap"], marker=dict(color=[GIRLS, BLUE, BOYS],
                                                                    pattern=dict(shape=["", "/", "."], fgcolor="white")),
            error_y=dict(type="data", array=1.96 * ci["sem"], color=INK, thickness=1.5, width=6),
            text=[f"{v:+.2f}" for v in tab["mean_gap"]], textposition="outside", textfont=dict(color=INK),
            hovertemplate="%{x}: %{y:+.2f}<extra></extra>"))
        ui.layout(fig, f"Average {WHO.lower()}gap by county size", f"Mean gap ({UNIT})", 380)
        ui.show(fig, tab.reset_index().rename(columns={
            "size": "County size", "counties": "Counties", "median_children": "Median children",
            "mean_gap": "Mean gap", "median_gap": "Median gap", "sd_gap": "SD of gap",
            "share_girls_ahead": "Share where girls do better"}).round(3),
            note="Bars show 95% confidence intervals. Bars are also patterned so groups differ by more than colour.")
        st.dataframe(mg.summary_table(G).round(2).rename_axis("Statistic"), width="stretch")
        st.caption("Per county: every county counts once (the typical place). Per child: counties weighted by their "
                   "low-income children (where the typical child grew up). The two differ because the biggest "
                   "counties have the biggest gaps.")

    with tabs[3]:
        rg = mg.race_gaps(ui.counties(), OUTCOME)
        fig = go.Figure()
        for name, col, sym in [("Mean gap (per county)", BLUE, "circle"), ("Mean gap (per child)", GIRLS, "diamond")]:
            fig.add_trace(go.Scatter(x=rg[name], y=rg.index, mode="markers", name=name.replace("Mean gap ", "").strip("()").capitalize(),
                                     marker=dict(size=14, color=col, symbol=sym, line=dict(color="white", width=1.5)),
                                     hovertemplate="%{y}: %{x:+.2f}<extra></extra>"))
        fig.add_vline(x=0, line=dict(color=INK, width=1))
        ui.layout(fig, f"The gender gap in {SHORT} within each race", "", 330, GAP_AXIS)
        fig.update_yaxes(autorange="reversed", showgrid=False)
        ui.show(fig, rg.reset_index().round(3),
                note="Each race is measured on the counties where both its boys' and girls' estimates are published, "
                     "so the sets of counties differ.")

    with tabs[4]:
        st.write("Is the average gap more than chance? These tests treat each county as one observation.")
        t = mg.mean_gap_tests(G)
        rows = pd.DataFrame([
            ("Mean, boys", f"{t['mean_boys']:.2f}"), ("Mean, girls", f"{t['mean_girls']:.2f}"),
            ("Mean gap (per county), 95% CI", f"{t['mean_gap']:+.2f} [{t['gap_lo']:+.2f}, {t['gap_hi']:+.2f}]"),
            ("Mean gap (per child), 95% CI", f"{t['wmean_gap']:+.2f} [{t['wgap_lo']:+.2f}, {t['wgap_hi']:+.2f}]"),
            ("Paired t-test (same county)", f"t = {t['paired_t']:.1f}, p = {t['paired_p']:.1e}"),
            ("Welch t-test (two samples)", f"t = {t['welch_t']:.1f}, p = {t['welch_p']:.1e}"),
            ("F-test, equal variances", f"F = {t['f']:.2f}, p = {t['f_p']:.2f}"),
            ("Correlation, boys and girls", f"{t['corr']:.2f}"),
        ], columns=["Statistic", "Value"])
        st.dataframe(rows, hide_index=True, width="stretch")
        st.caption("The paired test is the right one: each county contributes both a boys' and a girls' estimate. "
                   "The tests describe counties, not children, and take each county's estimate as given.")


# ═══ 3. Precision ═══════════════════════════════════════════════════════════════════════════════════
DEFAULT_COUNTIES = [24033, 24031, 24510, 6037, 17031, 56027]


def precision() -> None:
    ui.page_title("How precisely do we know each county's gap?",
                  "Every Atlas number is an estimate from a finite number of children. The gap's standard error "
                  "combines the boys' and girls' errors: SE = √(SE²boys + SE²girls); 95% CI = gap ± 1.96 × SE.")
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
                         "w": "Low-income children"}).round(2))

        st.markdown('<h2 class="chart-title">Do two counties really differ?</h2>', unsafe_allow_html=True)
        a, b = st.columns(2)
        ca = a.selectbox("First county", list(NAMES.index), index=list(NAMES.index).index(24033) if 24033 in NAMES.index else 0,
                         format_func=NAMES.get, key="cmp_a")
        cb = b.selectbox("Second county", list(NAMES.index), index=list(NAMES.index).index(24031) if 24031 in NAMES.index else 1,
                         format_func=NAMES.get, key="cmp_b")
        if ca == cb:
            st.warning("Pick two different counties to compare.", icon=":material/info:")
        else:
            r = mg.compare(G, ca, cb)
            verdict = ("**They differ** at the 5% level." if abs(r["z"]) > 1.96 else
                       "**We can't tell them apart**: the difference is within what sampling noise could produce.")
            st.markdown(f"{r['a']} minus {r['b']}: **{r['diff']:+.2f}** {UNIT} (SE {r['se']:.2f}, "
                        f"95% CI {r['lo']:+.2f} to {r['hi']:+.2f}; z = {r['z']:.2f}, p = {r['p']:.3f}). {verdict}")

    with tabs[1]:
        p = mg.precision_table(G)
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
        side = (lambda d, c: d.nsmallest(n, c)) if OUTCOME == "kfr" else (lambda d, c: d.nlargest(n, c))
        a.markdown(f'<h2 class="chart-title">Girls furthest ahead, by raw gap</h2>', unsafe_allow_html=True)
        a.dataframe(side(G, "gap")[cols].rename(columns=ren).round(2), hide_index=True, width="stretch")
        b.markdown(f'<h2 class="chart-title">Girls furthest ahead, adjusted</h2>', unsafe_allow_html=True)
        b.dataframe(side(G, "gap_adj")[cols].rename(columns=ren).round(2), hide_index=True, width="stretch")
        info = mg.shrink(mg.gap_frame(ui.counties(), RACE, OUTCOME))[1]
        st.caption(f"Adjusted gap = national mean + reliability × (raw − mean), with reliability = signal variance ÷ "
                   f"(signal variance + SE²). Of the total spread across counties (SD {info['total_sd']:.2f}), the "
                   f"part that is real signal has SD {info['signal_sd']:.2f}.")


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
                     help="Terciles are cut on all counties in the sample, before any firm coverage.")
    series = b.selectbox("Measure", list(SERIES), format_func=lambda k: SERIES[k][0], key="shock_series")
    weighted = c.toggle("Weight by population", value=True, key="shock_w",
                        help="On: the change for the average person. Off: the average county.")
    gg = mg.add_groups(G, by)
    labels = list(gg["group"].cat.categories)
    col = SERIES[series][1]
    tab = mg.shock_table(gg, weighted)
    metric_col = {"spend": "Card spending (%)", "revenue": "Small-business revenue (%)",
                  "merchants": "Open small businesses (%)"}[series]
    cols = st.columns(3)
    for cc, lab in zip(cols, labels):
        n = int(gg.loc[(gg["group"] == lab), col].notna().sum())
        cc.metric(f"{lab}: April 2020", f"{tab.loc[lab, metric_col]:+.1f}%", help=f"{n:,} counties with data.")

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
            fig.add_trace(go.Scatter(x=s["gap"], y=s[col], mode="markers", name=lab,
                                     marker=dict(size=np.clip(np.sqrt(s["county_pop2019"]) / 60, 3, 22), color=color,
                                                 symbol=sym, opacity=.5, line=dict(color="white", width=.5)),
                                     customdata=s["name"],
                                     hovertemplate="%{customdata}<br>Gap %{x:+.2f}, April %{y:+.1f}%<extra></extra>"))
        bins = d.assign(b=pd.qcut(d["gap"], 20, duplicates="drop")).groupby("b", observed=True).agg(
            x=("gap", "mean"), y=(col, "mean"))
        fig.add_trace(go.Scatter(x=bins["x"], y=bins["y"], mode="lines+markers", name="Average of 20 equal-size bins",
                                 line=dict(color=INK, width=2), marker=dict(size=7, color=INK)))
        fig.add_hline(y=0, line=dict(color=MUTED, width=1))
        ui.layout(fig, f"Each county's gap and its April 2020 {SERIES[series][0].split(' (')[0].lower()}",
                  "% change vs. January 2020", 480, GAP_AXIS)
        ui.show(fig, d[["name", "group", "gap", col, "county_pop2019"]].rename(columns={
            "name": "County", "group": "Group", "gap": "Gap", col: "April 2020 change (%)",
            "county_pop2019": "Population 2019"}).round(2),
            note=f"Correlation across counties: {d['gap'].corr(d[col]):.2f}. Dot size = 2019 population.")
        an = mg.anova(gg, col)
        st.markdown(f"Unweighted group means {', '.join(f'{m:+.1f}%' for m in an['means'])} "
                    f"(one-way ANOVA F = {an['F']:.1f}, p = {an['p']:.1e}). The groups differ, but the link is weak "
                    "and, as the Regression lab shows, much of it is county size.")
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
                                 marker=dict(color=color, pattern=dict(shape=pat, fgcolor="white")),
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
    ui.page_title("Regression lab: is the 2020 link anything more than county size?",
                  "Outcome: the county's boys-minus-girls gap. Main regressor: the April 2020 change. Add controls and "
                  "change the standard errors to see how much of the slope survives.")
    a, b, c = st.columns([1.3, 1, 1])
    xvar = a.selectbox("Main regressor", ["spend_apr", "revenue_apr"], format_func=X_LABELS.get,
        key="reg_x")
    se = b.radio("Standard errors", ["HC1", "cluster"], format_func={"HC1": "Robust (HC1)",
                                                                     "cluster": "Clustered by state"}.get,
                 key="reg_se", help="Clustering allows counties in the same state to share shocks.")
    weighted = c.toggle("Weight by population", value=False, key="reg_w")
    chosen = st.multiselect("Controls for your model", list(mg.CONTROLS), default=["log_pop", "region", "pooled_rank"],
                            format_func=lambda k: mg.CONTROLS[k][0], key="reg_controls")
    d = mg.regression_sample(G, xvar)
    if len(d) < 30:
        st.warning("Too few counties have this regressor for this group. Try card spending or all races.",
                   icon=":material/error:")
        return
    specs = {"(1) No controls": (), "(2) + size, region, mobility": ("log_pop", "region", "pooled_rank"),
             "(3) + boys' incarceration": ("log_pop", "region", "pooled_rank", "jail_boys"),
             "Your model": tuple(chosen)}
    rows = {k: mg.coef_row(mg.regress(d, v, xvar, se, weighted), xvar) for k, v in specs.items()}
    res = pd.DataFrame(rows).T
    fig = go.Figure(go.Scatter(
        x=10 * res["Slope"], y=res.index, mode="markers",
        error_x=dict(type="data", symmetric=False, array=10 * (res["95% CI high"] - res["Slope"]),
                     arrayminus=10 * (res["Slope"] - res["95% CI low"]), color=GIRLS, thickness=2, width=6),
        marker=dict(size=13, symbol=["circle", "square", "diamond", "star"], color=[GIRLS, BLUE, BOYS, ui.ACCENT]),
        hovertemplate="%{y}: %{x:+.3f}<extra></extra>"))
    fig.add_vline(x=0, line=dict(color=INK, width=1))
    ui.layout(fig, f"Change in the gap for a 10-point smaller April 2020 drop ({UNIT})", "", 330,
              "Slope × 10, with 95% confidence interval")
    fig.update_yaxes(autorange="reversed", showgrid=False)
    ui.show(fig, res.reset_index().rename(columns={"index": "Model"}).round(4),
            note=f"{len(d):,} counties with data, the same in every model. Marker shape identifies the model.")
    base, full = res.iloc[0], res.loc["Your model"]
    st.markdown(f"Without controls, a 10-point smaller drop goes with a gap **{10 * base['Slope']:+.2f}** {UNIT} "
                f"(R² {base['R²']:.3f}). In your model it is **{10 * full['Slope']:+.2f}** (95% CI "
                f"{10 * full['95% CI low']:+.2f} to {10 * full['95% CI high']:+.2f}, R² {full['R²']:.3f}).")
    tabs = st.tabs(["Your model's coefficients", "Balance", "Why this is not causal"])
    with tabs[0]:
        fit = mg.regress(d, tuple(chosen), xvar, se, weighted)
        coef = pd.DataFrame({"Coefficient": fit.params, "SE": fit.bse, "p-value": fit.pvalues}).round(4)
        coef.index = [TERM_LABELS.get(t, t.replace("C(region)[T.", "Region: ").rstrip("]")) for t in coef.index]
        st.dataframe(coef.rename_axis("Term"), width="stretch")
        st.caption(f"Correlations: {X_LABELS[xvar].lower()} with log population {d[xvar].corr(d['log_pop']):+.2f}; gap with log "
                   f"population {d['gap'].corr(d['log_pop']):+.2f}. Size is a common cause of both.")
    with tabs[1]:
        st.write("If the 2020 drop were as good as random, counties with bigger and smaller drops would look alike on "
                 "traits fixed long before 2020. Standardized differences above about 0.1 signal imbalance.")
        bt = mg.balance_table(d, xvar)
        bt["Balanced?"] = np.where(bt["Std. difference"].abs() < 0.1, "✅ yes", "⚠️ no")
        st.dataframe(bt.round(3).rename_axis("Pre-2020 trait"), width="stretch")
    with tabs[2]:
        st.markdown(
            "- **Timing:** the gap describes children born 1978–83, measured in 2014–15. A shock in April 2020 "
            "cannot have caused it; any slope means the 2020 drop is standing in for lasting traits of a place.\n"
            "- **Confounders:** county size and density (bigger lockdown drops *and* bigger gaps), region, industry "
            "mix, and local labor markets that shape boys' outcomes.\n"
            "- **Measurement:** income rank is *household* income, so marriage and partners' earnings feed the gap.\n"
            "- **Selection:** the regression only sees counties the firm covers, which are larger than the rest.\n\n"
            "A credible causal design is described in the Policy memo: a lottery for an oversubscribed program with "
            "a phased rollout, or the movers design for the effect of places.")


# ═══ 7. County explorer ═════════════════════════════════════════════════════════════════════════════
def explorer() -> None:
    ui.page_title("County explorer", "Everything this analysis knows about one county. Type to search.")
    allc = ui.counties()
    names = (allc["countyname"] + ", " + allc["stateabbrev"]).set_axis(allc["countyfips"]).sort_values()
    fips = st.selectbox("County", list(names.index), index=list(names.index).index(24033), format_func=names.get,
                        key="explore_fips")
    row = allc.set_index("countyfips").loc[fips]
    g = G.set_index("countyfips")
    st.markdown(f'<h2 class="section">{names[fips]}</h2>', unsafe_allow_html=True)
    st.caption(f"{row['statename']} · {row['region']} · commuting zone {row['czname']} · "
               f"{row['county_pop2019']:,.0f} residents (2019) · "
               f"{row['pooled_pooled_count']:,.0f} children below the median parent income")
    if fips in g.index:
        r = g.loc[fips]
        pct = (G["gap"] < r["gap"]).mean()
        k = st.columns(4)
        k[0].metric(f"{WHO}boys' {SHORT}".capitalize(), f"{r['boys']:.1f}")
        k[1].metric(f"{WHO}girls' {SHORT}".capitalize(), f"{r['girls']:.1f}")
        k[2].metric("Gap (95% CI)", ui.fmt_gap(r["gap"], OUTCOME), help=f"95% CI {r['ci_low']:+.2f} to {r['ci_high']:+.2f}")
        k[3].metric("Reliability-adjusted gap", ui.fmt_gap(r["gap_adj"], OUTCOME),
                    help=f"Reliability {r['reliability']:.2f}: share of this county's estimate that is trusted.")
        st.markdown(f"This gap is lower than in **{pct:.0%}** of counties. Its 95% confidence interval runs from "
                    f"{r['ci_low']:+.2f} to {r['ci_high']:+.2f} {UNIT}"
                    + (" and excludes zero." if (r["ci_low"] > 0 or r["ci_high"] < 0) else ", which includes zero."))
    else:
        st.info(f"The Atlas withholds the {WHO.lower()}boys' or girls' estimate for this county, so it has no gap for "
                "this group. Try another race in the sidebar.", icon=":material/visibility_off:")

    a, b = st.columns(2)
    with a:
        st.markdown('<h2 class="chart-title">By race</h2>', unsafe_allow_html=True)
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
        st.caption("Blank = the firm masks this county (too little activity to publish).")

    wk = ui.weekly()
    mine = wk[wk["countyfips"] == fips].dropna(subset=["spend"])
    if len(mine):
        nat = wk.merge(allc[["countyfips", "county_pop2019"]], on="countyfips").dropna(subset=["spend"])
        nat = nat.assign(wx=nat["spend"] * nat["county_pop2019"]).groupby("week")[["wx", "county_pop2019"]].sum()
        nat = (nat["wx"] / nat["county_pop2019"]).rename("spend").reset_index()
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=nat["week"], y=nat["spend"], name="All covered counties", mode="lines",
                                 line=dict(color=MUTED, width=2, dash="dash")))
        fig.add_trace(go.Scatter(x=mine["week"], y=mine["spend"], name=names[fips], mode="lines",
                                 line=dict(color=GIRLS, width=3)))
        fig.add_hline(y=0, line=dict(color=INK, width=1))
        ui.layout(fig, f"Card spending in {names[fips]}, 2020–21", "% change vs. January 2020", 380)
        fig.update_layout(hovermode="x unified")
        out = mine[["week", "spend"]].merge(nat, on="week", suffixes=("", "_all"))
        out["week"] = out["week"].dt.date
        ui.show(fig, out.rename(columns={"week": "Week", "spend": names[fips], "spend_all": "All covered counties"}).round(1))
    st.download_button("Download this county's row (CSV)", allc[allc["countyfips"] == fips].to_csv(index=False),
                       file_name=f"county_{fips:05d}.csv", mime="text/csv", icon=":material/download:")


# ═══ 8. Policy memo & methods ═══════════════════════════════════════════════════════════════════════
def memo() -> None:
    ui.page_title("Policy memo and methods", "What a policymaker can and cannot conclude, and how every number "
                                             "in these dashboards is built.")
    base = mg.gap_frame(ui.counties())
    t = mg.mean_gap_tests(base)
    md = base.set_index("countyfips")
    pg, mo, bc = md.loc[24033], md.loc[24031], md.loc[24510]
    d = mg.regression_sample(base)
    r2 = mg.coef_row(mg.regress(d, ("log_pop", "region", "pooled_rank")))
    sup = mg.suppression(ui.counties())
    tabs = st.tabs(["Policy memo", "Data and methods", "Limitations", "Downloads"])
    with tabs[0]:
        st.markdown(f"""
**To:** Maryland Governor's Office for Children and the Prince George's County Council
**Re:** Low-income boys are falling behind girls in Maryland: what the data can and cannot tell you

**Recommendation.** Fund a boys-focused mentoring and summer-jobs program for low-income teens in Prince George's
County and Baltimore City, allocate its slots by lottery, and roll it out in phases so its effect can be measured.

**What the evidence shows.** Among children from low-income families born 1978–83, girls reach a higher adult
household income rank than boys in {t['share_girls_ahead']:.0%} of U.S. counties, by {abs(t['mean_gap']):.1f}
percentile points in the average county *(descriptive)*. Maryland's large jurisdictions far exceed that: the gap is
{pg['gap']:+.1f} in Prince George's (95% CI {pg['ci_low']:+.1f} to {pg['ci_high']:+.1f}), {bc['gap']:+.1f} in
Baltimore City and {mo['gap']:+.1f} in Montgomery, against a {base['gap'].median():+.1f} national median
*(descriptive)*. These counties are large, so their estimates are precise, and Prince George's gap is statistically
larger than Montgomery's *(descriptive)*. Nationally, girls' advantage is greater in more populous counties and
where more low-income boys were incarcerated *(descriptive)*.

**What it does not show.** None of these numbers shows that a county feature *causes* boys to fall behind. The 2020
card-spending shock is only weakly related to the gap: holding county size, region and overall mobility fixed, a
10-point larger April 2020 drop goes with a gap about {10 * r2['Slope']:.2f} points wider, and spending explains
about 2% of the variation between counties *(predictive)*. It should not be used to target programs. Because the
outcome is household income, part of the gap may reflect marriage and partners' earnings rather than boys' own
earnings, and these children are now in their forties.

**Who is invisible.** To protect privacy, the Atlas withholds estimates for small groups: Black boys' outcome is
missing in {sup['share']:.0%} of U.S. counties and {sup['by_size'].iloc[0]['share_suppressed']:.0%} of the smallest.
Small counties are also noisy, so they should not be ranked on raw numbers; use the reliability-adjusted gaps.

**What we would need next.** (1) A causal design: program slots allocated by lottery and a phased rollout across
school districts *(causal, once run)*. (2) Outcomes by gender for current cohorts from linked school, arrest and
wage records, with individual rather than household earnings. (3) Privacy-protected access, such as a secure data
enclave, so that small groups are counted rather than withheld.
""")
    with tabs[1]:
        st.markdown(f"""
**Sample.** Opportunity Atlas county file (3,219 rows): drop Puerto Rico (78 rows, no child counts), keep counties
with both a boys' and a girls' estimate: **{len(base):,} counties** (50 states + DC). Missing values are never set to
0. Per-child statistics use the {int(base['w'].notna().sum()):,} counties with a child count.

**Outcomes.** `kfr`: mean household income rank at ages 31–37 (2014–15) for children whose parents were at the 25th
percentile, shown 0–100. `jail`: share incarcerated on April 1, 2010. Gap = boys − girls of the same race and county;
SE = √(SE²boys + SE²girls).

**Reliability adjustment.** Empirical Bayes: signal variance = Var(gap) − mean(SE²); reliability = signal ÷ (signal +
SE²); adjusted = mean + reliability × (gap − mean).

**2020 shock.** Opportunity Insights Economic Tracker. Affinity card spending (daily, by cardholder's county) and
Womply small-business revenue and open merchants (weekly, by business location), each a % change against the
county's own January 2020 level. April 2020 = mean of April 1–30 (Affinity) or of the weeks ending in April (Womply).
Merged on `countyfips = state × 1000 + county`, one-to-one, row count checked.

**Inference.** Paired and Welch t-tests and an F-test across counties; one-way ANOVA across terciles; χ² for
suppression by size and region; OLS with HC1 or state-clustered standard errors.
""")
    with tabs[2]:
        st.markdown(
            "- **Descriptive, not causal.** Every comparison is between county averages.\n"
            "- **Different people, different times.** Outcomes describe adults born 1978–83; the 2020 data describe "
            "everyone who used a card that year.\n"
            "- **Household income.** A woman's household rank includes her partner's income.\n"
            "- **Coverage.** Card data cover about half of counties and small-business data about a quarter; both "
            "miss the smallest counties and cash-paying households.\n"
            "- **Privacy.** Withheld subgroup estimates hide exactly the small populations a policy might target.\n"
            "- **Tracker updates.** The tracker's files can be revised; the committed snapshot fixes these numbers.")
    with tabs[3]:
        st.download_button("Download the county file (CSV)", ui.counties().to_csv(index=False),
                           file_name="counties.csv", mime="text/csv", icon=":material/download:")
        st.download_button(f"Download the current gaps: {WHO.lower()}{SHORT} (CSV)", G.to_csv(index=False),
                           file_name=f"gaps_{RACE}_{OUTCOME}.csv", mime="text/csv", icon=":material/download:")


# ── navigation ──────────────────────────────────────────────────────────────────────────────────────
PAGES = [  # (function, title, icon, url path)
    (overview, "Overview", "map", "overview"),
    (the_gap, "The gap", "bar_chart", "gap"),
    (precision, "Precision", "target", "precision"),
    (shock, "The 2020 shock", "show_chart", "shock"),
    (visibility, "Who's invisible", "visibility_off", "visibility"),
    (regression, "Regression lab", "science", "regression"),
    (explorer, "County explorer", "search", "explorer"),
    (memo, "Policy memo & methods", "description", "memo"),
]
# The test suite opens a given dashboard first by setting MOBILITYGAP_START_PAGE (AppTest cannot switch to
# function pages); everyone else lands on the overview.
start = os.environ.get("MOBILITYGAP_START_PAGE", "overview")
pages = [st.Page(f, title=t, icon=f":material/{i}:", url_path=u, default=(u == start)) for f, t, i, u in PAGES]
st.navigation(pages).run()
ui.footer()
ui.a11y_helper()
