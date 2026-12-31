# The published start page

This folder builds what a visitor sees at <https://qmalikgh.github.io/ai-money-wire/>. The committed `page/site/index.html` is the older story page. It is the source of the data and of the 3D explorer here, so it must stay.

Run `python -m portfolio.build index.html` from the root of this checkout, and open the generated file. Do not write it over `page/site/index.html` in the repository: the next build would find no story in it. It bundles the font, data and inline 3D explorer. No API credentials, database or build dependencies are required. The links to filings and project documentation require internet access.

GitHub Pages runs this build on a fresh checkout after each update. It replaces the generated story only in the deployment artifact. Keep the original story and its scripts in the repository as inputs. The featured companies, DataMeds example and evaluation results are editorial selections. Counts, amounts, dates and rankings come from the current export.

`tests/test_portfolio.py` builds the page and counts its numbers again, on every push and in the daily run. For the test in a browser, install Playwright for Python and Chromium, then run `python -m portfolio.smoke`. It counts what it expects from the data in the page.

The page carries a Content Security Policy that `build.py` writes. A script or style block added to the template is named in it by its checksum without further work. A picture or a request to an address is blocked.

The guided view pins the dependency chart on larger screens with motion enabled. Selecting a stage manually works at any viewport size. Swipes and arrow keys switch perspectives locally. The map ranks visible companies by the active measure, using the original explorer's attribution convention for joint funding. The internal deal browser covers the ranked commitments, while the filing browser includes all candidates with matched quotes.
