# Interactive versions of Fig 1, 2 and 4, saved as .html files in visualizations/ (open them in a browser).
#   Fig 1 and Fig 4: maps made with GeoDataFrame.explore() (folium), as in the CP101 W11 lecture on Oakland
#     311 data: column= colors the shapes, tooltip= shows details on hover, m= puts several layers on one map,
#     and m.save() writes the .html (CP101 Lab 10). The maps load Leaflet and the basemap from the internet.
#   Fig 2 and Fig 5: Plotly Express (CP101 W9 S1), saved with the chart code inside, so they also work offline.
# Each function returns the map or figure, so a notebook can show it.

import json

import folium
import mapclassify
import plotly.express as px
import plotly.graph_objects as go

from src.utils import config
from src.visualization.plot_results import BUBBLE_COLOR, SHORT_Q, bubble_points, format_time, group_label

INCOME_GROUPS = list(config.QUARTILES) + ["No income group"]
INCOME_COLORS = [config.QUARTILE_COLORS[q] for q in config.QUARTILES] + [config.NO_GROUP_COLOR]


def add_html(m, html):
    """Put a small box of text (a title or a key) on top of a folium map, like the legend() helper in Lab 11."""
    m.get_root().html.add_child(folium.Element(html))


def tract_map(tracts):
    """A folium map of the tracts colored by income group, with a light gray basemap and a tooltip."""
    t = tracts.to_crs(4326)
    t = t[t["GEOID"] != "06075980401"].copy()  # the Farallon Islands tract, far out at sea
    t["income_group"] = t["income_group"].astype(object).fillna("No income group")
    t["tract"] = t["NAME"].str.split(",").str[0]
    t["income_text"] = [f"${v:,.0f}" if ok else "not reliable" for v, ok in zip(t["income"], t["income_reliable"])]
    t["residents"] = t["pop"].map("{:,.0f}".format)
    t["requests"] = t["request_count"].map("{:,.0f}".format)
    m = t.explore(
        column="income_group", categories=INCOME_GROUPS, cmap=INCOME_COLORS, tiles=None,
        map_kwds={"zoomSnap": 0.25},  # allow zoom levels between whole steps, so the city fills the map
        tooltip=["tract", "income_group", "income_text", "residents", "requests"],
        tooltip_kwds={"aliases": ["Tract", "Income group", "Median household income", "Residents",
                                  "Requests 2022–2025"]},
        style_kwds={"fillOpacity": 0.6, "weight": 0.5, "color": "white"},
        legend_kwds={"caption": "Tract median household income"},
        name="Tracts by income group", control=False)
    folium.TileLayer("Esri.WorldGrayCanvas", control=False).add_to(m)  # light gray basemap, no API key needed
    m.fit_bounds([[37.705, -122.52], [37.835, -122.355]])
    add_html(m, "<style>.leaflet-control-attribution {display: none}</style>")  # credit in the caption instead
    return m




# ---------- Fig 1: tract income + number of requests in 150 m squares ----------

def class_labels(bins, low=1):
    """Upper class limits [3, 9, 90] -> labels ["1–3", "4–9", "10–90"] for the map key."""
    labels = []
    for high in bins:
        high = int(high)
        labels.append(f"{low:,}" if low == high else f"{low:,}–{high:,}")
        low = high + 1
    return labels


def grid_key(subtitle, labels, note):
    """The HTML of the Fig 1 key: three gray boxes with their labels."""
    rows = "".join(f'<div><i style="display:inline-block;width:14px;height:14px;margin-right:6px;'
                   f'vertical-align:-2px;opacity:0.75;background:{color}"></i>{label}</div>'
                   for color, label in zip(config.GRID_COLORS, labels))
    return (f"<b>Requests per 150 m square</b><div style='color:#555'>{subtitle}</div>{rows}"
            f"<div style='color:#666'>{note}</div>")


