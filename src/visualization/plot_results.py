# Functions that make the map and the charts. Each one saves a .png to visualizations/
# and returns a one-sentence caption for the report.
#
# Time to close = days from Opened to Closed. Medians use closed requests only.

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

from src.utils import config
from src.utils.helpers import save_figure

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

KIND_COLORS = {"work_done": "#1f4e79", "enforcement_visit": "#7a9e3d",
               "owner_notice": "#b5651d", "scheduled": "#7f5a9e"}
# tick marks for a time axis in days
TIME_TICKS = [1 / 24, 0.25, 1, 7, 30, 180]
TIME_LABELS = ["1 hour", "6 hours", "1 day", "1 week", "1 month", "6 months"]


def group_label(request_type, kind):
    """'Graffiti — Owner notified'."""
    return f"{request_type} — {config.CLOSURE_KINDS[kind]}"


def plot_request_map(tracts):
    """Map of cleaned requests per tract: a check that the spatial join worked."""
    ax = tracts.plot(column="request_count", cmap="YlOrRd", edgecolor="grey",
                     linewidth=0.3, legend=True, figsize=(10, 10),
                     legend_kwds={"label": "Assigned requests, 2022-2025 (count)"})
    ax.set_title("SF 311 requests by census tract, 2022–2025\n"
                 "Spatial join check — counts, not time to close")
    # Focus the display on the study area; retain all tracts in the saved data.
    view = gpd.GeoSeries(gpd.points_from_xy([-122.52, -122.35], [37.70, 37.84]),
                         crs="EPSG:4326").to_crs(config.CRS).total_bounds
    ax.set_xlim(view[0] - 1000, view[2] + 1000)
    ax.set_ylim(view[1] - 1000, view[3] + 1000)
    ax.set_axis_off()
    save_figure(ax.figure, "requests_by_tract.png", source=None)
    return (f"Number of cleaned 311 requests assigned to each census tract, 2022-2025 "
            f"({tracts['request_count'].sum():,} requests in {len(tracts)} tracts).")


def plot_requests_by_type(table):
    """Chart 1: number of requests of each request type and closure kind, 2022-2025."""
    table = table.sort_values("requests")  # largest bar on top
    labels = [group_label(t, k) for t, k in table.index]
    colors = [KIND_COLORS[k] for _, k in table.index]
    fig, ax = plt.subplots(figsize=(9, 7))
    bars = ax.barh(labels, table["requests"] / 1000, color=colors)
    texts = [f"{n:,} ({p:.1f}%)" for n, p in zip(table["requests"], table["pct"])]
    ax.bar_label(bars, labels=texts, padding=3, fontsize=8)
    ax.set_xlim(0, table["requests"].max() / 1000 * 1.3)
    ax.set_xlabel("Cleaned 311 requests, 2022-2025 (thousands)")
    handles = [Line2D([], [], marker="s", ls="", color=c, label=config.CLOSURE_KINDS[k])
               for k, c in KIND_COLORS.items()]
    ax.legend(handles=handles, title="Closure kind", frameon=False, loc="lower right")
    ax.set_title("Cleaned 311 requests by request type and closure kind, San Francisco 2022-2025",
                 loc="left")
    save_figure(fig, "chart1_requests_by_type.png",
                source="Source: DataSF 311 Cases (opened 2022-2025, cleaned).")

    top, second = table.index[-1], table.index[-2]
    return (f"{group_label(*top)} makes up {table.loc[top, 'pct']:.0f}% of the "
            f"{table['requests'].sum():,} cleaned requests from 2022 to 2025, followed by "
            f"{group_label(*second)} ({table.loc[second, 'pct']:.0f}%).")


