# Functions that clean and prepare the data.
#   clean_requests()  clean the 311 requests opened 2022-2025, write the row counts to logs/
#   clean_acs()       clean the ACS income and population table
#   spatial_join()    put every cleaned request in its census tract (gpd.sjoin) and add tract income
#
# The rules are written once, here and in data/reference/. The notebooks call these functions.

import geopandas as gpd
import numpy as np
import pandas as pd

from src.analysis import compute_metrics
from src.data import load_data
from src.utils import config

# subtypes and queues used by the rules (regular expressions)
LITTER_REPAIR = r"garbage_can_repair|abandoned_toter|tipped_over|door_lock|liner_issue|debris_box|sensor_repair"
NON_CITY_SUBTYPES = r"Mail_box|ATT_Property"
PRIVATE_GRAFFITI = r"Building_commercial|Building_residential|Building_other|Sidewalk_in_front_of_property"

# our cleaning rules, in the order we apply them; a removed request counts under the first rule it breaks
RULES = {
    "outside_study_period": "Opened before 2022 (the raw download starts in 2020)",
    "repeated_id": "The same service_request_id appears again in 2022-2025 (first copy kept)",
    "test_record": "Test records (source = 'Test')",
    "type_out_of_scope": "Request type we do not study (request_type_scope.csv)",
    "subtype_out_of_scope": "Litter Receptacles that are not repairs; Sewer cases in Water or Hydrant queues",
    "non_city_handler": "Handled by a non-City organization (AT&T, PG&E, CBD, USPS)",
    "duplicate_or_routing_queue": "Duplicate Case Hold, 311 Supervisor, AI Routing or Hold queue",
    "closed_duplicate": "Closure note says: duplicate (status_rules.csv)",
    "closed_transferred": "Closure note says: transferred, unless the area was cleaned first (status_rules.csv)",
    "closed_administrative": "Closure note says: administrative or closed automatically (status_rules.csv)",
    "closed_not_actionable": "Closure note says: invalid, not enough information or cancelled (status_rules.csv)",
    "bad_dates": "Closed before it was opened, after the download, or 'Closed' with no date",
    "missing_location": "No coordinates, or the (0, 0) placeholder",
    "outside_san_francisco": "Coordinates outside the San Francisco bounding box",
}

# the fields each rule looks at (for the log)
RULE_FIELDS = {
    "outside_study_period": "requested_datetime",
    "repeated_id": "service_request_id",
    "test_record": "source",
    "type_out_of_scope": "service_name, service_subtype -> request_type",
    "subtype_out_of_scope": "service_subtype, agency_responsible",
    "non_city_handler": "agency_responsible, service_subtype",
    "duplicate_or_routing_queue": "agency_responsible",
    "closed_duplicate": "status_notes",
    "closed_transferred": "status_notes",
    "closed_administrative": "status_notes",
    "closed_not_actionable": "status_notes",
    "bad_dates": "requested_datetime, closed_date, status_description",
    "missing_location": "lat, long",
    "outside_san_francisco": "lat, long",
}

# columns saved for kept requests (the raw fields are kept as they are, e.g. source)
OUTPUT_COLUMNS = [
    "service_request_id", "request_type", "closure_kind", "handler_group", "opened", "closed",
    "year", "is_open", "days_to_close", "days_open_at_snapshot", "closed_in_later_year",
    "closed_date_only", "closed_under_1min", "closed_over_365d", "lat", "lon",
    "service_name", "service_subtype", "service_details", "source", "agency_responsible",
    "status_description", "status_notes", "supervisor_district", "analysis_neighborhood",
]
# columns saved for removed requests
REMOVED_COLUMNS = [
    "service_request_id", "year", "opened", "request_type", "service_name", "service_subtype",
    "agency_responsible", "handler_group", "status_notes", "closure_note_category", "removed_reason",
]

# codes the Census writes instead of a number when there is no estimate
ANNOTATION_CODES = {
    -666666666: "estimate could not be computed (too few sample observations)",
    -999999999: "not displayed (too few sample cases)",
    -888888888: "not applicable or not available",
    -555555555: "estimate is controlled (no margin of error)",
    -333333333: "median is in an open-ended interval (no margin of error)",
    -222222222: "margin of error could not be computed",
}


# ---------- 311 requests ----------