def make_request_map(tracts, grid, type_grids):
    """Fig 1 as an interactive map: tracts colored by income group, with the number of requests in 150 m
    squares on top (darker = more). The list at the top right shows all requests or one request type, one
    layer at a time (overlay=False, as in Fig 4); the key at the bottom left changes with it.

    grid: compute_metrics.request_grid() of all requests. Squares with GRID_MIN requests or fewer are not
      drawn; the others are in the GRID_BINS classes.
    type_grids: compute_metrics.request_grid_by_type(). Every square with a request is drawn, in 3 classes
      with the same number of squares (quantiles), because the request types differ a lot in size.
    """
    m = tract_map(tracts)
    keys = {}  # layer name -> the HTML of its key

    busy = grid[grid["requests"] > config.GRID_MIN].to_crs(4326)
    name = f"All requests ({grid['requests'].sum():,})"
    busy.explore(
        m=m, column="requests", cmap="grid_grays", scheme="UserDefined",
        classification_kwds={"bins": config.GRID_BINS + [busy["requests"].max()]}, legend=False,
        tooltip=["requests", "tract", "income_group"],
        tooltip_kwds={"aliases": ["Requests in this square", "Tract", "Income group"]},
        style_kwds={"fillOpacity": 0.6, "weight": 0}, name=name, overlay=False, show=True)
    keys[name] = grid_key("All requests", config.GRID_LABELS, f"{config.GRID_MIN} or fewer: not drawn")

    for request_type, squares in type_grids.items():
        squares = squares[["requests", "geometry"]].to_crs(4326)
        squares["geometry"] = squares.geometry.set_precision(0.0001)  # about 10 m: a smaller file, same map
        bins = mapclassify.Quantiles(squares["requests"], k=3).bins
        label = config.TYPE_LAYER_NOTE.get(request_type, request_type)
        name = f"{label} ({squares['requests'].sum():,})"
        squares.explore(
            m=m, column="requests", cmap="grid_grays", scheme="Quantiles", k=3, legend=False,
            tooltip=["requests"], tooltip_kwds={"aliases": ["Requests in this square"]},
            style_kwds={"fillOpacity": 0.6, "weight": 0}, name=name, overlay=False, show=False)
        keys[name] = grid_key(label, class_labels(bins), "3 equal groups of squares (quantiles)")

    folium.LayerControl(position="topright", collapsed=False).add_to(m)
    add_html(m, """<div style="position:fixed;top:10px;left:60px;z-index:1000;background:white;padding:6px 10px;
        font:14px Arial;border-radius:4px;box-shadow:0 1px 4px rgba(0,0,0,.3);max-width:420px">
        <b>Where City-handled 311 requests were filed, 2022–2025</b><br>
        <span style="font-size:12px;color:#555">Pick all requests or one request type on the right. Tract
        color = income group; darker squares = more requests. Hover for details.</span></div>""")
    first = list(keys)[0]
    add_html(m, f"""<div id="gridkey" style="position:fixed;bottom:60px;left:10px;z-index:1000;background:white;
        padding:6px 10px;font:12px Arial;border-radius:4px;box-shadow:0 1px 4px rgba(0,0,0,.3)">{keys[first]}</div>""")
    # when another layer is picked, show its key (baselayerchange is the Leaflet event for a new layer)
    add_html(m, f"""<script>
        var KEYS = {json.dumps(keys)};
        window.addEventListener("load", function () {{
          {m.get_name()}.on("baselayerchange", function (e) {{
            document.getElementById("gridkey").innerHTML = KEYS[e.name];
          }});
        }});
        </script>""")
    path = config.VISUALIZATIONS / "fig1_requests_income_map.html"
    m.save(path)
    print("saved", path.relative_to(config.ROOT))
    return m


# ---------- Fig 2: median time to close by year, with a dropdown ----------

def group_order(table, default):
    """Request type x closure kind pairs, largest first, with the default group first."""
    totals = table.groupby(["request_type", "closure_kind"])["requests"].sum().sort_values(ascending=False)
    groups = [g for g in totals.index if g[1] != "all"] + [g for g in totals.index if g[1] == "all"]
    groups.remove(default)
    return [default] + groups


