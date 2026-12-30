# Rules for working on cosmosmello

Read the Blueprint (blueprint/) before changing anything.

- Sections are named "Page → Section" (for example "Home → Intro", "Project page → Money"). When asked to change a named section, change only that section. Ask before changing styles or templates, because they affect every page.
- Data comes only from data/*.csv, exported from the Google Sheet "cosmosmello data" (Drive › cosmosmello › 01 Data). Never type facts into templates. Researched projects (Serra Verde first) come from data/database/*.csv, exported from the Google Sheet "cosmosmello database"; they replace the older rows. In data/database/money.csv, the columns payment, dates, payments and now are not in the Sheet yet.
- Deploying: until Vercel is linked to GitHub, deploy with create_deployment and ALWAYS send projectSettings (buildCommand downloads the branch tarball from GitHub, outputDirectory public). A deploy without them serves nothing.
- Every fact needs a source with a date. Never publish a row without one.
- Project ids and web addresses never change once published.
- Run `python3 build.py` before every publish; it must pass.
- Nothing goes live without Mikael's approval of a preview.
- If the site's structure changes (pages or sections added, removed or renamed), update the Blueprint in the same step and give it a new version number.
- The Blueprint is written in blueprint/source/make.py. Edit the words there, run it, and save the new PDF in GitHub and in Drive › 00 Blueprint.
