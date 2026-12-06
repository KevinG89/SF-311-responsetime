# Functions for the analysis: income quartiles and time to close by income group.
#
# Time to close = days from Opened (requested_datetime) to Closed (closed_date). Requests still
# open at the download have no closing time, so medians use closed requests and every table also
# shows the share still open. The main comparison is always inside one request type and one
# closure kind; the all-requests table is only background.

import pandas as pd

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
    """Requests, closed requests, median days to close and share still open, for one group."""
    return pd.Series({
        "requests": len(rows),
        "closed": int((~rows["is_open"]).sum()),
        "median_days": rows["days_to_close"].median(),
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


def time_to_close_all_requests(requests):
    """Background only: median days to close by income group, all request types together."""
    table = requests.groupby("income_group", observed=False).apply(time_summary, include_groups=False)
    table["requests"] = table["requests"].astype(int)
    table["closed"] = table["closed"].astype(int)
    return table.reindex(config.QUARTILES)


def requests_by_year(requests):
    """Total number of requests in each income quartile, for every year (not per resident).

    Rows: years. Columns: the four income quartiles.
    """
    table = pd.crosstab(requests["year"], requests["income_group"])
    return table[config.QUARTILES]
