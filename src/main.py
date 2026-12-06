# Run the whole project from start to finish. From the repo folder:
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
    """The map, chart tables, charts and captions (from requests_with_tracts / sf_tracts)."""
    requests = load_data.load_requests_with_tracts()  # requests in a tract with an income group
    all_clean = load_data.load_requests_with_tracts(in_income_group=False)
    print(f"{len(all_clean):,} cleaned requests, {len(requests):,} in a tract with an income group")
    captions = {}

    # map: cleaned requests per tract (a check of the spatial join)
    captions["requests_by_tract.png"] = plot_results.plot_request_map(load_data.load_sf_tracts())

    # chart 1: number of requests of each request type and closure kind (all cleaned requests)
    by_type = compute_metrics.requests_by_type_and_kind(all_clean)
    by_type.to_csv(config.TABLES / "chart1_requests_by_type.csv")
    captions["chart1_requests_by_type.png"] = plot_results.plot_requests_by_type(by_type)

    # chart 2 (main): time to close by income quartile, inside each request type x closure kind
    within = compute_metrics.time_to_close_within_groups(requests)
    within.to_csv(config.TABLES / "chart2_time_to_close_within_groups.csv")
    captions["chart2_time_to_close_within_groups.png"] = (
        plot_results.plot_time_to_close_within_groups(within))

    # chart 3: total requests per year in each income quartile (counts, not per resident)
    by_year = compute_metrics.requests_by_year(requests)
    by_year.to_csv(config.TABLES / "chart3_requests_by_year.csv")
    captions["chart3_requests_by_year.png"] = plot_results.plot_requests_by_year(by_year)

    # chart 4 (background): time to close by income quartile, all types together
    pooled = compute_metrics.time_to_close_all_requests(requests)
    pooled.to_csv(config.TABLES / "chart4_time_to_close_all_requests.csv")
    captions["chart4_time_to_close_all_requests.png"] = (
        plot_results.plot_time_to_close_all_requests(pooled))

    text = "\n\n".join(f"**{name}**: {caption}" for name, caption in captions.items())
    (config.VISUALIZATIONS / "chart_captions.md").write_text(
        "# Chart captions\n\nTime to close = days from Opened to Closed; medians use closed "
        "requests. Income quartiles are tract groups (Q1 lowest). Requests opened 2022-2025.\n\n"
        + text + "\n", encoding="utf-8")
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
