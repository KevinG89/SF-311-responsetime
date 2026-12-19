# Functions for the analysis: income quartiles and the tables behind the charts.
#
# Time to close = days from Opened (requested_datetime) to Closed (closed_date). Requests still
# open at the download have no closing time, so medians use closed requests and every table also
# shows the share still open. Time comparisons are always inside one request type and one
# closure kind.

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import box

from src.utils import config


def income_quartiles(acs, tract_ids):
    """Split tracts into four equal groups by median household income (Q1 lowest, Q4 highest).

    Uses only tracts that are in the boundary file, have at least MIN_POP residents and a
    reliable income estimate. Quartiles are ranks, so the 250,001 top code just lands in Q4.
    """
    usable = (acs["GEOID"].isin(tract_ids) & acs["income_reliable"]
              & (acs["pop"] >= config.MIN_POP))
    groups = acs.loc[usable, ["GEOID", "income", "pop"]].copy()
    groups["income_group"] = pd.qcut(groups["income"], 4, labels=config.QUARTILES)
    return groups


def time_summary(rows):
    """Requests, closed requests, median and mean days to close and share still open, for one group."""
    return pd.Series({
        "requests": len(rows),
        "closed": int((~rows["is_open"]).sum()),
        "median_days": rows["days_to_close"].median(),
        "mean_days": rows["days_to_close"].mean(),
        "pct_still_open": 100 * rows["is_open"].mean(),
    })


def requests_by_type_and_kind(requests):
    """Number of cleaned requests of each request type and closure kind (largest first)."""
    counts = requests.groupby(["request_type", "closure_kind"]).size().rename("requests")
    counts = counts.sort_values(ascending=False).to_frame()
    counts["pct"] = 100 * counts["requests"] / counts["requests"].sum()
    return counts


def time_to_close_within_groups(requests):
    """Main table: median days to close by income group inside each request type x closure kind.

    One row per request type, closure kind and income group. `enough` is False when fewer than
    MIN_CLOSED requests closed, so the median is not shown in the chart.
    """
    table = (requests.groupby(["request_type", "closure_kind", "income_group"], observed=False)
             .apply(time_summary, include_groups=False))
    table["requests"] = table["requests"].astype(int)
    table["closed"] = table["closed"].astype(int)
    table["enough"] = table["closed"] >= config.MIN_CLOSED
    return table


def tract_medians(requests):
    """Fig 4 table: median days to close in each tract, inside each request type x closure kind.

    One row per request type, closure kind and tract. Only tracts with at least MIN_CLOSED_TRACT
    closed requests of that group are kept (a median of a few requests is not reliable).
    """
    table = (requests.groupby(["request_type", "closure_kind", "GEOID"], observed=True)
             .apply(time_summary, include_groups=False).reset_index())
    table["requests"] = table["requests"].astype(int)
    table["closed"] = table["closed"].astype(int)
    return table.loc[table["closed"] >= config.MIN_CLOSED_TRACT]


def trends_by_year(requests, residents):
    """Fig 2 table: median days to close (and requests per 1,000 residents), by year and income group.

    One block of rows per request type x closure kind, plus "All types combined" (background).
    residents: residents of the tracts in each income group (Series indexed by income group).
    Requests are counted in the year they were opened; medians use closed requests.
    """
    all_types = requests.assign(request_type="All types combined", closure_kind="all")
    rows = pd.concat([requests, all_types], ignore_index=True)
    table = (rows.groupby(["request_type", "closure_kind", "year", "income_group"], observed=True)
             .apply(time_summary, include_groups=False).reset_index())
    table["requests"] = table["requests"].astype(int)
    table["closed"] = table["closed"].astype(int)
    table["residents"] = table["income_group"].map(residents).astype(int)
    table["requests_per_1000"] = 1000 * table["requests"] / table["residents"]
    return table


def request_grid(points, tracts):
    """Fig 1 table: number of requests in square cells of GRID_CELL meters (the CP101 Lab 11 grid).

    points: GeoDataFrame of request points; tracts: sf_tracts. Each cell also gets the tract and income
    group at its center, for the map tooltip. Only cells with at least one request are kept.
    """
    # a grid of squares covering the city, in a CRS in meters
    tracts_m = tracts.to_crs(config.CRS_M)
    cell = config.GRID_CELL
    minx, miny, maxx, maxy = tracts_m.total_bounds
    grid = gpd.GeoDataFrame(
        geometry=[box(x, y, x + cell, y + cell)
                  for x in np.arange(minx, maxx, cell) for y in np.arange(miny, maxy, cell)],
        crs=config.CRS_M)

    # count the requests in each square with a spatial join
    hits = gpd.sjoin(points.to_crs(config.CRS_M), grid, predicate="within")
    grid["requests"] = hits.groupby("index_right").size()
    grid = grid[grid["requests"] > 0].copy()
    grid["requests"] = grid["requests"].astype(int)

    # the tract at the center of each square
    centers = gpd.GeoDataFrame(geometry=grid.centroid, crs=config.CRS_M)
    names = gpd.sjoin(centers, tracts_m[["NAME", "income_group", "geometry"]], predicate="within", how="left")
    names = names[~names.index.duplicated()]  # a center on a tract edge can match two tracts
    grid["tract"] = names["NAME"].str.split(",").str[0]
    grid["income_group"] = names["income_group"].astype(object).fillna("No income group")
    return grid.to_crs(tracts.crs)


def request_grid_by_type(points, tracts):
    """Fig 1 layers: request_grid() for each request type, largest type first.

    points: GeoDataFrame of request points with a request_type column.
    """
    grids = {}
    for request_type in points["request_type"].value_counts().index:
        grids[request_type] = request_grid(points[points["request_type"] == request_type], tracts)
    return grids


def q1_vs_q4(income_table):
    """Fig 5 table: the Q1 and Q4 medians of each request type x closure kind, and the gap between them.

    income_table: time_to_close_within_groups(). gap_pct = how much longer the slower group waits, in %:
    positive when Q1 (lowest income) waits longer, negative when Q4 (highest income) waits longer.
    Only groups where both Q1 and Q4 have at least MIN_CLOSED closed requests are kept.
    """
    q1, q4 = config.QUARTILES[0], config.QUARTILES[3]
    medians = income_table["median_days"].unstack("income_group")
    closed = income_table["closed"].unstack("income_group")
    still_open = income_table["pct_still_open"].unstack("income_group")
    table = pd.DataFrame({
        "q1_days": medians[q1], "q4_days": medians[q4],
        "q1_closed": closed[q1], "q4_closed": closed[q4],
        "q1_pct_open": still_open[q1], "q4_pct_open": still_open[q4],
    })
    table = table[(table["q1_closed"] >= config.MIN_CLOSED) & (table["q4_closed"] >= config.MIN_CLOSED)].copy()

    slower = table[["q1_days", "q4_days"]].max(axis=1)
    faster = table[["q1_days", "q4_days"]].min(axis=1)
    table["gap_pct"] = 100 * (slower / faster - 1)
    table.loc[table["q4_days"] > table["q1_days"], "gap_pct"] *= -1  # Q4 waits longer: a negative gap
    return table.sort_values("gap_pct").reset_index()