def prepare_year(df, category_map, status_rules, snapshot):
    """Fix the column types and add our columns to one year of raw requests. Removes no rows."""
    # rows with a subtype match on name + subtype, rows with "*" match any subtype of that name
    by_subtype = category_map.loc[category_map["service_subtype"] != "*",
                                  ["service_name", "service_subtype", "request_type"]]
    by_name = category_map.loc[category_map["service_subtype"] == "*",
                               ["service_name", "request_type"]]
    by_name = by_name.rename(columns={"request_type": "type_by_name"})

    # 1. fix the column types
    for col in ["service_name", "service_subtype", "service_details", "source",
                "status_notes", "status_description", "agency_responsible"]:
        df[col] = df[col].str.strip()

    df["opened"] = pd.to_datetime(df["requested_datetime"], format="ISO8601", errors="coerce")
    df["closed"] = pd.to_datetime(df["closed_date"], format="ISO8601", errors="coerce")
    # errors="coerce" turns a date it cannot read into NaT, so check that none failed
    assert df["opened"].notna().all()
    parse_failed = df["closed_date"].notna() & df["closed"].isna()
    assert parse_failed.sum() == 0

    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["long"], errors="coerce")
    # (0, 0) is a placeholder for "no location" and isna() does not catch it
    no_location = (df["lat"] == 0) | (df["lon"] == 0)
    df.loc[no_location, "lat"] = np.nan
    df.loc[no_location, "lon"] = np.nan

    # 2. time to close = days from Opened (requested_datetime) to Closed (closed_date)
    df["year"] = df["opened"].dt.year
    df["is_open"] = df["closed"].isna()
    df["days_to_close"] = (df["closed"] - df["opened"]).dt.total_seconds() / 86400
    df["days_open_at_snapshot"] = (snapshot - df["opened"]).dt.total_seconds() / 86400
    df.loc[~df["is_open"], "days_open_at_snapshot"] = np.nan
    df["closed_in_later_year"] = df["closed"].dt.year > df["year"]
    # flags (kept, not removed): the closing time may be less exact
    df["closed_date_only"] = df["closed"] == df["closed"].dt.normalize()
    df["closed_under_1min"] = df["days_to_close"] < 1 / (24 * 60)
    df["closed_over_365d"] = df["days_to_close"] > 365

    # 3. request type from category_map.csv (joins the old and new names of the June 2024 rename)
    n = len(df)
    df = df.merge(by_subtype, on=["service_name", "service_subtype"], how="left",
                  validate="many_to_one")
    df = df.merge(by_name, on="service_name", how="left", validate="many_to_one")
    assert len(df) == n
    df["request_type"] = df["request_type"].fillna(df["type_by_name"])
    assert df["request_type"].notna().all(), "a category is missing from category_map.csv"

    # 4. label the closure notes with status_rules.csv (the first rule that matches wins)
    notes = df["status_notes"].fillna("").str.lower().str.replace("_", " ", regex=False)
    notes = notes.str.split().str.join(" ")  # split and rejoin, so repeated spaces become one
    df["closure_note_category"] = None
    for reason, pattern, unless in zip(status_rules["reason"], status_rules["pattern"],
                                       status_rules["unless"]):
        match = df["closure_note_category"].isna() & notes.str.contains(pattern)
        if pd.notna(unless):
            match = match & ~notes.str.contains(unless)
        df.loc[match, "closure_note_category"] = reason

    # 5. who handled it, and what a closed case means
    df["handler_group"] = handler_group(df)
    df["closure_kind"] = closure_kind(df)
    return df


def handler_group(df):
    """Who handled the request, from the queue in agency_responsible.

    city_department, city_contractor (Recology, Clear Channel), non_city, or routing (a queue
    that only holds or passes on the case). agency_responsible is the queue that had the case
    last; 311 itself is where every request comes in, so it is not a handler here.
    """
    agency = df["agency_responsible"].fillna("")
    group = pd.Series("city_department", index=df.index)
    group[agency.str.contains(config.CONTRACTOR_QUEUES, case=False)] = "city_contractor"
    group[agency.str.contains(config.ROUTING_QUEUES, case=False)] = "routing"
    # a non-City queue counts as non-City even if it is also a Hold queue
    non_city = (agency.str.contains(config.NON_CITY_QUEUES, case=False)
                | ((df["request_type"] == "Graffiti")
                   & df["service_subtype"].fillna("").str.contains(NON_CITY_SUBTYPES)))
    group[non_city] = "non_city"
    return group


