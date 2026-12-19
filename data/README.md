# Data

## In this repository

| Folder | What | Size |
|---|---|---|
| `raw/sf311/2022/` … `raw/sf311/2025/` | DataSF 311 Cases (`vw6y-z8j6`), one parquet file per month, opened 2022–2025 (48 files), downloaded Dec 5, 2026 | ~190 MB |
| `raw/sf311/_manifest.csv` | Row count of every downloaded month, checked against the API count | small |
| `raw/nhgis/nhgis0002_csv/` | ACS 2020–2024 5-year table (B19013 income, B01003 population) for all US tracts, with the NHGIS codebook | 2.5 MB |
| `processed/` | Output of the cleaning and spatial join (`python main.py`), except the two files below | ~33 MB |

Raw files are the downloads as they came; they are never edited.

## Not in this repository (over 50 MB)

The course asks us to keep data files over 50 MB out of GitHub. They are in the ZIP we submit to Gradescope,
in the same folders, and the code can make them again:

- `processed/requests_clean.parquet` (119 MB) and `processed/requests_with_tracts.parquet` (124 MB): made
  by `python main.py --start clean`.
- **2024 census tract boundaries** (`raw/nhgis/nhgis0002_shape/`, a national shapefile, 445 MB zipped):
  downloaded by `python main.py` with an IPUMS API key (see the main README).
