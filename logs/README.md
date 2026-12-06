# Logs

Written by `python -m src.main` (or `notebooks/clean_data_explore.ipynb`, which calls the same functions):

- `cleaning_log.csv`: how many rows each cleaning rule removed, in order, from the raw download (2020–2025)
  to the cleaned requests (opened 2022–2025)
- `cleaning_log_by_year.csv`, `cleaning_log_by_type.csv`: the same counts by year and request type (2022–2025)
- `sample_by_type_and_closure_kind.csv`: kept requests by request type and closure kind (still open, closed in
  a later year, median days to close)
- `time_to_close_log.csv`: the cutoff (download time), requests still open, closed in a later year, and less
  exact closing times
- `acs_cleaning_log.csv`: checks on the ACS tract data
- `spatial_join_log.csv`: how the requests matched the tract polygons
- `income_join_log.csv`: requests in a tract with an income group, in a tract without one, or in no tract
- `income_quartiles.csv`: tracts, income range, residents and requests in each income quartile