def make_median_time_chart(table, default=("Street and Sidewalk Cleaning", "work_done")):
    """Fig 2 as an interactive chart: median time to close by year, one line per income group.

    One px.line chart per request group, all put in one figure; the dropdown shows one group at a time.
    Groups whose medians are all under 2 days are shown in hours.
    """
    groups = group_order(table, default)
    fig = go.Figure()
    titles, units = [], []
    for i, (t, k) in enumerate(groups):
        rows = table[(table["request_type"] == t) & (table["closure_kind"] == k)].copy()
        unit = "hours" if rows["median_days"].max() < 2 else "days"
        rows["median_time"] = rows["median_days"] * (24 if unit == "hours" else 1)
        part = px.line(
            rows, x="year", y="median_time", color="income_group", markers=True,
            color_discrete_map=config.QUARTILE_COLORS, category_orders={"income_group": config.QUARTILES},
            hover_data={"requests": ":,", "closed": ":,", "pct_still_open": ":.1f"},
            labels={"year": "Year", "median_time": f"Median ({unit})", "income_group": "Income group",
                    "requests": "Requests", "closed": "Closed", "pct_still_open": "Still open (%)"})
        for trace in part.data:  # 4 lines (Q1-Q4) per group
            trace.visible = (i == 0)
            fig.add_trace(trace)
        name = group_label(t, k) + (" (background, not like-for-like)" if k == "all" else "")
        titles.append(f"{name}<br><sup>Median time to close by tract income group, requests opened 2022–2025 "
                      f"(closed requests; up to {rows['pct_still_open'].max():.1f}% still open)</sup>")
        units.append(unit)

    buttons = [dict(label=group_label(t, k) + (" (background)" if k == "all" else ""), method="update",
                    args=[{"visible": [j // 4 == i for j in range(4 * len(groups))]},
                          {"title.text": titles[i], "yaxis.title.text": f"Median time to close ({units[i]})"}])
               for i, (t, k) in enumerate(groups)]
    fig.update_layout(
        template="plotly_white", height=560, width=950, title=dict(text=titles[0], x=0.01, y=0.95),
        updatemenus=[dict(buttons=buttons, x=1.0, xanchor="right", y=1.2, yanchor="top")],
        legend=dict(title_text="Tract income group", orientation="h", y=-0.2, x=0),
        margin=dict(l=75, r=20, t=120, b=90))
    fig.update_xaxes(tickvals=sorted(table["year"].unique()), title_text="Year the request was opened")
    fig.update_yaxes(rangemode="tozero", title_text=f"Median time to close ({units[0]})")
    path = config.VISUALIZATIONS / "fig2_median_time_by_year.html"
    fig.write_html(path, include_plotlyjs=True)
    print("saved", path.relative_to(config.ROOT))
    return fig


# ---------- Fig 4: one bubble per tract, with a layer switcher ----------

def make_bubble_map(tracts, tract_table, income_table, default=("Street and Sidewalk Cleaning", "work_done")):
    """Fig 4 as an interactive map: tracts colored by income group, one bubble per tract whose size grows
    with the tract's median time to close. Each request group is one layer; the switcher at the top right
    shows one at a time, with the Q1 and Q4 medians in its name. Hover a bubble for the tract's numbers.
    """
    m = tract_map(tracts)
    for i, (t, k) in enumerate(group_order(tract_table, default)):
        points, low, high = bubble_points(tracts.to_crs(4326), tract_table, t, k)
        points["radius"] = 3 + 9 * points["size"] ** 0.5  # 3 px (fastest) to 12 px (slowest); area ~ size
        points["median_time"] = points["median_days"].apply(format_time)
        points["tract"] = points["NAME"].str.split(",").str[0]
        points["request_type"] = group_label(t, k)
        medians = income_table.loc[(t, k), "median_days"]
        name = (f"{group_label(t, k)}: Q1 {format_time(medians[config.QUARTILES[0]])}, "
                f"Q4 {format_time(medians[config.QUARTILES[3]])}")
        points.explore(
            m=m, name=name, overlay=False, show=(i == 0), marker_type="circle_marker",  # overlay=False: one at a time
            tooltip=["request_type", "tract", "income_group", "median_time", "requests", "pct_still_open"],
            tooltip_kwds={"aliases": ["Request type", "Tract", "Income group", "Median time to close", "Requests",
                                      "Still open (%)"]},
            style_kwds={"style_function": lambda f: {"radius": f["properties"]["radius"]},
                        "fillColor": BUBBLE_COLOR, "fillOpacity": 0.8, "color": "white", "weight": 0.8})
    folium.LayerControl(collapsed=False).add_to(m)
    m.fit_bounds([[37.705, -122.52], [37.835, -122.355]], padding_bottom_right=(420, 0))  # room for the list
    add_html(m, "<style>.leaflet-control-layers {font-size: 11px; line-height: 1.25}</style>")
    add_html(m, f"""<div style="position:fixed;top:10px;left:60px;z-index:1000;background:white;padding:6px 10px;
        font:14px Arial;border-radius:4px;box-shadow:0 1px 4px rgba(0,0,0,.3);max-width:430px">
        <b>Median time to close in each tract, 2022–2025</b><br>
        <span style="font-size:12px;color:#555">Pick a request type on the right (its name gives the
        median in {SHORT_Q[config.QUARTILES[0]]} and {SHORT_Q[config.QUARTILES[3]]} tracts). One bubble per tract
        (at least {config.MIN_CLOSED_TRACT} closed requests): small = fastest tracts of that type, big =
        slowest. Hover a bubble for its median.</span></div>""")
    path = config.VISUALIZATIONS / "fig4_median_time_bubble_map.html"
    m.save(path)
    print("saved", path.relative_to(config.ROOT))
    return m


# ---------- Fig 5: Q1 vs Q4 gap in each request group ----------

def make_gap_chart(table):
    """Fig 5 as an interactive chart: a diverging bar chart (px.bar, CP101 W9) of the Q1 vs Q4 gap.

    table: compute_metrics.q1_vs_q4(). Bars to the right: Q1 (lowest income) waits longer; to the left: Q4
    (highest income) waits longer. The gray band marks gaps under GAP_BAND %. A lighter bar with * means
    that MIN_OPEN_FLAG % or more of Q1's or Q4's requests are still open, so its medians are less certain.
    """
    t = table.copy()
    many_open = t[["q1_pct_open", "q4_pct_open"]].max(axis=1) >= config.MIN_OPEN_FLAG
    t["group"] = [group_label(r, k) + (" *" if flag else "")
                  for r, k, flag in zip(t["request_type"], t["closure_kind"], many_open)]
    q1_longer, q4_longer, same = "Q1 (lowest income) waits longer", "Q4 (highest income) waits longer", "Under 10% apart"
    t["direction"] = same
    t.loc[t["gap_pct"] >= config.GAP_BAND, "direction"] = q1_longer
    t.loc[t["gap_pct"] <= -config.GAP_BAND, "direction"] = q4_longer
    t["medians"] = [f"Q1 {format_time(a)} vs Q4 {format_time(b)}" for a, b in zip(t["q1_days"], t["q4_days"])]
    t["gap"] = t["gap_pct"].abs().round(0)

    fig = px.bar(
        t, x="gap_pct", y="group", orientation="h", color="direction", text="medians",
        color_discrete_map={q1_longer: config.QUARTILE_COLORS[config.QUARTILES[0]], same: "#a7a7ad",
                            q4_longer: config.QUARTILE_COLORS[config.QUARTILES[3]]},
        category_orders={"group": list(t["group"]), "direction": [q1_longer, same, q4_longer]},
        hover_data={"gap_pct": False, "gap": True, "q1_closed": ":,", "q4_closed": ":,",
                    "q1_pct_open": ":.1f", "q4_pct_open": ":.1f"},
        labels={"group": "", "direction": "", "gap": "Slower group waits (% longer)",
                "q1_closed": "Q1 closed requests", "q4_closed": "Q4 closed requests",
                "q1_pct_open": "Q1 still open (%)", "q4_pct_open": "Q4 still open (%)"})
    for trace in fig.data:  # lighter bars where many requests are still open
        trace.marker.opacity = [0.45 if name.endswith("*") else 1 for name in trace.y]
    fig.update_traces(textposition="outside", cliponaxis=False, textfont_size=11)

    fig.add_vrect(x0=-config.GAP_BAND, x1=config.GAP_BAND, fillcolor="#eeeeee", line_width=0, layer="below")
    fig.add_vline(x=0, line_color="#333333", line_width=1)
    ticks = [-150, -100, -50, 0, 50, 100, 150]
    fig.update_xaxes(range=[-240, 230], tickvals=ticks, ticktext=[f"{abs(v)}%" for v in ticks],  # room for labels
                     title_text="How much longer the slower group waits (%)")
    fig.update_layout(
        template="plotly_white", height=760, width=1000,
        title=dict(text="Q1 vs Q4: difference in median time to close, by request type<br>"
                        "<sup>Lowest- (Q1) vs highest-income (Q4) tracts, requests opened 2022–2025, closed "
                        f"requests. * lighter bar: {config.MIN_OPEN_FLAG}% or more still open.</sup>", x=0.01),
        legend=dict(orientation="h", y=-0.12, x=0),
        margin=dict(l=20, r=20, t=90, b=120))
    fig.add_annotation(text=config.SOURCE, xref="paper", yref="paper", x=0, y=-0.2, showarrow=False,
                       font=dict(size=11, color="#666666"), xanchor="left")
    path = config.VISUALIZATIONS / "fig5_q1_vs_q4_gap.html"
    fig.write_html(path, include_plotlyjs=True)
    print("saved", path.relative_to(config.ROOT))
    return fig
