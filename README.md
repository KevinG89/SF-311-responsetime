# SF 311 Time to Close by Census Tract Income

CP101 (Introduction to Urban Data Analytics) final project, UC Berkeley, Fall 2026, Track B.

**Team**

- Shangrui Guo: data download and cleaning
- Ryan Su: spatial join (requests → census tracts) and the request map
- Junhao Luo: income quartiles, charts, code structure

## Research question

From 2022 to 2025, does the time to close 311 requests handled by San Francisco City departments and City
contractors differ by census tract income, even when we compare requests of the same type, with the same
kind of closure?

- **Time to close** = days from Opened (`requested_datetime`) to Closed (`closed_date`), column
  `days_to_close`, shown in days (hours or weeks where easier to read). It shows when a case was closed in
  the 311 system, not when the problem was fixed. The data has no first-response or arrival time.
- **Main comparison:** inside one request type **and** one closure kind, we compare the four tract income
  quartiles (Q1 lowest income, Q4 highest). All request types together are shown only as background.
- **Income:** median household income of the census tract (ACS 2020–2024 5-year), in quartiles of tracts.
  Results describe tracts, not individual residents. The charts describe differences; they do not show
  causes.
- Earlier versions of this project (the midterm, 2020–2025, 10 request types, per-resident request rates)
  are in the Git history (commit `07e72af`) and in `Group_5_midterm.pdf`.

## How to run

All commands are run in a terminal **from the repo folder** (the folder with this README).

### 1. Get the code

```bash
git clone https://github.com/KevinG89/SF-311-responsetime.git
cd SF-311-responsetime
```

### 2. Make a Python 3.12 environment

