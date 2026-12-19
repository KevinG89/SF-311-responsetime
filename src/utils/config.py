# Settings used by the whole project: file paths and the numbers our analysis depends on.
# Every other file imports these, so a change here changes it everywhere.

from pathlib import Path

# ---------- folders ----------
ROOT = Path(__file__).resolve().parents[2]  # the repo folder (src/utils/config.py -> up 2)
RAW = ROOT / "data/raw"                     # downloads, never edited
SF311_RAW = RAW / "sf311"                   # one parquet file per month
NHGIS_RAW = RAW / "nhgis"                   # ACS table + tract shapefile
REFERENCE = ROOT / "data/reference"         # our cleaning rules (category_map, status_rules)
PROCESSED = ROOT / "data/processed"         # cleaned and joined data
LOGS = ROOT / "logs"                        # row counts for each cleaning step
VISUALIZATIONS = ROOT / "visualizations"    # charts and maps (.png)
TABLES = ROOT / "outputs/tables"            # tables behind the charts

# processed files (all made by `python -m src.main`)
REQUESTS_CLEAN = PROCESSED / "requests_clean.parquet"
REQUESTS_REMOVED = PROCESSED / "requests_removed.parquet"
ACS_TRACTS = PROCESSED / "acs_tracts_sf.parquet"
REQUESTS_WITH_TRACTS = PROCESSED / "requests_with_tracts.parquet"
REQUESTS_UNASSIGNED = PROCESSED / "requests_unassigned.parquet"
SF_TRACTS = PROCESSED / "sf_tracts.parquet"

# our rules (data/reference/)
TYPE_SCOPE = REFERENCE / "request_type_scope.csv"  # which request types we keep, and why

# ---------- 311 download (DataSF, no API key needed) ----------
SF311_URL = "https://data.sf.gov/resource/vw6y-z8j6.json"
PAGE_SIZE = 50000  # the most rows the API returns at once
SF311_FIELDS = ["service_request_id", "requested_datetime", "closed_date", "updated_datetime",
                "status_description", "status_notes", "agency_responsible", "service_name",
                "service_subtype", "service_details", "source", "supervisor_district",
                "analysis_neighborhood", "lat", "long"]
DOWNLOAD_YEARS = range(2022, 2026)  # raw files we download and keep (requests opened 2022-2025)
YEARS = range(2022, 2026)           # study period: requests opened Jan 1, 2022 - Dec 31, 2025
N_YEARS = len(YEARS)

# ---------- ACS download (IPUMS NHGIS, needs an API key) ----------
NHGIS_URL = "https://api.ipums.org/extracts/"
NHGIS_DATASET = "2020_2024_ACS5a"
NHGIS_TABLES = ["B19013", "B01003"]  # median household income, total population
NHGIS_SHAPEFILE = "us_tract_2024_tl2024"
# NHGIS column codes (see the codebook that comes with the download)
NHGIS_COLUMNS = {"pop": "AUO6E001", "pop_moe": "AUO6M001",
                 "income": "AURUE001", "income_moe": "AURUM001"}

# ---------- cleaning ----------
# queues (agency_responsible) of City contractors that close their cases in 311
CONTRACTOR_QUEUES = r"Recology|Clear Channel"
# queues of organizations that are not the City or a City contractor
NON_CITY_QUEUES = r"US Postal|AT and T|ATT - |ATT$|PG and E|PGE|CBD"
# queues that only hold or route a case: nobody does the work there
ROUTING_QUEUES = r"Duplicate Case Hold|Supervisor|AI Routing|Hold$|- Hold|Hold Queue"

MIN_LAT, MAX_LAT = 37.70, 37.84      # San Francisco bounding box
MIN_LON, MAX_LON = -122.52, -122.35
MAX_CV = 0.30                        # income estimates less precise than this are unreliable
TOP_CODE = 250001                    # ACS writes "250,000+" as 250001

# ---------- spatial ----------
CRS = "EPSG:2227"  # NAD83 / California zone 3, in feet
CRS_M = 26910       # UTM zone 10N, in meters (for the Fig 1 grid, as in CP101 Lab 11)
GRID_CELL = 150     # Fig 1 grid: square cells of 150 m
GRID_MIN = 300                 # Fig 1: squares with this many requests or fewer are not drawn
GRID_BINS = [1000, 3000]       # Fig 1 classes of requests per square
GRID_LABELS = ["301–1,000", "1,001–3,000", "More than 3,000"]
GRID_COLORS = ["#b0b0b0", "#606060", "#141414"]  # one series, light to dark gray
# Fig 1 layer names that need a note (the Encampments officer visits are hidden, see HIDE_POINTS)
TYPE_LAYER_NOTE = {"Encampments": "Encampments, work done only"}
GAP_BAND = 10        # Fig 5: Q1 and Q4 medians less than 10% apart count as "about the same"
MIN_OPEN_FLAG = 20   # Fig 5: a lighter bar when 20% or more of Q1's or Q4's requests are still open

# ---------- analysis and charts ----------
# what a closed case means; we compare income groups only within one request type and one kind
CLOSURE_KINDS = {
    "work_done": "Work done",
    "enforcement_visit": "Officer visit",
    "owner_notice": "Owner notified",
    "scheduled": "Inspected and scheduled",
}
MIN_CLOSED = 30  # fewest closed requests needed to show a median for an income group
MIN_CLOSED_TRACT = 10  # fewest closed requests needed to show a tract's median (Fig 4 bubbles)
MIN_POP = 500  # per-resident rates jump around in tracts with very few residents
QUARTILES = ["Q1 (lowest)", "Q2", "Q3", "Q4 (highest)"]
# one color per income group, used in every chart and map: orange (lowest) to dark blue (highest);
# blue/orange stays readable for the common kinds of color blindness (CP101 W9 S2)
QUARTILE_COLORS = dict(zip(QUARTILES, ["#e08a3c", "#d9c2a7", "#8fb0d6", "#1f4e79"]))
NO_GROUP_COLOR = "#d9d9d9"   # tracts without an income group
BAR_COLOR = "#555555"        # one series = one color (CP101 W9 S1)
# Encampments in the HSOC Individual queue are about a person, so the map shows no single points for them
HIDE_POINTS = [("Encampments", "enforcement_visit")]
SOURCE = ("Source: DataSF 311 Cases (opened 2022-2025, cleaned); "
          "ACS 2020-2024 5-year estimates (IPUMS NHGIS).")