def closure_kind(df):
    """What a closed case means: work_done, enforcement_visit, owner_notice or scheduled."""
    t = df["request_type"]
    sub = df["service_subtype"].fillna("")
    agency = df["agency_responsible"].fillna("")
    kind = pd.Series("work_done", index=df.index)
    enforcement = (t.isin(["Parking Enforcement", "Abandoned Vehicle"])
                   | ((t == "Encampments") & agency.str.contains("Individual", case=False))
                   | ((t == "Rec and Park") & sub.str.contains("patrol", case=False))
                   | ((t == "Blocked Street or Sidewalk")
                      & agency.str.contains("Access/Mobility", regex=False)))
    notice = ((t == "Sidewalk and Curb")
              | ((t == "Graffiti") & ((df["service_name"] == "Graffiti Private")
                                      | sub.str.contains(PRIVATE_GRAFFITI))))
    kind[enforcement] = "enforcement_visit"
    kind[notice] = "owner_notice"
    kind[t == "Tree Maintenance"] = "scheduled"
    return kind


def find_removed_reason(df, keep_types, repeated, snapshot):
    """Label each request with the first rule it breaks (kept requests stay empty)."""
    t = df["request_type"]
    sub = df["service_subtype"].fillna("")
    agency = df["agency_responsible"].fillna("")
    note = df["closure_note_category"]
    bad_dates = ((df["closed"] < df["opened"]) | (df["closed"] > snapshot)
                 | ((df["status_description"] == "Closed") & df["closed"].isna()))
    inside_sf = (df["lat"].between(config.MIN_LAT, config.MAX_LAT)
                 & df["lon"].between(config.MIN_LON, config.MAX_LON))
    breaks = {
        "outside_study_period": ~df["year"].isin(config.YEARS),
        "repeated_id": repeated,
        "test_record": df["source"] == "Test",
        "type_out_of_scope": ~t.isin(keep_types),
        "subtype_out_of_scope": (((t == "Litter Receptacles")
                                  & ~sub.str.contains(LITTER_REPAIR, case=False))
                                 | ((t == "Sewer") & agency.str.contains("Water|Hydrant", case=False))),
        "non_city_handler": df["handler_group"] == "non_city",
        "duplicate_or_routing_queue": df["handler_group"] == "routing",
        "closed_duplicate": note == "duplicate",
        "closed_transferred": note == "transferred",
        "closed_administrative": note == "administrative",
        "closed_not_actionable": note == "not_actionable",
        "bad_dates": bad_dates,
        "missing_location": df["lat"].isna() | df["lon"].isna(),
        "outside_san_francisco": ~inside_sf,
    }
    df["removed_reason"] = None
    for rule in RULES:
        df.loc[df["removed_reason"].isna() & breaks[rule], "removed_reason"] = rule
    return df


def removal_table(rows, column):
    """How many rows each rule removed, for every value of column (year or request type)."""
    table = pd.crosstab(rows[column], rows["removed_reason"].fillna("kept"))
    table = table.reindex(columns=list(RULES) + ["kept"], fill_value=0)
    table["raw"] = table.sum(axis=1)
    table["pct_kept"] = (100 * table["kept"] / table["raw"]).round(1)
    return table[["raw"] + list(RULES) + ["kept", "pct_kept"]]


