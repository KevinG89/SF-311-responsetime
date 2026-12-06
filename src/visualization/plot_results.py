# Static charts (matplotlib, geopandas .plot) for the report and slides. Each function saves a .png to
# visualizations/ and returns a one-sentence caption. The interactive versions are in interactive.py.
#
# Design rules from CP101 W9 (data visualization, color, maps), used in every chart:
#   - the title says the takeaway; a smaller line under it says the measure, the unit and the sample
#   - the income groups always use the same four colors (QUARTILE_COLORS, Q1 orange to Q4 dark blue)
#   - a chart with one series (Fig 1 grid, Fig 3 bars, Fig 4 bubbles) uses one color
#   - lines are labeled at their end instead of a far-away legend
#   - maps have a legend, a data source, a scale bar and a north arrow
# Time to close = days from Opened to Closed; medians use closed requests only.

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import colormaps
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from src.utils import config
from src.utils.helpers import save_figure

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

SHORT_Q = {q: q.split()[0] for q in config.QUARTILES}  # "Q1 (lowest)" -> "Q1"
BUBBLE_COLOR = "#222222"  # Fig 4 bubbles: one series, one color
# Fig 1 grid: four grays, light to dark, saved as a named colormap so .plot() and .explore() can both use it
colormaps.register(ListedColormap(config.GRID_COLORS, name="grid_grays"), force=True)


def group_label(request_type, kind):
    """'Graffiti — Owner notified'."""
    if kind == "all":
        return request_type
    return f"{request_type} — {config.CLOSURE_KINDS[kind]}"


def format_time(days):
    """1.5 -> '1.5 days'; 0.25 -> '6.0 hours'."""
    if days < 2:
        return f"{days * 24:.1f} hours"
    return f"{days:.1f} days"


def add_title(ax, title, subtitle):
    """Takeaway title in bold, with the measure and sample in a smaller line under it."""
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", pad=28)
    ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=9, color="#555555", va="bottom")


def tract_colors(tracts):
    """Each tract's income group color (gray = no income group)."""
    return tracts["income_group"].astype(object).map(config.QUARTILE_COLORS).fillna(config.NO_GROUP_COLOR)


def income_legend(quartiles):
    """Legend patches: the four income groups with their income ranges, and no-group tracts."""
    handles = [Patch(color=config.QUARTILE_COLORS[q], alpha=0.6,
                     label=f"{q}: \\${quartiles.loc[q, 'min_income']:,.0f}–\\${quartiles.loc[q, 'max_income']:,.0f}")
               for q in config.QUARTILES]
    handles.append(Patch(color=config.NO_GROUP_COLOR, alpha=0.6,
                         label="No income group (unreliable income or < 500 residents)"))
    return handles


def map_frame(ax):
    """Zoom to San Francisco (without the Farallon Islands), hide the axes, add a 1-mile scale bar and a
    north arrow. The map is in feet (EPSG:2227)."""
    ax.set_xlim(5_977_300, 6_026_000)  # lon -122.52 to -122.355
    ax.set_ylim(2_085_500, 2_131_800)  # lat 37.705 to 37.835
    ax.set_axis_off()
    ax.plot([6_017_000, 6_022_280], [2_088_000, 2_088_000], color="black", lw=2)  # 5,280 ft
    ax.text(6_019_640, 2_088_600, "1 mile", ha="center", fontsize=8)
    ax.annotate("N", xy=(6_019_640, 2_094_500), xytext=(6_019_640, 2_091_200), ha="center",
                fontsize=10, fontweight="bold", arrowprops=dict(arrowstyle="-|>", color="black"))


# ---------- Fig 1: map of requests and tract income ----------

