# AI Money Wire portfolio home

Run `python portfolio/build.py index.html` from the root of this checkout. Open the generated file locally. It bundles the font, data and inline 3D explorer. No API credentials, database or build dependencies are required. The links to filings and project documentation require internet access.

GitHub Pages runs this build on a fresh checkout after each update. It replaces the generated story only in the deployment artifact. Keep the original story and its scripts in the repository as inputs. The featured companies, DataMeds example and evaluation results are editorial selections. Counts, amounts, dates and rankings come from the current export.

For browser tests, install Playwright for Python and Chromium, then run `python portfolio/smoke.py`. The test renders the generated page in memory.

The guided view pins the dependency chart on larger screens with motion enabled. Selecting a stage manually works at any viewport size. Swipes and arrow keys switch perspectives locally. The map ranks visible companies by the active measure, using the original explorer's attribution convention for joint funding. The internal deal browser covers the 71 ranked commitments, while the filing browser includes all 94 candidates with matched quotes.