def clean_requests():
    """Clean the requests opened 2022-2025; save the kept and removed rows and the row counts.

    The raw files of 2020-2021 stay in data/raw/; their rows are only counted (outside_study_period).
    """
    category_map, status_rules = load_data.load_reference()
    type_scope = load_data.load_type_scope()
    keep_types = type_scope.loc[type_scope["keep"], "request_type"].tolist()
    snapshot = load_data.load_download_time()

    # rows opened before the study period: count them, no need to clean them
    n_before = sum(len(pd.read_parquet(config.SF311_RAW / str(year), columns=["service_request_id"]))
                   for year in config.DOWNLOAD_YEARS if year < config.YEARS[0])

    # repeated ids over the four study years: read only the id column of each year
    ids = [pd.read_parquet(config.SF311_RAW / str(year), columns=["service_request_id"])
           for year in config.YEARS]
    sizes = [len(part) for part in ids]
    repeated_all = pd.concat(ids, ignore_index=True)["service_request_id"].duplicated()

    # one year at a time, to save memory
    clean_parts, removed_parts, count_parts = [], [], []
    start = 0
    for year, size in zip(config.YEARS, sizes):
        df = load_data.load_raw_311(year)
        assert len(df) == size
        repeated = repeated_all.iloc[start:start + size].to_numpy()
        start += size
        df = prepare_year(df, category_map, status_rules, snapshot)
        df = find_removed_reason(df, keep_types, repeated, snapshot)
        kept = df["removed_reason"].isna()
        clean_parts.append(df.loc[kept, OUTPUT_COLUMNS])
        removed_parts.append(df.loc[~kept, REMOVED_COLUMNS])
        count_parts.append(df[["year", "request_type", "removed_reason"]])
        print(year, ":", f"{len(df):,}", "raw ->", f"{kept.sum():,}", "clean")

    clean = pd.concat(clean_parts, ignore_index=True)
    removed = pd.concat(removed_parts, ignore_index=True)
    counts = pd.concat(count_parts, ignore_index=True)
    n_study = len(counts)
    n_raw = n_before + n_study

    assert len(clean) + len(removed) == n_study
    assert clean["service_request_id"].is_unique
    assert clean["year"].isin(config.YEARS).all()
    assert set(clean["request_type"]) <= set(keep_types)
    assert set(clean["handler_group"]) <= {"city_department", "city_contractor"}
    assert set(clean["closure_kind"]) <= set(config.CLOSURE_KINDS)
    assert (clean["days_to_close"].dropna() >= 0).all()
    assert (clean["is_open"] == clean["closed"].isna()).all()
    assert clean["lat"].between(config.MIN_LAT, config.MAX_LAT).all()
    assert clean["lon"].between(config.MIN_LON, config.MAX_LON).all()

    clean.to_parquet(config.REQUESTS_CLEAN, index=False)
    removed.to_parquet(config.REQUESTS_REMOVED, index=False)

    # how many rows each rule removed, and how many are left after it
    removed_by_rule = counts["removed_reason"].value_counts()
    removed_by_rule["outside_study_period"] = n_before
    log = pd.DataFrame({
        "step": range(len(RULES) + 1),
        "rule": ["raw_rows"] + list(RULES),
        "description": ["Requests in the raw download (opened 2020-2025)"] + list(RULES.values()),
        "fields": [""] + [RULE_FIELDS[r] for r in RULES],
    })
    log["removed"] = log["rule"].map(removed_by_rule).fillna(0).astype(int)
    log["remaining"] = n_raw - log["removed"].cumsum()
    log["pct_of_raw_removed"] = (100 * log["removed"] / n_raw).round(2)
    assert log["remaining"].iloc[-1] == len(clean)
    log.to_csv(config.LOGS / "cleaning_log.csv", index=False)
    print(log[["rule", "removed", "remaining"]].to_string(index=False))

    # the same counts by year and request type (study years only)
    counts.loc[~counts["request_type"].isin(keep_types), "request_type"] = "(types we do not study)"
    removal_table(counts, "year").to_csv(config.LOGS / "cleaning_log_by_year.csv")
    removal_table(counts, "request_type").sort_values("raw", ascending=False).to_csv(
        config.LOGS / "cleaning_log_by_type.csv")

    # the kept requests by request type x closure kind
    sample_table(clean).to_csv(config.LOGS / "sample_by_type_and_closure_kind.csv")

    # open requests, requests closed in a later year, and less exact closing times
    time_log = pd.DataFrame({
        "check": ["analysis_cutoff_download_time", "kept_requests", "still_open_at_cutoff",
                  "closed_in_a_later_year", "closed_at_exact_midnight", "closed_in_under_1_minute",
                  "closed_after_more_than_365_days"],
        "value": [str(snapshot), len(clean), int(clean["is_open"].sum()),
                  int(clean["closed_in_later_year"].sum()), int(clean["closed_date_only"].sum()),
                  int(clean["closed_under_1min"].sum()), int(clean["closed_over_365d"].sum())],
    })
    time_log.to_csv(config.LOGS / "time_to_close_log.csv", index=False)
    print(time_log.to_string(index=False))
    return clean


def sample_table(clean):
    """Kept requests by request type and closure kind: counts, still open, median days to close."""
    by = clean.groupby(["request_type", "closure_kind"])
    table = pd.DataFrame({
        "requests": by.size(),
        "still_open": by["is_open"].sum(),
        "closed_in_later_year": by["closed_in_later_year"].sum(),
        "median_days_to_close": by["days_to_close"].median().round(3),
    })
    table["pct_still_open"] = (100 * table["still_open"] / table["requests"]).round(2)
    return table.sort_values("requests", ascending=False)


# ---------- ACS tracts ----------

