"""Shared look, accessibility helpers, cached data and global settings for every dashboard page."""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

APP = Path(__file__).resolve().parent
ROOT = APP.parent
sys.path.insert(0, str(ROOT / "src"))
import mobilitygap as mg  # noqa: E402

# ── palette: checked for colour-vision-deficiency separation and >= 3:1 against white ─────────────
GIRLS, BOYS, BLUE, PINK = "#a00498", "#048243", "#0485d1", "#da467d"
INK, MUTED, GRID, ACCENT = "#1d1b2e", "#565a6e", "#e9e6f2", "#6a1fb0"
GROUP_COLORS = [GIRLS, BLUE, BOYS]                      # tercile 1, 2, 3
GROUP_SYMBOLS = ["circle", "square", "diamond"]          # shape as well as colour
GROUP_DASH = ["solid", "dash", "dot"]
DIVERGING = [[0.0, "#6d0068"], [0.25, "#c86bc2"], [0.5, "#f4f2f6"], [0.75, "#6fbf8e"], [1.0, "#03512a"]]
DIVERGING_REVERSED = [[p, c] for (p, _), (_, c) in zip(DIVERGING, DIVERGING[::-1])]   # for outcomes where a positive gap favours girls
FONT = dict(family="Inter, Segoe UI, Helvetica, Arial, sans-serif", size=13, color=INK)

OUTCOME_UNITS = {"kfr": "percentile points", "kir": "percentile points", "working": "percentage points",
                 "married": "percentage points", "jail": "percentage points"}
OUTCOME_SHORT = {"kfr": "household income rank", "kir": "own income rank", "working": "employment rate",
                 "married": "marriage rate", "jail": "incarceration rate"}
OUTCOME_WHEN = {"kfr": "2014–15, at ages 31–37", "kir": "2014–15, at ages 31–37", "working": "2015, at ages 32–37",
                "married": "2015, at ages 32–37", "jail": "April 1, 2010, at ages 27–32"}
OUTCOME_HELP = {
    "kfr": "Household income rank: percentile in the national distribution of household income (own plus "
           "spouse's earnings), 2014–15.",
    "kir": "Own income rank: percentile in the national distribution of individual income (own earnings only), "
           "2014–15.",
    "working": "Employment rate: share with any W-2 wage earnings in 2015.",
    "married": "Marriage rate: share filing their 2015 tax return as married. Neither higher nor lower is 'better'.",
    "jail": "Incarceration rate: share in a prison, jail or other correctional facility on April 1, 2010.",
}


# ── data (cached) ───────────────────────────────────────────────────────────────────────────────────
# Each cache is keyed on the data file's modification time as well as the code, so a redeploy with new data
# never serves a table cached from the old files.
PROCESSED = ROOT / "data" / "processed"


def _stamp(name: str) -> float:
    return (PROCESSED / name).stat().st_mtime


@st.cache_data(show_spinner=False)
def _counties(stamp: float) -> pd.DataFrame:
    return mg.load_counties()


@st.cache_data(show_spinner=False)
def _weekly(stamp: float) -> pd.DataFrame:
    return mg.load_weekly()


@st.cache_data(show_spinner=False)
def _geojson(stamp: float) -> dict:
    return json.loads((PROCESSED / "counties_geo.json").read_text())


@st.cache_data(show_spinner=False)
def _gaps(race: str, outcome: str, stamp: float) -> pd.DataFrame:
    g, _ = mg.shrink(mg.gap_frame(counties(), race, outcome))
    return g


def counties() -> pd.DataFrame:
    return _counties(_stamp("counties.csv"))


def weekly() -> pd.DataFrame:
    return _weekly(_stamp("tracker_weekly.csv.gz"))


def geojson() -> dict:
    return _geojson(_stamp("counties_geo.json"))


def gaps(race: str, outcome: str) -> pd.DataFrame:
    return _gaps(race, outcome, _stamp("counties.csv"))


# ── global settings, kept in the URL so any view can be shared ──────────────────────────────────────
def settings() -> tuple[str, str]:
    """Sidebar: outcome and race. Values are read from / written to ?outcome=…&race=… ."""
    ss, q = st.session_state, st.query_params
    if "init" not in ss:
        ss["outcome"] = q.get("outcome") if q.get("outcome") in mg.OUTCOME_VARS else "kfr"
        ss["race"] = q.get("race") if q.get("race") in mg.RACES else "pooled"
        ss["init"] = True
    with st.sidebar:
        st.header("What to compare")
        st.radio("Adult outcome", list(mg.OUTCOME_VARS), format_func=mg.OUTCOME_VARS.get, key="outcome",
                 help=" ".join(OUTCOME_HELP.values()))
        st.selectbox("Children of which race", list(mg.RACES), format_func=mg.RACES.get, key="race",
                     help="Boys are always compared with girls of the same race in the same county.")
        st.caption(f"Measured {OUTCOME_WHEN[ss['outcome']]}. All children grew up in low-income families "
                   "(parents at the 25th income percentile) and were born 1978–83.")
    want = {k: v for k, v in {"outcome": ss["outcome"], "race": ss["race"]}.items()
            if v != {"outcome": "kfr", "race": "pooled"}[k]}
    if {k: q.get(k) for k in ("outcome", "race") if q.get(k)} != want:
        for k in ("outcome", "race"):
            if k in q and k not in want:
                del q[k]
        for k, v in want.items():
            q[k] = v
    return ss["outcome"], ss["race"]


