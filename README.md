# cosmosmello

An open tracker of integration in the Americas: the projects and money that link its countries.

- Live site: https://cosmosmello.com
- Data license: Creative Commons Attribution 4.0 (CC BY 4.0)
- Code license: MIT

## How it works

1. The data lives in a Google Sheet with five tabs: Projects, Timeline, Policies, Actors, Sources.
2. Approved rows are exported to `data/*.csv`.
3. `python3 build.py` checks the data and builds the site into `public/`. It stops if a required field is empty, an id is unknown, or a link is broken.
4. Vercel serves `public/`.

`python3 build.py --preview` includes drafts (rows with `publish = no`) and shows a preview banner.

The full design of the project is in `blueprint/` (Cosmosmello Blueprint).