def plot_time_to_close_within_groups(table):
    """Chart 2 (main): median time to close in Q1-Q4, inside each request type x closure kind.

    One row per group; the four dots in a row are the four income groups. A dot is left out
    (and the row says which) when fewer than MIN_CLOSED requests in that income group closed.
    """
    medians = table["median_days"].where(table["enough"]).unstack("income_group")[config.QUARTILES]
    requests = table["requests"].groupby(level=["request_type", "closure_kind"]).sum()
    # order: closure kind, then the biggest groups first
    order = sorted(medians.index, key=lambda g: (list(config.CLOSURE_KINDS).index(g[1]),
                                                 -requests[g]))
    medians = medians.loc[order]

    fig, ax = plt.subplots(figsize=(10, 0.5 * len(order) + 1.5))
    y = np.arange(len(order))[::-1]
    # the four dots of a row sit a little apart (Q1 on top), so equal values do not hide each other
    offsets = dict(zip(config.QUARTILES, [0.24, 0.08, -0.08, -0.24]))
    for row, group in zip(y, order):
        values = medians.loc[group].dropna()
        if len(values) > 1:
            ax.plot([values.min(), values.max()], [row, row], color="#cccccc", lw=6, zorder=1,
                    solid_capstyle="round")
        for q in config.QUARTILES:
            if q in values:
                ax.scatter(values[q], row + offsets[q], s=30, color=config.QUARTILE_COLORS[q],
                           zorder=2, edgecolor="black", linewidth=0.3)
        missing = [q.split()[0] for q in config.QUARTILES if q not in values]
        note = f"n = {requests[group]:,}"
        if missing:
            note += f"; too few closed in {', '.join(missing)}"
        ax.text(1.01, row, note, transform=ax.get_yaxis_transform(), va="center", fontsize=7,
                color="#555555")
    # a line between closure kinds
    kinds = [g[1] for g in order]
    for i in range(1, len(order)):
        if kinds[i] != kinds[i - 1]:
            ax.axhline(y[i] + 0.5, color="#999999", lw=0.8, ls="--")

    ax.set_yticks(y, [group_label(*g) for g in order], fontsize=8)
    ax.set_xscale("log")
    ax.set_xticks(TIME_TICKS, TIME_LABELS)
    ax.minorticks_off()
    ax.grid(axis="x", color="#eeeeee")
    ax.set_xlabel("Time to close (median of closed requests, log scale)")
    handles = [Line2D([], [], marker="o", ls="", color=config.QUARTILE_COLORS[q], label=q)
               for q in config.QUARTILES]
    ax.legend(handles=handles, title="Tract income quartile", frameon=False, ncol=4,
              loc="lower center", bbox_to_anchor=(0.4, 1.0))
    ax.set_title("Time to close by tract income, compared within the same request type and "
                 "closure kind\nSan Francisco 311, requests opened 2022-2025", loc="left", pad=40)
    fig.subplots_adjust(bottom=0.07)  # less empty space between the axis and the source line
    save_figure(fig, "chart2_time_to_close_within_groups.png")

    both = medians.dropna(subset=[config.QUARTILES[0], config.QUARTILES[3]])
    slower = (both[config.QUARTILES[0]] > both[config.QUARTILES[3]]).sum()
    ratio = (both[config.QUARTILES[0]] / both[config.QUARTILES[3]])
    most, least = ratio.idxmax(), ratio.idxmin()
    close = ratio.between(0.9, 1.1).sum()
    return (f"Inside each request type and closure kind, the median Q1 (lowest-income) request took "
            f"longer to close than the median Q4 (highest-income) request in {slower} of {len(both)} "
            f"groups with enough closed requests, and the two medians are within 10% of each other in "
            f"{close} groups. The largest Q1/Q4 ratio is "
            f"{ratio[most]:.2f} ({group_label(*most)}); the smallest is {ratio[least]:.2f} "
            f"({group_label(*least)}). These are descriptive differences, not causes.")


def plot_time_to_close_all_requests(table):
    """Chart 4 (background only): median time to close in each income quartile, all types pooled."""
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    colors = [config.QUARTILE_COLORS[q] for q in table.index]
    bars = ax.bar(table.index, table["median_days"], color=colors)
    labels = [f"{d:.2f} days ({d * 24:.0f} h)\nn = {n:,}"
              for d, n in zip(table["median_days"], table["requests"])]
    ax.bar_label(bars, labels=labels, padding=3, fontsize=8)
    ax.set_ylim(0, table["median_days"].max() * 1.35)
    ax.set_xlabel("Tract median household income quartile")
    ax.set_ylabel("Time to close, days\n(median of closed requests)")
    ax.set_title("Background: time to close by tract income, all request types together\n"
                 "Not a like-for-like comparison (the mix of types differs by quartile)", loc="left")
    save_figure(fig, "chart4_time_to_close_all_requests.png")

    low, high = table.loc[config.QUARTILES[0]], table.loc[config.QUARTILES[3]]
    return (f"With all request types together, the median request closed in "
            f"{low['median_days'] * 24:.0f} hours in Q1 and {high['median_days'] * 24:.0f} hours in Q4. "
            f"This mixes different types and closure kinds, so it is background for chart 2.")


def plot_requests_by_year(table):
    """Chart 3: total requests per year in each income quartile, one line per quartile."""
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    for q in config.QUARTILES:
        ax.plot(table.index, table[q] / 1000, marker="o", lw=2, color=config.QUARTILE_COLORS[q], label=q)
    ax.set_xticks(table.index)
    ax.set_ylim(0, table.max().max() / 1000 * 1.12)
    ax.set_xlabel("Year request was opened")
    ax.set_ylabel("Cleaned 311 requests (thousands)")
    ax.legend(title="Income quartile", frameon=False, bbox_to_anchor=(1.0, 1.0), loc="upper left")
    ax.set_title("Cleaned 311 requests per year by tract income quartile, 2022-2025", loc="left")
    save_figure(fig, "chart3_requests_by_year.png")

    totals = table.sum()
    first, last = table.index[0], table.index[-1]
    parts = ", ".join(f"{q} {totals[q]:,}" for q in config.QUARTILES)
    return (f"Cleaned requests {first}-{last} by income quartile: {parts}. Requests in the "
            f"lowest-income quartile went from {table.loc[first, config.QUARTILES[0]]:,} in {first} "
            f"to {table.loc[last, config.QUARTILES[0]]:,} in {last}.")
