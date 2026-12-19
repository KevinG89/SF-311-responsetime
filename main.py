# The single entry point of the project. Run it from the repository root:
#
#   python main.py                  everything (downloads skip files already there)
#   python main.py --start clean    start at cleaning (raw data already in data/raw/)
#   python main.py --start join     start at the spatial join (cleaned data already there)
#   python main.py --start charts   only make the charts (joined data already there)
#
# The steps are in src/ (see README.md); src/main.py runs them in order.
# The NHGIS download needs an IPUMS API key: run  export IPUMS_API_KEY="..."  first, or type it when asked.

import pandas as pd

from src.main import main

if __name__ == "__main__":
    pd.set_option("display.width", 120)
    main()