We use [uv](https://docs.astral.sh/uv/), which installs Python 3.12 for this project even if your computer
has a different version (no admin password needed):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh    # install uv (once per computer)
source $HOME/.local/bin/env                        # let this terminal find uv
uv venv --python 3.12                              # make the .venv folder with Python 3.12
source .venv/bin/activate                          # use it
uv pip install -r requirements.txt                 # install the packages
python --version                                   # should print Python 3.12.x
```

Every time you open a new terminal, run `source .venv/bin/activate` again. In VS Code, pick the `.venv`
kernel for the notebooks.

Other ways: if `python3.12 --version` already works, `python3.12 -m venv .venv` and
`pip install -r requirements.txt`; with conda, `conda env create -f environment.yml` and `conda activate sf311`.
On Windows, activate with `.venv\Scripts\activate`.

### 3. Get an IPUMS API key (for the census data)

1. Make a free account and register for NHGIS at https://www.nhgis.org (Login).
2. Create a key at https://account.ipums.org/api_keys.
3. In the terminal (this lasts until you close the terminal):

   ```bash
   export IPUMS_API_KEY="your key"
   ```

   If you skip this, the program asks for the key when it needs it. Never put the key in a file in the repo,
   a notebook or a commit message. The DataSF (311) download needs no key.

### 4. Run everything

```bash
python -m src.main
```

This runs the four steps below in order. The first run takes about 20–30 minutes, mostly the downloads;
after that, `python -m src.main --start clean` takes about 2 minutes.

**If it stops** (sleep, lost Wi-Fi, an error): run `python -m src.main` again. 311 months and NHGIS files that
are already there are skipped.

```bash
python -m src.main --start clean     # the downloads are already in data/raw/
python -m src.main --start join      # requests_clean.parquet and acs_tracts_sf.parquet already exist
python -m src.main --start charts    # requests_with_tracts.parquet and sf_tracts.parquet already exist
```

### 5. Or step by step with the notebooks

The notebooks call the same functions as `src/main.py`, so they make the same files.

1. Download once: `python -c "from src.data import load_data; load_data.download_311(); load_data.download_nhgis()"`
2. `notebooks/clean_data_explore.ipynb`: runs the cleaning, ACS and spatial-join steps and shows what each
   rule did (Run All, about 2 minutes).
3. `notebooks/data_EDA.ipynb`: data quality and sample checks (tables only, reads files).
4. `python -m src.main --start charts`: the map and charts.

From the terminal: `jupyter nbconvert --to notebook --execute --inplace notebooks/clean_data_explore.ipynb`
(and the same for `data_EDA.ipynb`).

## Pipeline: which step is where

| Step | File | Functions | Reads | Writes |
|---|---|---|---|---|
| 1. Download | `src/data/load_data.py` | `download_311()`, `download_month()`, `download_nhgis()` | DataSF API, IPUMS NHGIS API | `data/raw/sf311/YYYY/YYYY-MM.parquet` (2020–2025), `data/raw/nhgis/` (ACS table + tract shapefile) |
| 2. Clean | `src/data/process_data.py` | `clean_requests()`, `prepare_year()`, `handler_group()`, `closure_kind()`, `find_removed_reason()`, `clean_acs()` | `data/raw/`, `data/reference/*.csv` | `data/processed/requests_clean.parquet`, `requests_removed.parquet`, `acs_tracts_sf.parquet`; `logs/cleaning_log*.csv`, `logs/sample_by_type_and_closure_kind.csv`, `logs/time_to_close_log.csv`, `logs/acs_cleaning_log.csv` |
| 3. Spatial join and tract income | `src/data/process_data.py`, `src/analysis/compute_metrics.py` | `spatial_join()`, `assign_tracts()`, `income_quartiles()` | `requests_clean.parquet`, `acs_tracts_sf.parquet`, tract shapefile | `data/processed/requests_with_tracts.parquet`, `sf_tracts.parquet`, `requests_unassigned.parquet`; `logs/spatial_join_log.csv`, `logs/income_join_log.csv`, `logs/income_quartiles.csv`; `outputs/tables/tract_income_population.csv` |
| 4. Charts | `src/analysis/compute_metrics.py`, `src/visualization/plot_results.py` | `requests_by_type_and_kind()`, `time_to_close_within_groups()`, `requests_by_year()`, `time_to_close_all_requests()`, `plot_*()` | `requests_with_tracts.parquet`, `sf_tracts.parquet` | `visualizations/*.png`, `visualizations/chart_captions.md`, `outputs/tables/chart*.csv` |

Settings used by every step (file paths, study years, queue names, closure kinds, the San Francisco bounding
box, the income reliability cutoff, the 500-resident minimum, the 30-closed-request minimum, chart colors)
are in `src/utils/config.py`. Change them there, not in the step files.

## Data

- **311 Cases** (`vw6y-z8j6`) from the [DataSF](https://data.sf.gov/d/vw6y-z8j6) API, public domain (PDDL).
  One row = one request.
  - How we get it: `download_311()` asks the SODA endpoint `https://data.sf.gov/resource/vw6y-z8j6.json`
    (no key) for one month at a time, `requested_datetime >= start AND < end`, 15 fields
    (`SF311_FIELDS` in `src/utils/config.py`), sorted by `service_request_id`, 50,000 rows per page. For
    each month it first asks for `count(*)`, and saves the month only if the rows it got match that count
    and no `service_request_id` is repeated.
  - The newer endpoint `https://data.sf.gov/api/v3/views/vw6y-z8j6/query.json` shows the same data set,
    but it needs a DataSF app token (without one it answered 403 in our test), so we do not use it.
  - We download and keep 2020–2025 (`DOWNLOAD_YEARS`) and study requests opened 2022–2025 (`YEARS`); the
    pipeline counts the 2020–2021 rows and leaves them out.
  - The current results use the download of Dec 5, 2026 (Pacific time; 02:37–02:53 UTC on Dec 6): 72 months,
    4,374,680 requests, every month equal to the API count (`data/raw/sf311/_manifest.csv`). The 48 months
    of 2022–2025 have 3,113,792 requests.
- **ACS 2020–2024 5-year estimates** from the [IPUMS NHGIS](https://www.nhgis.org/) API (dataset
  `2020_2024_ACS5a`): B19013 median household income and B01003 total population (with margins of error)
  for the 244 census tracts in San Francisco (county 06075). One row = one tract.
- **2024 census tract boundaries** from IPUMS NHGIS (`us_tract_2024_tl2024`, TIGER/Line based), for the
  spatial join; 242 San Francisco polygons. Tracts are matched on the 11-digit `GEOID`. The ACS table and the
  boundaries are the same tract version (2020 census tracts).

## Data cleaning

Code: `src/data/process_data.py`; rule tables: `data/reference/`. `notebooks/clean_data_explore.ipynb` runs it
and explains each step.

- **Who handled the request:** `agency_responsible` is the queue that had the case last. Every request comes in
  through 311 (the receiving office), so 311 is not a handler. We keep **City departments** (Public Works, PUC,
  SFMTA, Rec and Park, HSOC and others) and **City contractors** that close their cases in 311 (Recology for
  street cleaning and litter cans; Clear Channel for bus shelters, under an SFMTA contract). We remove
  non-City organizations (AT&T, PG&E, Community Benefit Districts, USPS) and queues that only hold or route a
  case (Duplicate Case Hold, 311 Supervisor, AI Routing, Hold queues).
  *Limit:* contractors are found by queue name. A contractor that works inside a City department queue is
  counted as that department.
- **Request types:** `data/reference/request_type_scope.csv` lists every request type (from
  `category_map.csv`, which joins the old and new names of the June 2024 rename), whether we keep it and why.
  We keep 16: Street and Sidewalk Cleaning, Graffiti, Encampments, Illegal Postings, Sewer, Streetlights,
  Street Defects, Sign Repair, Litter Receptacles (repairs only), Rec and Park, Blocked Street or Sidewalk,
  Damaged Property, Parking Enforcement, Abandoned Vehicle, Sidewalk and Curb, Tree Maintenance.
- **Closure kind** (`closure_kind`, what a closed case means):
  - `work_done`: the cleaning, repair or removal was done (the 12 repair and cleaning types);
  - `enforcement_visit`: an officer went to the place (Parking Enforcement, Abandoned Vehicle, Encampments in
    the HSOC Individual queue, Rec and Park patrol subtypes, Blocked Street in the SFMTA Access/Mobility queue);
  - `owner_notice`: the City inspected or told the owner (Sidewalk and Curb; Graffiti on private property);
  - `scheduled`: inspected and scheduled (Tree Maintenance).
- **Rules, in order** (a removed request counts under the first rule it breaks; counts in
  `logs/cleaning_log.csv`): opened before 2022; repeated `service_request_id`; test records
  (`source = 'Test'`); request type out of scope; subtype out of scope (non-repair litter cans; Sewer cases in
  Water or Hydrant queues); non-City handler; duplicate or routing queue; closure note says duplicate,
  transferred (unless the area was cleaned first), administrative or not actionable
  (`data/reference/status_rules.csv`); impossible dates; no coordinates or `(0, 0)`; outside the San
  Francisco bounding box.
- **Open requests, later-year closings and the cutoff:** the cutoff is the download time; a closing time after
  it counts as an impossible date. Requests still open at the cutoff are kept with no `days_to_close`: medians
  use closed requests and every table shows the share still open. A request opened in one year and closed in a
  later one is kept and counted in the year it was opened. Counts in `logs/time_to_close_log.csv`.
- **Flags, not removed:** `closed_date_only` (closed at exactly midnight), `closed_under_1min`,
  `closed_over_365d`.
- `source` (how a request was submitted) is kept as a raw field but is not used to group or compare requests.
- **ACS** (midterm rules): Census codes like `-666666666` become missing values, `250001` is the top code
  ("250,000+"), and an income is reliable when its coefficient of variation (MOE / 1.645 / estimate) is at most
  0.30, or it is top-coded.

### Results of the current run

| Step | Requests |
|---|---|
| Raw download, 2020–2025 | 4,374,680 |
| Opened 2022–2025 | 3,113,792 |
| After all cleaning rules | 2,110,206 |
| In a census tract | 2,109,643 (563 in no tract) |
| In a tract with an income group (used in the income comparison) | 1,754,417 |

355,226 cleaned requests are in tracts without an income group (37 tracts with a missing or unreliable income,
2 tracts with fewer than 500 residents). They stay in the data and in chart 1, but not in the income charts.

## Analysis

- Each request gets the census tract it falls in (`gpd.sjoin`, EPSG:2227; `within`, then `intersects` for
  points on an edge; a point in two tracts stays unassigned).
- **Income quartiles:** tracts in the boundary file with a reliable income and at least 500 residents (203
  tracts), split into four equal groups with `pd.qcut` (51 / 51 / 50 / 51 tracts). Thresholds in this run:
  Q1 $18,217–$113,920, Q2 $115,125–$156,156, Q3 $156,713–$189,875, Q4 $190,625–$250,001
  (`logs/income_quartiles.csv`).
- **Summary measure:** the median `days_to_close` of closed requests, with the share still open. A median is
  shown only when at least 30 requests in that cell closed.

## Charts

| File | What it shows |
|---|---|
| `visualizations/chart2_time_to_close_within_groups.png` | **Main chart.** For each request type × closure kind, the median time to close in Q1–Q4 (log scale), with the number of requests |
| `visualizations/chart1_requests_by_type.png` | Cleaned requests by request type and closure kind, 2022–2025 |
| `visualizations/chart3_requests_by_year.png` | Cleaned requests per year in each income quartile |
| `visualizations/chart4_time_to_close_all_requests.png` | Background: median time to close by quartile, all request types together (not a like-for-like comparison) |
| `visualizations/requests_by_tract.png` | Map: cleaned requests per tract (a check of the spatial join) |

`visualizations/chart_captions.md` has a caption for each chart; `outputs/tables/` has the numbers behind them.

## Folders

- `src/main.py`: runs the whole project, step by step
- `src/data/load_data.py`: downloads the data and reads files
- `src/data/process_data.py`: cleaning and the spatial join
- `src/analysis/compute_metrics.py`: income quartiles and time-to-close tables
- `src/visualization/plot_results.py`: the map and the charts
- `src/utils/config.py`: file paths and settings; `src/utils/helpers.py`: small helpers
- `notebooks/clean_data_explore.ipynb`: runs and explains the cleaning and spatial join;
  `notebooks/data_EDA.ipynb`: data quality and sample checks
- `data/raw/`, `data/processed/`: downloaded and cleaned data (too big for GitHub, so not in the repo)
- `data/reference/`: our rules: `request_type_scope.csv`, `category_map.csv`, `status_rules.csv`
- `logs/`: row counts for each step (see `logs/README.md`)
- `visualizations/`: the map and charts; `outputs/tables/`: the numbers behind them, and
  `tract_income_population.csv` (population and income of every tract)
- `docs/`: GitHub Pages website

## Progress

- [x] Download the data: `src/data/load_data.py` (S)
- [x] Clean the data (City departments and contractors, 16 types, closure kinds, 2022–2025): `src/data/process_data.py`
- [x] Spatial join and tract income quartiles: `src/data/process_data.py`, `src/analysis/compute_metrics.py`
- [x] Charts: `src/visualization/plot_results.py`
- [ ] Website: `docs/` (S, R)

## Citation

- NHGIS: use the citation in the codebook that comes with the download (`data/raw/nhgis/`).
- DataSF, 311 Cases (`vw6y-z8j6`), https://data.sf.gov/d/vw6y-z8j6