def clean_acs():
    """Clean the ACS table: San Francisco tracts, codes -> NaN, top code and reliability flags."""
    raw = load_data.load_raw_acs()
    sf = raw.loc[(raw["STATEA"] == "06") & (raw["COUNTYA"] == "075")]
    log = {"tracts_in_file": len(raw), "tracts_in_county_06075": len(sf)}

    tracts = pd.DataFrame({"GEOID": sf["TL_GEO_ID"], "GISJOIN": sf["GISJOIN"],
                           "TRACTA": sf["TRACTA"], "NAME": sf["NAME_E"]})
    for name, code in config.NHGIS_COLUMNS.items():
        tracts[name] = pd.to_numeric(sf[code], errors="coerce")
        assert tracts[name].notna().sum() == sf[code].notna().sum()

    tracts["income_topcoded"] = tracts["income"] == config.TOP_CODE
    tracts["income_note"] = tracts["income"].map(ANNOTATION_CODES)
    tracts["income_note"] = tracts["income_note"].fillna(
        tracts["income_moe"].map(ANNOTATION_CODES))
    tracts.loc[tracts["income_topcoded"], "income_note"] = "top-coded: 250,000+ (no margin of error)"

    # codes become NaN: not 0 (that would make up an income) and we keep the row
    for col in ["pop", "pop_moe", "income", "income_moe"]:
        log[col + "_annotation_codes_to_nan"] = tracts[col].isin(ANNOTATION_CODES.keys()).sum()
        tracts[col] = tracts[col].replace(list(ANNOTATION_CODES.keys()), np.nan)

    tracts["zero_population"] = tracts["pop"] == 0
    tracts["income_cv"] = tracts["income_moe"] / 1.645 / tracts["income"]
    # top-coded tracts have no margin of error, but they are clearly high income
    tracts["income_reliable"] = tracts["income"].notna() & (
        (tracts["income_cv"] <= config.MAX_CV) | tracts["income_topcoded"])

    log["zero_population_tracts"] = tracts["zero_population"].sum()
    log["income_missing"] = tracts["income"].isna().sum()
    log["income_topcoded_250001"] = tracts["income_topcoded"].sum()
    log["income_cv_above_0.30"] = (tracts["income_cv"] > config.MAX_CV).sum()
    log["income_reliable_tracts"] = tracts["income_reliable"].sum()

    assert tracts["GEOID"].is_unique and tracts["GISJOIN"].is_unique
    assert tracts["GEOID"].str.startswith("06075").all()
    assert tracts["income"].dropna().between(0, config.TOP_CODE).all()

    tracts.to_parquet(config.ACS_TRACTS, index=False)
    log = pd.DataFrame({"check": list(log.keys()), "count": list(log.values())})
    log.to_csv(config.LOGS / "acs_cleaning_log.csv", index=False)
    print(log)
    print(len(tracts), "tracts saved")
    return tracts


# ---------- spatial join: requests -> tracts ----------

def assign_tracts(requests, tracts):
    """Give each request the GEOID of the tract it falls in (gpd.sjoin).

    Points on a shared boundary or in overlapping tracts stay unassigned instead of
    being counted twice.
    """
    required = {"service_request_id", "lat", "lon"}
    if not required.issubset(requests.columns):
        raise ValueError(f"Missing request columns: {required - set(requests.columns)}")
    if requests["service_request_id"].isna().any() or not requests["service_request_id"].is_unique:
        raise ValueError("Request IDs must be nonmissing and unique.")
    result = requests.reset_index(drop=True).copy()
    lat = pd.to_numeric(result["lat"], errors="coerce")
    lon = pd.to_numeric(result["lon"], errors="coerce")
    valid = lat.between(-90, 90) & lon.between(-180, 180) & lat.ne(0) & lon.ne(0)
    result["GEOID"] = pd.Series(pd.NA, index=result.index, dtype="string")
    result["spatial_join_status"] = "invalid_coordinates"
    result.loc[valid, "spatial_join_status"] = "unmatched"

    # Only carry geometry through the join, avoiding duplication of wide text columns.
    points = gpd.GeoDataFrame(index=result.index[valid], geometry=gpd.points_from_xy(
        lon[valid], lat[valid], crs="EPSG:4326")).to_crs(config.CRS)
    matches = gpd.sjoin(points, tracts[["GEOID", "geometry"]], how="inner", predicate="within")
    counts = matches.groupby(level=0).size()
    unique = matches.loc[matches.index.isin(counts[counts == 1].index)]
    result.loc[unique.index, "GEOID"] = unique["GEOID"]
    result.loc[unique.index, "spatial_join_status"] = "within"
    result.loc[counts[counts > 1].index, "spatial_join_status"] = "ambiguous"

    # Strict 'within' excludes polygon edges. Retry only points with no interior match.
    remaining = points.loc[~points.index.isin(matches.index)]
    edges = gpd.sjoin(remaining, tracts[["GEOID", "geometry"]], how="inner",
                      predicate="intersects")
    counts = edges.groupby(level=0).size()
    unique = edges.loc[edges.index.isin(counts[counts == 1].index)]
    result.loc[unique.index, "GEOID"] = unique["GEOID"]
    result.loc[unique.index, "spatial_join_status"] = "boundary_single"
    result.loc[counts[counts > 1].index, "spatial_join_status"] = "ambiguous"
    return result


