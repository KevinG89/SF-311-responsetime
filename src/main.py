# Run the whole project from start to finish. main.py at the repo root calls main() below. From the repo folder:
#
#   python -m src.main                 everything (downloads skip files already there)
#   python -m src.main --start clean   start at cleaning (raw data already downloaded)
#   python -m src.main --start join    start at the spatial join (cleaned data already there)
#   python -m src.main --start charts  only make the charts (joined data already there)
#
# The NHGIS download needs an IPUMS API key: run  export IPUMS_API_KEY="..."  first,
# or type it when it asks.

import argparse

import pandas as pd

from src.analysis import compute_metrics
from src.data import load_data, process_data
from src.utils import config
from src.utils.helpers import make_folders
from src.visualization import plot_results

STEPS = ["download", "clean", "join", "charts"]


def make_charts():
    """The five charts, their tables and captions (visualizations/ and outputs/tables/).

    Fig 1: tract income and requests per 150 m square (.png + .html). Fig 2: median time to close by
    year and income group (.png + .html). Fig 3: requests by request type and closure kind (.png).
    Fig 4: one bubble per tract, sized by the median time to close (.png + .html).
    Fig 5: Q1 vs Q4 gap in median time to close in each request type x closure kind (.html).
    """
    import geopandas as gpd

    from src.visualization import interactive

    requests = load_data.load_requests_with_tracts()  # requests in a tract with an income group
    all_clean = load_data.load_requests_with_tracts(in_income_group=False)
    quartiles = pd.read_csv(config.LOGS / "income_quartiles.csv", index_col=0)
    tracts = gpd.read_parquet(config.SF_TRACTS)
    default = ("Street and Sidewalk Cleaning", "work_done")  # group shown in the .png files
    captions = {}

    # fig 1: map. Requests counted in 150 m squares (CP101 Lab 11 grid), except the groups in HIDE_POINTS
    # (a small square can point to where one person stays)
    points = pd.read_parquet(config.REQUESTS_WITH_TRACTS, columns=["request_type", "closure_kind", "GEOID", "lat", "lon"])
    points = points.loc[points["GEOID"].notna()]
    for request_type, kind in config.HIDE_POINTS:
        points = points.loc[~((points["request_type"] == request_type) & (points["closure_kind"] == kind))]
    points = gpd.GeoDataFrame(points[["request_type"]], geometry=gpd.points_from_xy(points["lon"], points["lat"]),
                              crs=4326)
    grid = compute_metrics.request_grid(points, tracts)
    type_grids = compute_metrics.request_grid_by_type(points, tracts)  # one grid per request type (map layers)
    grid.drop(columns="geometry").to_csv(config.TABLES / "fig1_requests_per_square.csv")
    captions["fig1_requests_income_map"] = plot_results.plot_request_map(tracts, grid, quartiles)
    interactive.make_request_map(tracts, grid, type_grids)

    # fig 2: median time to close by year and income group
    by_year = compute_metrics.trends_by_year(requests, quartiles["residents"])
    by_year.to_csv(config.TABLES / "fig2_median_time_by_year.csv", index=False)
    captions["fig2_median_time_by_year"] = plot_results.plot_median_time_by_year(by_year, *default)
    interactive.make_median_time_chart(by_year, default)

    # fig 3: the sample by request type and closure kind (all cleaned requests)
    by_type = compute_metrics.requests_by_type_and_kind(all_clean)
    by_type.to_csv(config.TABLES / "fig3_requests_by_type.csv")
    captions["fig3_requests_by_type"] = plot_results.plot_requests_by_type(by_type)

    # fig 4: one bubble per tract (median time to close), plus the Q1-Q4 medians of each group
    in_tract = all_clean.loc[all_clean["GEOID"].notna()]
    by_tract = compute_metrics.tract_medians(in_tract)
    by_income = compute_metrics.time_to_close_within_groups(requests)
    by_tract.to_csv(config.TABLES / "fig4_tract_median_time.csv", index=False)
    by_income.to_csv(config.TABLES / "fig4_median_time_by_income_group.csv")
    captions["fig4_median_time_bubble_map"] = plot_results.plot_bubble_map(
        tracts, by_tract, by_income, quartiles, *default)
    interactive.make_bubble_map(tracts, by_tract, by_income, default)

    # fig 5: Q1 vs Q4 gap in median time to close, in each request type x closure kind
    gaps = compute_metrics.q1_vs_q4(by_income)
    gaps.to_csv(config.TABLES / "fig5_q1_vs_q4.csv", index=False)
    interactive.make_gap_chart(gaps)
    n_q1 = (gaps["gap_pct"] >= config.GAP_BAND).sum()   # Q1 waits at least 10% longer
    n_q4 = (gaps["gap_pct"] <= -config.GAP_BAND).sum()  # Q4 waits at least 10% longer
    captions["fig5_q1_vs_q4_gap"] = (
        f"Q1 vs Q4 in {len(gaps)} request type x closure kind groups: Q1 (lowest income) waits at least "
        f"{config.GAP_BAND}% longer in {n_q1} groups, Q4 (highest income) in {n_q4}, and {len(gaps) - n_q1 - n_q4} "
        f"groups are less than {config.GAP_BAND}% apart.")

    text = "\n\n".join(f"**{name}**: {caption}" for name, caption in captions.items())
    (config.VISUALIZATIONS / "chart_captions.md").write_text(
        "# Chart captions\n\nTime to close = days from Opened to Closed; medians use closed requests. "
        "Income groups are quartiles of census tracts by median household income (Q1 lowest). "
        "Requests opened 2022-2025. Fig 1, 2 and 4 have a .png (slides, report) and an interactive .html; "
        "Fig 3 is a .png; Fig 5 is an interactive .html.\n\n" + text + "\n", encoding="utf-8")
    print(text)


def main():
    parser = argparse.ArgumentParser(description="SF 311 time to close by census tract income, 2022-2025")
    parser.add_argument("--start", choices=STEPS, default="download",
                        help="the step to start from (earlier steps' files must already exist)")
    args = parser.parse_args()
    todo = STEPS[STEPS.index(args.start):]
    make_folders()

    if "download" in todo:
        print("\n== 1. download ==")
        load_data.download_311()
        load_data.download_nhgis()
    if "clean" in todo:
        print("\n== 2. clean ==")
        process_data.clean_requests()
        process_data.clean_acs()
    if "join" in todo:
        print("\n== 3. spatial join and tract income ==")
        process_data.spatial_join()
    if "charts" in todo:
        print("\n== 4. charts ==")
        make_charts()


if __name__ == "__main__":
    pd.set_option("display.width", 120)
    main()
