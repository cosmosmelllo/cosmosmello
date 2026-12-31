# cosmosmello

An open, sourced repository of the projects that connect the Americas to the world, and the money behind them.

- Live site: https://cosmosmello.com
- Data license: Creative Commons Attribution 4.0 (CC BY 4.0)
- Code license: MIT

## How it works

1. The data lives in a Google Sheet with seven tabs: Projects, Funding, Timeline, Policies, Agreements, Actors, Sources.
2. Approved rows are exported to `data/*.csv`. Researched projects come from a newer Sheet, exported to `data/database/*.csv`.
3. `python3 build.py` checks the data and builds the site into `public/`. It stops if a required field is empty, an id is unknown, or a link is broken.
4. The Portuguese and Spanish wording is in `data/translations.csv`, found by the exact English text. The build stops if a translation is missing. `LANGUAGES` in `build.py` says which languages are live. A native speaker has not read the Spanish yet.
5. Vercel serves `public/`.

`python3 build.py --preview` includes drafts (rows with `publish = no`) and shows a preview banner.

The full design of the project is in `blueprint/` (Cosmosmello Blueprint).
