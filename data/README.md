# Data

## In this repository

| Folder | What | Size |
|---|---|---|
| `raw/sf311/2022/` … `raw/sf311/2025/` | DataSF 311 Cases (`vw6y-z8j6`), one parquet file per month, opened 2022–2025 (48 files), downloaded Dec 5, 2026 | ~190 MB |
| `raw/sf311/_manifest.csv` | Row count of every downloaded month, checked against the API count | small |
| `raw/nhgis/nhgis0002_csv/` | ACS 2020–2024 5-year table (B19013 income, B01003 population) for all US tracts, with the NHGIS codebook | 2.5 MB |
| `processed/` | Output of the cleaning and spatial join (`python -m src.main`) | ~216 MB |

Raw files are the downloads as they came; they are never edited.

## Two processed files are split zips

`requests_clean.parquet` (119 MB) and `requests_with_tracts.parquet` (124 MB) are over GitHub's file size
limit, so each is stored as a two-part zip (`.zip` + `.z01`). To get the parquet files back, run from the
repository root:

```bash
cd data/processed
zip -s 0 requests_clean.zip --out requests_clean_full.zip && unzip requests_clean_full.zip && rm requests_clean_full.zip
zip -s 0 requests_with_tracts.zip --out requests_with_tracts_full.zip && unzip requests_with_tracts_full.zip && rm requests_with_tracts_full.zip
cd ../..
```

(On Windows, 7-Zip opens the `.zip` part directly.)

## Not in this repository (too big for GitHub)

- **2024 census tract boundaries** (`raw/nhgis/nhgis0002_shape/`, a national shapefile, 445 MB zipped):
  included in the submitted ZIP file, or downloaded by `python -m src.main` with an IPUMS API key (see the
  main README).
- **311 months opened 2020–2021** (`raw/sf311/2020/`, `raw/sf311/2021/`): outside the study period. The
  download step fetches them again if they are missing; the cleaning step counts and drops them.