def plot_request_map(tracts, grid, quartiles):
    """Fig 1: tracts colored by income group, with the number of requests in each 150 m square on top.

    grid: compute_metrics.request_grid(). Squares with GRID_MIN requests or fewer are not drawn, so the busy
    places stand out; the others are in three classes of gray (config.GRID_BINS), darker = more requests.
    """
    fig, ax = plt.subplots(figsize=(11, 7.6))
    fig.subplots_adjust(left=0.02, right=0.66, bottom=0.04, top=0.9)
    tracts.plot(ax=ax, color=tract_colors(tracts), alpha=0.6, edgecolor="white", linewidth=0.4)
    busy = grid[grid["requests"] > config.GRID_MIN].to_crs(config.CRS)
    busy.plot(ax=ax, column="requests", scheme="UserDefined",
              classification_kwds={"bins": config.GRID_BINS + [busy["requests"].max()]},
              cmap="grid_grays", alpha=0.6, legend=True,
              legend_kwds={"title": "Requests per 150 m square\n(300 or fewer: not drawn)", "labels": config.GRID_LABELS, "loc": "lower left",
                           "bbox_to_anchor": (1.0, 0.1), "frameon": False, "fontsize": 8, "title_fontsize": 8,
                           "alignment": "left"})
    ax.add_artist(ax.get_legend())  # keep this legend when the income legend is added below
    map_frame(ax)
    ax.legend(handles=income_legend(quartiles), title="Tract median household income (ACS 2020–2024)",
              loc="upper left", bbox_to_anchor=(1.0, 0.98), frameon=False, fontsize=8, title_fontsize=8,
              alignment="left")
    n = grid["requests"].sum()
    add_title(ax, "Where City-handled 311 requests were filed, 2022–2025",
              f"Tract color = income group; darker squares = more requests ({n:,} requests in 150 m squares; "
              f"Encampments outreach visits left out)")
    save_figure(fig, "fig1_requests_income_map.png")
    return (f"Census tracts colored by median household income group, with the {n:,} cleaned requests "
            f"(2022-2025) counted in 150 m squares (darker = more requests). Gray tracts have no income group.")


# ---------- Fig 2: median time to close by year ----------

def plot_median_time_by_year(table, request_type, kind):
    """Fig 2: median time to close by year and income group, for one request type x closure kind.

    Shown in hours when every median is under 2 days (otherwise the lines sit near zero).
    """
    rows = table[(table["request_type"] == request_type) & (table["closure_kind"] == kind)]
    median = rows.pivot(index="year", columns="income_group", values="median_days")[config.QUARTILES]
    factor, unit, short = (24, "hours", "h") if median.max().max() < 2 else (1, "days", "d")
    data = median * factor

    fig, ax = plt.subplots(figsize=(8, 4.8))
    fig.subplots_adjust(top=0.8)
    data.plot(ax=ax, marker="o", lw=2.2, legend=False, color=[config.QUARTILE_COLORS[q] for q in config.QUARTILES])
    # label each line at its last point instead of a legend (CP101 W9 S1); move labels apart if they touch
    gap = (data.max().max() - data.min().min()) * 0.07
    previous = -np.inf
    for q, value in data.iloc[-1].sort_values().items():
        y = max(value, previous + gap)
        previous = y
        ax.text(data.index[-1] + 0.12, y, f"{SHORT_Q[q]}  {value:.1f} {short}", va="center", fontsize=8.5,
                color="#8c7a63" if q == config.QUARTILES[1] else config.QUARTILE_COLORS[q])  # darker Q2 to read
    ax.set_xlim(data.index[0] - 0.15, data.index[-1] + 0.6)
    ax.set_ylim(0, data.max().max() * 1.15)
    ax.set_xticks(data.index)
    ax.grid(axis="y", color="#eeeeee")
    ax.set_xlabel("Year the request was opened")
    ax.set_ylabel(f"Median time to close ({unit})")

    first, last = data.index[0], data.index[-1]
    q1, q4 = config.QUARTILES[0], config.QUARTILES[3]
    title = f"Every income group got faster from {first} to {last}" if (median.loc[last] < median.loc[first]).all() \
        else f"Median time to close by tract income, {first}–{last}"
    diff = data.loc[last, q1] - data.loc[last, q4]
    if abs(diff) >= 0.05:
        title += f"; Q1 is {abs(diff):.1f} {unit} {'slower' if diff > 0 else 'faster'} than Q4 in {last}"
    fig.text(0.125, 0.95, title, fontsize=11.5, fontweight="bold")
    fig.text(0.125, 0.885, f"{group_label(request_type, kind)}: median time to close by tract income group "
             f"(closed requests; up to {rows['pct_still_open'].max():.1f}% still open).", fontsize=9, color="#555555")
    save_figure(fig, "fig2_median_time_by_year.png")
    return (f"{group_label(request_type, kind)}: the median time to close was {data.loc[last, q1]:.1f} {unit} "
            f"in Q1 and {data.loc[last, q4]:.1f} {unit} in Q4 in {last} ({first}: {data.loc[first, q1]:.1f} "
            f"and {data.loc[first, q4]:.1f}). The interactive .html has every group.")


# ---------- Fig 3: requests by request type and closure kind ----------