def spatial_join():
    """Put the cleaned requests in their census tracts and add the tract income group.

    Saves requests_with_tracts.parquet (every cleaned request, with GEOID, income and
    income_group; missing when there is no tract or no usable income), the tract table with
    population and income, and logs of the matches.
    """
    tracts = load_data.load_tracts(load_data.find_tract_shapefile())
    acs = load_data.load_acs()
    requests = pd.read_parquet(config.REQUESTS_CLEAN)
    n = len(requests)

    # 1. point in polygon (EPSG:2227)
    joined = assign_tracts(requests, tracts)
    assert len(joined) == n and joined["service_request_id"].is_unique

    # 2. tract income group: Q1-Q4 among tracts with a reliable income and >= MIN_POP residents
    groups = compute_metrics.income_quartiles(acs, set(tracts["GEOID"]))
    joined = joined.merge(groups[["GEOID", "income", "income_group"]], on="GEOID", how="left",
                          validate="many_to_one")
    assert len(joined) == n and joined["service_request_id"].is_unique  # the merge added no rows

    joined["income_status"] = "in_income_group"
    joined.loc[joined["income_group"].isna(), "income_status"] = "tract_without_income_group"
    joined.loc[joined["GEOID"].isna(), "income_status"] = "no_tract"

    # 3. tract table: boundaries + ACS population and income + request counts
    counts = joined["GEOID"].value_counts()
    tracts = tracts.merge(acs, on="GEOID", how="left", validate="one_to_one")
    tracts = tracts.merge(groups[["GEOID", "income_group"]], on="GEOID", how="left",
                          validate="one_to_one")
    tracts["request_count"] = tracts["GEOID"].map(counts).fillna(0).astype(int)
    assert tracts["request_count"].sum() == joined["GEOID"].notna().sum()

    joined.to_parquet(config.REQUESTS_WITH_TRACTS, index=False)
    tracts.to_parquet(config.SF_TRACTS, index=False)
    joined.loc[joined["GEOID"].isna()].to_parquet(config.REQUESTS_UNASSIGNED, index=False)

    # tract table without the polygons: population, income, income group, requests
    table = acs.merge(groups[["GEOID", "income_group"]], on="GEOID", how="left")
    table["in_boundary_file"] = table["GEOID"].isin(tracts["GEOID"])
    table["requests_2022_2025"] = table["GEOID"].map(counts).fillna(0).astype(int)
    table = table[["GEOID", "NAME", "pop", "pop_moe", "income", "income_moe", "income_cv",
                   "income_topcoded", "income_reliable", "in_boundary_file", "income_group",
                   "requests_2022_2025"]]
    table.to_csv(config.TABLES / "tract_income_population.csv", index=False)

    # logs: how each request matched, and the income groups
    summary = (joined["spatial_join_status"].value_counts()
               .rename_axis("status").reset_index(name="requests"))
    summary.to_csv(config.LOGS / "spatial_join_log.csv", index=False)
    income_log = (joined["income_status"].value_counts()
                  .rename_axis("income_status").reset_index(name="requests"))
    income_log.to_csv(config.LOGS / "income_join_log.csv", index=False)
    quartiles = groups.groupby("income_group", observed=True).agg(
        tracts=("GEOID", "size"), min_income=("income", "min"), max_income=("income", "max"),
        residents=("pop", "sum"))
    quartiles["requests"] = joined.groupby("income_group", observed=True).size()
    quartiles.to_csv(config.LOGS / "income_quartiles.csv")

    print(summary.to_string(index=False))
    print(income_log.to_string(index=False))
    print(quartiles)
    print(f"Saved {len(joined):,} requests and {len(tracts)} tracts.")
    return tracts