def girls_better(gap: pd.Series | float, outcome: str):
    """Girls ahead: a negative gap for income, employment (and marriage: girls' rate higher); positive for jail."""
    return mg.girls_ahead(gap, outcome)


def gap_words(outcome: str) -> str:
    what = "rank" if outcome in ("kfr", "kir") else "rate"
    tail = {"jail": "above 0 = boys incarcerated more", "married": "below 0 = girls more often married"}.get(
        outcome, "below 0 = girls ahead")
    return f"boys' {what} − girls' {what}; {tail}"


def ahead_words(outcome: str) -> str:
    """How to say 'girls ahead' for this outcome."""
    return "girls' rate is higher" if outcome == "married" else "girls do better"


def favour_words(outcome: str) -> tuple[str, str]:
    """Labels for the two ends of the gap ranking."""
    if outcome == "married":
        return "Girls' marriage rate furthest above boys'", "Boys' marriage rate furthest above girls'"
    return "Most in girls' favour", "Most in boys' favour"


def takeaway(text: str) -> None:
    """One-sentence bottom line at the top of a page."""
    st.markdown(f'<div class="takeaway" role="note"><span class="label">Bottom line</span>'
                f'<span class="text">{text}</span></div>', unsafe_allow_html=True)


# ── page furniture ──────────────────────────────────────────────────────────────────────────────────
def inject_css() -> None:
    st.markdown(f"<style>{(APP / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def hero(kicker: str, title: str, body: str) -> None:
    st.markdown(f"""<header class="hero"><div class="kicker">{kicker}</div><h1>{html.escape(title)}</h1>
                <p>{body}</p></header>""", unsafe_allow_html=True)


def section(title: str, intro: str | None = None) -> None:
    st.markdown(f'<h2 class="section">{html.escape(title)}</h2>', unsafe_allow_html=True)
    if intro:
        st.markdown(f'<p class="page-intro">{intro}</p>', unsafe_allow_html=True)


def page_title(title: str, intro: str) -> None:
    """Each dashboard gets one real <h1> (the overview's lives in its hero)."""
    st.markdown(f'<h1 class="page-h1" style="font-size:2rem;font-weight:800;letter-spacing:-.02em;'
                f'padding:.2rem 0 .4rem;margin:0">{html.escape(title)}</h1>', unsafe_allow_html=True)
    st.markdown(f'<p class="page-intro">{intro}</p>', unsafe_allow_html=True)


def finding(num: str, what: str, why: str) -> str:
    return (f'<div class="finding"><div class="num">{num}</div><div class="what">{what}</div>'
            f'<div class="why">{why}</div></div>')


def footer() -> None:
    st.markdown(
        """<footer class="footer">Data: Opportunity Insights, <em>The Opportunity Atlas</em> (Chetty, Friedman,
        Hendren, Jones &amp; Porter 2018), county outcomes and covariates for children born 1978–83; Opportunity Insights
        <em>Economic Tracker</em> (Chetty, Friedman, Stepner &amp; the OI Team), Affinity Solutions card spending and
        Womply small-business revenue; county populations from the tracker's GeoIDs file. All numbers are recomputed
        from the committed files.
        <a href="https://github.com/ingriddy1017/Gender-Gap-Mobility" target="_blank" rel="noopener">View the code,
        report and notebook on GitHub<span class="sr-only"> (opens in a new tab)</span></a>.</footer>""",
        unsafe_allow_html=True)


def a11y_helper() -> None:
    """Streamlit exposes no ARIA hooks, so a zero-height helper adds them: a named settings landmark, icon-font
    ligatures hidden from screen readers, and each chart announced as an image named after its heading.
    It re-applies after every redraw and does nothing if Streamlit's markup changes."""
    helper = """<script>
(() => {
  const frame = window.frameElement;
  if (frame) { frame.title = "accessibility helper"; frame.setAttribute("aria-hidden", "true");
               frame.setAttribute("tabindex", "-1"); }
  const doc = window.parent.document;
  if (doc.getElementById("a11y-helper")) return;
  const s = doc.createElement("script");
  s.id = "a11y-helper";
  s.textContent = `(() => {
    const patch = () => {
      const sb = document.querySelector('[data-testid="stSidebar"]');
      if (sb && sb.getAttribute("role") !== "complementary") {
        sb.setAttribute("role", "complementary"); sb.setAttribute("aria-label", "Navigation and settings"); }
      const nav = document.querySelector('[data-testid="stSidebarNav"]');
      if (nav && !nav.getAttribute("aria-label")) nav.setAttribute("aria-label", "Dashboards");
      document.querySelectorAll('[data-testid="stIconMaterial"]:not([aria-hidden])')
        .forEach(e => e.setAttribute("aria-hidden", "true"));
      document.querySelectorAll('[data-testid="stPlotlyChart"]').forEach(c => {
        const box = c.closest('[data-testid="stElementContainer"]');
        const h = box && box.previousElementSibling && box.previousElementSibling.querySelector("h2.chart-title");
        if (!h) return;
        const label = "Chart: " + h.textContent.trim() + ". The numbers are in the table below it.";
        if (c.getAttribute("aria-label") !== label) { c.setAttribute("role", "img"); c.setAttribute("aria-label", label); }
      });
    };
    patch();
    let queued = false;
    new MutationObserver(() => { if (!queued) { queued = true; requestAnimationFrame(() => { queued = false; patch(); }); } })
      .observe(document.body, { childList: true, subtree: true });
  })();`;
  doc.head.appendChild(s);
})();
</script>"""
    if hasattr(st, "iframe"):                       # Streamlit >= 1.5x; components.html is being removed
        st.iframe(helper, height=1, tab_index=-1)
    else:
        components.html(helper, height=0)


# ── charts ──────────────────────────────────────────────────────────────────────────────────────────
def layout(fig: go.Figure, title: str, ytitle: str = "", height: int = 420, xtitle: str | None = None) -> go.Figure:
    fig.update_layout(
        title=dict(text=title[:1].upper() + title[1:]), height=height, font=FONT, plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=10, r=28, t=30, b=10), hovermode="closest",
        legend=dict(orientation="h", y=-0.2, x=0, font=dict(color=INK), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="white", font=dict(color=INK, family=FONT["family"])))
    fig.update_xaxes(showgrid=False, linecolor=MUTED, tickfont=dict(color=MUTED), title_font=dict(color=MUTED),
                     zeroline=False, title=xtitle)
    fig.update_yaxes(title=ytitle, gridcolor=GRID, zeroline=False, linecolor=MUTED, tickfont=dict(color=MUTED),
                     title_font=dict(color=MUTED))
    return fig