def plot_requests_by_type(table):
    """Fig 3: count and share of cleaned requests by request type and closure kind (one series, one color)."""
    table = table.sort_values("requests")  # largest bar on top
    table.index = [group_label(t, k) for t, k in table.index]
    fig, ax = plt.subplots(figsize=(9, 7))
    (table["requests"] / 1000).plot(kind="barh", ax=ax, color=config.BAR_COLOR, width=0.8)
    ax.bar_label(ax.containers[0], labels=[f"{n:,} ({p:.1f}%)" for n, p in zip(table["requests"], table["pct"])],
                 padding=3, fontsize=8)
    ax.set_xlim(0, table["requests"].max() / 1000 * 1.3)
    ax.set_xlabel("Cleaned 311 requests, 2022–2025 (thousands)")
    top2 = table["pct"].iloc[-2:].sum()
    add_title(ax, f"Two groups make up {top2:.0f}% of the cleaned requests",
              "Cleaned 311 requests by request type and closure kind, San Francisco, opened 2022–2025")
    save_figure(fig, "fig3_requests_by_type.png", source="Source: DataSF 311 Cases (opened 2022-2025, cleaned).")
    return (f"{table.index[-1]} ({table['pct'].iloc[-1]:.0f}%) and {table.index[-2]} ({table['pct'].iloc[-2]:.0f}%) "
            f"make up {top2:.0f}% of the {table['requests'].sum():,} cleaned requests.")


# ---------- Fig 4: one bubble per tract, size = median time to close ----------

def bubble_points(tracts, tract_table, request_type, kind):
    """The Fig 4 bubbles of one group: a point inside each tract, with its median time to close and a
    bubble size from 0 (fastest tracts, at or below the 5th percentile) to 1 (slowest, 95th percentile)."""
    rows = tract_table[(tract_table["request_type"] == request_type) & (tract_table["closure_kind"] == kind)]
    points = tracts[["GEOID", "NAME", "income_group", "geometry"]].merge(rows, on="GEOID")
    points["geometry"] = points.representative_point()
    low, high = points["median_days"].quantile([0.05, 0.95])
    points["size"] = ((points["median_days"] - low) / (high - low)).clip(0, 1)
    return points, low, high


def plot_bubble_map(tracts, tract_table, income_table, quartiles, request_type, kind):
    """Fig 4: tracts colored by income group; one bubble per tract whose area grows with the tract's
    median time to close, for one request type x closure kind.

    tract_table: compute_metrics.tract_medians(); income_table: time_to_close_within_groups().
    """
    points, low, high = bubble_points(tracts, tract_table, request_type, kind)
    fig, ax = plt.subplots(figsize=(11, 7.6))
    fig.subplots_adjust(left=0.02, right=0.66, bottom=0.04, top=0.88)
    tracts.plot(ax=ax, color=tract_colors(tracts), alpha=0.7, edgecolor="white", linewidth=0.4)
    points.plot(ax=ax, markersize=10 + 170 * points["size"], color=BUBBLE_COLOR, alpha=0.8,
                edgecolor="white", linewidth=0.5)
    map_frame(ax)

    # legend: income colors, then three reference bubbles
    handles = income_legend(quartiles)
    for share, m in [(0, low), (0.5, (low + high) / 2), (1, high)]:
        sign = "≤ " if share == 0 else "≥ " if share == 1 else ""
        handles.append(plt.scatter([], [], s=10 + 170 * share, color=BUBBLE_COLOR, alpha=0.8, edgecolor="white",
                                   label=f"Tract median {sign}{format_time(m)}"))
    ax.legend(handles=handles, title="Tract median household income (ACS 2020–2024)\nand bubble size",
              loc="upper left", bbox_to_anchor=(1.0, 0.98), frameon=False, fontsize=8, title_fontsize=8,
              alignment="left", labelspacing=1.1)

    medians = income_table.loc[(request_type, kind), "median_days"]
    by_group = " · ".join(f"{SHORT_Q[q]} {format_time(medians[q])}" for q in config.QUARTILES)
    add_title(ax, f"{group_label(request_type, kind)}: median {format_time(medians[config.QUARTILES[0]])} in Q1 "
                  f"tracts, {format_time(medians[config.QUARTILES[3]])} in Q4 tracts",
              f"One bubble per tract (at least {config.MIN_CLOSED_TRACT} closed requests); bigger = slower. "
              f"Median by income group: {by_group}")
    save_figure(fig, "fig4_median_time_bubble_map.png")
    return (f"{group_label(request_type, kind)}: one bubble for each of {len(points)} tracts, sized by the tract's "
            f"median time to close. Median by income group: {by_group}. The interactive .html has every group.")
