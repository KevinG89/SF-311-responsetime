# SF 311 Time to Close by Census Tract Income

CP101 (Introduction to Urban Data Analytics) final project, **Group 5**, UC Berkeley, Fall 2026, Track B.

**Team**

- Shangrui Guo: data download and cleaning
- Ryan Su: spatial join (requests → census tracts) and the request map
- Junhao Luo: income quartiles, charts, code structure

**Website:** [View our interactive report](https://keving89.github.io/SF-311-responsetime/)

## Research question

From 2022 to 2025, does the time to close 311 requests handled by San Francisco City departments and City
contractors differ by census tract income, even when we compare requests of the same type, with the same
kind of closure?

- **Study period:** requests opened from January 2022 to December 2025. We start in 2022 to leave out the
  COVID-19 pandemic years, when 311 demand and City service operations were unusual.
- **Time to close** = days from Opened (`requested_datetime`) to Closed (`closed_date`), column
  `days_to_close`, shown in days (hours or weeks where easier to read). It shows when a case was closed in
  the 311 system, not when the problem was fixed. The data has no first-response or arrival time.
- **Main comparison:** inside one request type **and** one closure kind, we compare the four tract income
  quartiles (Q1 lowest income, Q4 highest). All request types together are shown only as background.
- **Income:** median household income of the census tract (ACS 2020–2024 5-year), in quartiles of tracts.
  Results describe tracts, not individual residents. The charts describe differences; they do not show
  causes.
- **Main finding:** Lower-income census tracts did not consistently experience longer closure times. Across 20 comparison groups, four had at least 10% longer median closure times in Q1, seven in Q4, and nine had differences below 10%.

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
python main.py
```

`main.py` in the repo folder is the single entry point (it runs `src/main.py`; `python -m src.main` does the
same). It runs the four steps below in order. The first run takes about 20–30 minutes, mostly the downloads;
after that, `python main.py --start clean` takes about 2 minutes.

**If it stops** (sleep, lost Wi-Fi, an error): run `python main.py` again. 311 months and NHGIS files that
are already there are skipped.

```bash
python main.py --start clean     # the downloads are already in data/raw/
python main.py --start join      # requests_clean.parquet and acs_tracts_sf.parquet already exist
python main.py --start charts    # requests_with_tracts.parquet and sf_tracts.parquet already exist
```

The repo already has the 311 data (2022–2025), the ACS table and the smaller processed files (see
`data/README.md`). Data files over 50 MB are not on GitHub (course rule): the national tract shapefile and the
two largest processed files. They are in our Gradescope ZIP; from GitHub, `python main.py` downloads the
shapefile and `--start clean` makes the processed files again.

### 5. Or step by step with the notebooks

The notebooks call the same functions as `src/main.py`, so they make the same files.

1. Download once: `python -c "from src.data import load_data; load_data.download_311(); load_data.download_nhgis()"`
2. `notebooks/clean_data_explore.ipynb`: runs the cleaning, ACS and spatial-join steps and shows what each
   rule did (Run All, about 2 minutes).
3. `notebooks/data_EDA.ipynb`: data quality and sample checks (tables only, reads files).
4. `python main.py --start charts`: the five charts (about 3 minutes).
5. `notebooks/charts.ipynb`: shows the five charts inside VS Code (reads the chart files and tables).

From the terminal: `jupyter nbconvert --to notebook --execute --inplace notebooks/clean_data_explore.ipynb`
(and the same for `data_EDA.ipynb`).

## Pipeline: which step is where

| Step | File | Functions | Reads | Writes |
|---|---|---|---|---|
| 1. Download | `src/data/load_data.py` | `download_311()`, `download_month()`, `download_nhgis()` | DataSF API, IPUMS NHGIS API | `data/raw/sf311/YYYY/YYYY-MM.parquet` (2022–2025), `data/raw/nhgis/` (ACS table + tract shapefile) |
| 2. Clean | `src/data/process_data.py` | `clean_requests()`, `prepare_year()`, `handler_group()`, `closure_kind()`, `find_removed_reason()`, `clean_acs()` | `data/raw/`, `data/reference/*.csv` | `data/processed/requests_clean.parquet`, `requests_removed.parquet`, `acs_tracts_sf.parquet`; `logs/cleaning_log*.csv`, `logs/sample_by_type_and_closure_kind.csv`, `logs/time_to_close_log.csv`, `logs/acs_cleaning_log.csv` |
| 3. Spatial join and tract income | `src/data/process_data.py`, `src/analysis/compute_metrics.py` | `spatial_join()`, `assign_tracts()`, `income_quartiles()` | `requests_clean.parquet`, `acs_tracts_sf.parquet`, tract shapefile | `data/processed/requests_with_tracts.parquet`, `sf_tracts.parquet`, `requests_unassigned.parquet`; `logs/spatial_join_log.csv`, `logs/income_join_log.csv`, `logs/income_quartiles.csv`; `outputs/tables/tract_income_population.csv` |
| 4. Charts | `src/analysis/compute_metrics.py`, `src/visualization/plot_results.py` (static .png), `src/visualization/interactive.py` (interactive .html) | `request_grid()`, `request_grid_by_type()`, `trends_by_year()`, `requests_by_type_and_kind()`, `tract_medians()`, `time_to_close_within_groups()`, `q1_vs_q4()`, `plot_*()`, `make_*()` | `requests_with_tracts.parquet`, `sf_tracts.parquet` | `visualizations/fig1–fig5 .png/.html`, `chart_captions.md`; `outputs/tables/fig1–fig5 .csv` |

Settings used by every step (file paths, study years, queue names, closure kinds, the San Francisco bounding
box, the income reliability cutoff, the 500-resident minimum, the 30- and 10-closed-request minimums, the Fig 1 grid, chart colors)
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
  - We download requests opened 2022–2025 (`DOWNLOAD_YEARS` and `YEARS` in `src/utils/config.py`).
  - The current results use the download of Dec 5, 2026 (Pacific time): 48 months, 3,113,792 requests,
    every month equal to the API count (`data/raw/sf311/_manifest.csv`).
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
| Raw download (opened 2022–2025) | 3,113,792 |
| After all cleaning rules | 2,110,206 |
| In a census tract | 2,109,643 (563 in no tract) |
| In a tract with an income group (used in the income comparison) | 1,754,417 |

355,226 cleaned requests are in tracts without an income group (37 tracts with a missing or unreliable income,
2 tracts with fewer than 500 residents). They are gray on the maps (Fig 1, Fig 4) and counted in Fig 3, but not in the income-group medians.

## Analysis

- Each request gets the census tract it falls in (`gpd.sjoin`, EPSG:2227; `within`, then `intersects` for
  points on an edge; a point in two tracts stays unassigned).
- **Income quartiles:** tracts in the boundary file with a reliable income and at least 500 residents (203
  tracts), split into four equal groups with `pd.qcut` (51 / 51 / 50 / 51 tracts). Thresholds in this run:
  Q1 $18,217–$113,920, Q2 $115,125–$156,156, Q3 $156,713–$189,875, Q4 $190,625–$250,000+
  (`logs/income_quartiles.csv`).
- **Summary measure:** the median `days_to_close` of closed requests, with the share still open. A median is
  shown only when at least 30 requests in that cell closed (income groups), or at least 10 (one tract, Fig 4).

## Charts
The final report includes five figures, all made by `python main.py`. Figures 1, 2 and 4 have a static `.png` and an interactive `.html`; Figure 3 is a `.png`; Figure 5 is an interactive `.html`.
**Note:** Figures 2 and 3 were reordered in the final website report to improve the flow of the analysis. The original filenames and figure numbering are preserved in this repository for reproducibility. Repository Figure 2 corresponds to website Figure 3, and repository Figure 3 corresponds to website Figure 2.


| File | What it shows |
|---|---|
| `visualizations/fig1_requests_income_map.png` / `.html` | **Fig 1. Map of requests and tract income.** Tracts colored by income group (quantiles, 4 classes; gray = no income group), with the requests counted in 150 m squares on top, in three grays (darker = more requests). In the `.html`, the list at the top right shows all requests or one of the 16 request types: for all requests, squares with 300 or fewer are not drawn and the classes are 301–1,000 / 1,001–3,000 / more than 3,000; for one type, every square with a request is drawn, in 3 equal groups of squares (quantiles). The key at the bottom left changes with the layer; hover a square or a tract for its details. The `.png` shows all requests. |
| `visualizations/fig2_median_time_by_year.png` / `.html` | **Fig 2. Median time to close by year.** One line per income group, 2022–2025, for one request type × closure kind (hours when every median is under 2 days). The `.png` shows Street and Sidewalk Cleaning; the `.html` has a menu with every group. |
| `visualizations/fig3_requests_by_type.png` | **Fig 3. Requests by request type and closure kind:** count and share of the cleaned requests. |
| `visualizations/fig4_median_time_bubble_map.png` / `.html` | **Fig 4. Median time to close in each tract.** Tracts colored by income group; one bubble per tract (at least 10 closed requests of that group), a bigger bubble = a slower tract. The `.png` shows Street and Sidewalk Cleaning, with the median of each income group in the title; in the `.html`, a list at the top right picks the request type and gives its Q1 and Q4 medians. |
| `visualizations/fig5_q1_vs_q4_gap.html` | **Fig 5. Q1 vs Q4: difference in median time to close.** A diverging bar chart of the 20 request type × closure kind groups: how much longer the slower group waits, in % of the shorter median (right: Q1 waits longer; left: Q4 waits longer). The gray band marks gaps under 10%; a lighter bar with * means 20% or more of Q1's or Q4's requests are still open. Hover a bar for both medians and the share still open. Numbers: `outputs/tables/fig5_q1_vs_q4.csv`. `fig5_differences_median_closure_times.png` is a static image of this chart for slides. |

How the code follows CP101:
- **Grid (Fig 1):** the Lab 11 grid: squares made with `shapely.box` in a CRS in meters (EPSG:26910), requests
  matched to squares with `gpd.sjoin`, counted with `groupby().size()` (`compute_metrics.request_grid`).
- **Interactive maps (Fig 1, Fig 4):** `GeoDataFrame.explore()` (folium), as in the W11 lecture on Oakland 311
  data: `column=` colors the shapes, `tooltip=` shows details on hover, `m=` adds layers to one map, and
  `m.save()` writes the `.html` (Lab 10). In Fig 1 and Fig 4 each request type is one layer (`overlay=False`),
  so the layer list shows one at a time. Fig 1 classes: `scheme="UserDefined"` (all requests) and
  `scheme="Quantiles", k=3` (one request type), from mapclassify; one grid per type with
  `compute_metrics.request_grid_by_type()`.
- **Interactive charts (Fig 2, Fig 5):** Plotly Express (W9). Fig 2: `px.line(..., color=, markers=True,
  color_discrete_map=)`, with a short `updatemenus` dropdown that shows one request group at a time. Fig 5:
  `px.bar(..., orientation="h", color=)` on the table from `compute_metrics.q1_vs_q4()`, with `add_vrect()` for
  the 10% band.
- **Static charts:** `GeoDataFrame.plot(column=...)` for the maps and pandas `.plot(kind="barh")` / `.plot()`
  for the bar and line charts (W6–W11).

How the charts follow the CP101 chart rules (Week 9 data visualization, Weeks 13–14 maps):
- **Titles** say the finding (for example "Two groups make up 73% of the cleaned requests"); a smaller line
  under the title says the measure, the unit and the sample; the source is under every chart.
- **Same colors for the same thing:** the four income groups use one color-blind-safe orange-to-blue scale
  (Q1 orange, Q4 dark blue) in Fig 1, 2 and 4; light gray always means "no income group".
- **One series = one color:** the Fig 1 squares are one gray scale (light to dark = few to many requests), the
  Fig 3 bars are all one gray and the Fig 4 bubbles all one dark color. Colors change only when they mean
  something (the income groups).
- **Maps** have a legend, a scale bar and the source (the `.png` maps also a north arrow). **Lines** are labeled at
  their ends. Too many points (Fig 1): counted in squares, so dense places look darker. No pie charts.
- **Fig 4 bubble size:** the bubble area grows from the fastest tracts (5th percentile of the tract medians of
  that group: smallest bubble) to the slowest (95th percentile: largest bubble). So the sizes compare tracts
  inside one group, not across groups.

`visualizations/chart_captions.md` has a caption for each chart; `outputs/tables/` has the numbers behind them.

- The Fig 1 and Fig 4 `.html` maps need internet to load Leaflet and the basemap (like every folium or lonboard
  map); Fig 2 and Fig 5 carry their chart code inside the file and work offline. The `.png` files work everywhere.
- To share the `.html` files, put them on GitHub Pages (`docs/`, as in Lab 10) and use that link. The website
  uses copies in `docs/charts/`: after `python main.py --start charts`, copy the new `.html` files there.
- Encampments outreach visits (HSOC Individual queue) are left out of the Fig 1 grid, because a small square can
  mark where one person stays. Fig 4 shows them only as tract medians (at least 10 requests per tract).

## Folders

- `main.py`: the single entry point (run `python main.py` from the repo folder)
- `src/main.py`: runs the whole project, step by step
- `src/data/load_data.py`: downloads the data and reads files
- `src/data/process_data.py`: cleaning and the spatial join
- `src/analysis/compute_metrics.py`: income quartiles and time-to-close tables
- `src/visualization/plot_results.py`: the static charts (`.png`, matplotlib);
  `src/visualization/interactive.py`: the interactive charts (`.html`: folium maps, Plotly Express chart)
- `src/utils/config.py`: file paths and settings; `src/utils/helpers.py`: small helpers
- `notebooks/clean_data_explore.ipynb`: runs and explains the cleaning and spatial join;
  `notebooks/data_EDA.ipynb`: data quality and sample checks; `notebooks/charts.ipynb`: the five Python-generated visualizations
- `data/raw/`, `data/processed/`: downloaded and cleaned data; which files are in the repo and which are
  only in the Gradescope ZIP (over 50 MB): `data/README.md`
- `data/reference/`: our rules: `request_type_scope.csv`, `category_map.csv`, `status_rules.csv`
- `logs/`: row counts for each step (see `logs/README.md`)
- `visualizations/`: the map and charts; `outputs/tables/`: the numbers behind them, and
  `tract_income_population.csv` (population and income of every tract)
- `docs/`: GitHub Pages website

## Progress

- [x] Download the data: `src/data/load_data.py` (S)
- [x] Clean the data (City departments and contractors, 16 types, closure kinds, 2022–2025): `src/data/process_data.py`
- [x] Spatial join and tract income quartiles: `src/data/process_data.py`, `src/analysis/compute_metrics.py`
- [x] Charts: `src/visualization/plot_results.py`, `src/visualization/interactive.py`, `notebooks/charts.ipynb`
- [x] Website: `docs/` (S, R)

## Citation

- NHGIS: use the citation in the codebook that comes with the download (`data/raw/nhgis/`).
- DataSF, 311 Cases (`vw6y-z8j6`), https://data.sf.gov/d/vw6y-z8j6