def show(fig: go.Figure, data: pd.DataFrame | None = None, note: str | None = None) -> None:
    """Title as a real <h2>, no mouse-only toolbar, and the numbers as a table for keyboard and screen-reader users."""
    title = fig.layout.title.text
    if title:
        st.markdown(f'<h2 class="chart-title">{html.escape(title)}</h2>', unsafe_allow_html=True)
        fig.update_layout(title=None)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "scrollZoom": False})
    if note:
        st.caption(note)
    if data is not None:
        with st.expander("Show the numbers behind this chart"):
            st.dataframe(data, hide_index=True, width="stretch")


def county_map(g: pd.DataFrame, value: str, title: str, colorbar: str, zmax: float | None = None,
               state: str | None = None, hover_extra: str = "", colorscale=None, zmid: float | None = 0.0,
               customdata=None, hovertemplate: str | None = None) -> go.Figure:
    d = g.copy()
    d["id"] = d["countyfips"].map(lambda f: f"{int(f):05d}")
    if zmax is None:
        zmax = float(np.nanpercentile(d[value].abs(), 97))
    fig = go.Figure(go.Choropleth(
        geojson=geojson(), locations=d["id"], z=d[value], featureidkey="id",
        colorscale=colorscale or DIVERGING, zmin=(-zmax if zmid == 0 else None), zmax=zmax, zmid=zmid,
        marker_line_width=0.15, marker_line_color="white",
        colorbar=dict(title=dict(text=colorbar, side="top", font=dict(size=12)), orientation="h", x=0.5, xanchor="center",
                      y=-0.02, yanchor="top", thickness=12, len=0.7, tickfont=dict(color=MUTED)),
        customdata=customdata if customdata is not None else np.c_[d["name"], d["gap_se"].round(2)],
        hovertemplate=hovertemplate or ("<b>%{customdata[0]}</b><br>" + f"{colorbar}: " + "%{z:+.2f}"
                                        "<br>Standard error: %{customdata[1]}" + hover_extra + "<extra></extra>")))
    geo = dict(scope="usa", projection_type="albers usa", showlakes=False, bgcolor="white")
    if state:
        geo.update(fitbounds="locations", visible=False)
        fig.update_traces(locations=d.loc[d["stateabbrev"] == state, "id"],
                          z=d.loc[d["stateabbrev"] == state, value],
                          customdata=(customdata[d["stateabbrev"].to_numpy() == state] if customdata is not None
                                      else np.c_[d.loc[d["stateabbrev"] == state, "name"],
                                                 d.loc[d["stateabbrev"] == state, "gap_se"].round(2)]))
    fig.update_geos(**geo)
    fig.update_layout(title=dict(text=title), height=520, margin=dict(l=0, r=0, t=10, b=70), font=FONT,
                      paper_bgcolor="white", dragmode=False)
    return fig


def fmt_gap(x: float, outcome: str) -> str:
    return f"{x:+.1f} {'pts' if outcome in ('kfr', 'kir') else 'pp'}"
