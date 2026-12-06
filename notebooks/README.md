# Notebooks

- `clean_data_explore.ipynb`: runs the cleaning, ACS and spatial-join steps of `src/` and shows what each rule
  did. Run it first (or run `python -m src.main`).
- `data_EDA.ipynb`: data quality and sample checks of the final data (tables only).
- `charts.ipynb`: shows the four final charts inside VS Code (Fig 2 and Fig 4 are interactive here). Run
  `python -m src.main --start charts` first; the notebook reads the chart files and tables it writes.

All call the functions in `src/`, so the rules are written once. For your own exploration, start the file name
with your initials (sg_, jl_, rs_) and load the final data like this (paths relative to this folder):

```python
import pandas as pd

requests = pd.read_parquet("../data/processed/requests_with_tracts.parquet")
tracts = pd.read_csv("../outputs/tables/tract_income_population.csv", dtype={"GEOID": str})
```
