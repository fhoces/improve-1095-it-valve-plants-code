# Improvement report: IT and product customization in valve plants (Bartel, Ichniowski and Shaw)

| | |
|---|---|
| Study | How Does Information Technology Affect Productivity? Plant-Level Comparisons of Product Innovation, Process Improvement, and Worker Skills |
| Authors | Ann Bartel, Casey Ichniowski and Kathryn Shaw, 2005 (journal version 2007) |
| Version used | NBER Working Paper 11773, November 2005, https://www.nber.org/papers/w11773 |
| Census score before | 3 of 7: method described in detail; no code or data published |
| Census score after | 4 of 7: code of the census project written from the paper, from the survey file the paper describes to Tables 4 and 5; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Opus 5.5, under the census project's improvement protocol |
| Cost | 4.36 dollars at API list prices: 2.47 for the searches, the code and its checks and 1.89 for the second check and this repository |

## 1. Summary
The authors published no code and no data: the results rest on their own telephone survey of 212 US valve-making plants, which is not public. This repository adds code, written from the paper, that goes from a plant file shaped as the paper describes the survey to Table 5 (the main result: new 3D-CAD and new CNC machines raise the chance that a plant's share of catalog orders fell, 1997 to 2002) and to Table 4 (IT and production times). The code is tested on made-up files only, so the new score means that the method is now written as runnable code, not that any number of the study was computed again.

## 2. What the authors published
The working paper and the journal article. Searched on 28 December 2026: DataCite (title, authors and the article's identifier: no package); GitHub repository search (two queries: nothing); Harvard Dataverse search (refused the script); openICPSR search (server error); two web searches (bibliographic records only); the Stanford Graduate School of Business page of the article (a link to the journal only). The journal's page of the article refused the script on 1 December 2026 and was not opened in a browser. The paper names no data deposit and no code.

## 3. What was improved
`code/`: one command runs the chain. It reads the survey file (one row per plant), checks its columns, labels and codes, and stops with a message on any surprise. It builds the adoption dummies for 1998 to 2002, the change in CNC quality, the log changes in setup, run and inspection time, "bought a new CNC machine" and "percent catalog down". It then estimates Table 4 (median regressions for setup and run time, least squares for inspection time) and Table 5 (probits with marginal effects at the mean, three columns), and the shares and means of Table 3 that serve as intermediate checks. Every open choice is one named switch in `code/settings.py`, with its page.

`test/`: a generator of made-up survey files with blanks and the layout the paper describes, the tests, the planted errors, and the printed numbers of Tables 3, 4 and 5 (`test/targets.tsv`) with a comparer that is meant only for the authors' file.

## 4. How it was checked
On made-up files, by the building agent and then by a second agent that did not build it.
- Second check: the second agent wrote its own probit and marginal effects from the frozen choices and the paper, before reading this code. On the made-up file of 212 plants it gives the same Table 5 column 3 numbers to six decimals (3D-CAD 0.228251 (0.077611), new CNC 0.211109 (0.069606), N 170).
- The chain runs on a made-up file of 212 plants; the number of plants used in each column equals the number of complete rows counted apart, and counted again from the raw file without the chain's code (added at the second check).
- Table 5, column 3: an independent probit (own likelihood) and marginal effects computed by hand agree with the code to 0.0000005, standard errors included.
- Table 4: the median columns reach the exact minimum of the sum of absolute deviations (no larger than a second solver's) and the solution is a vertex; the least-squares column agrees with an independent computation to 0.0000005.
- On 5,000 made-up plants with effects chosen by us, every estimate is within 2 standard errors of the known value.
- Malformed files (a label spelled differently, a missing column, text in a number column, no file) stop the run.
- Seven planted errors were each caught: adoption counted from 1997, the CNC quality sign flipped, marginal effects as derivatives, three rows dropped in silence, the wrong answer coded as "catalog down", and two added at the second check (plants answering "same" dropped when the file is read; plants above 100 shopfloor workers dropped). The builder's tests missed the last two before the raw-file count was added.
- A run from a clean copy gives identical outputs.

## 5. What it does not do
It computes no number of the study: the authors' survey is not public, and made-up data give no result. It does not cover the case study of one plant (Table 1), the Census entry and exit models (Table 6) or the models of HR practices and skills (Tables 7 and 8). Standard errors of the median regressions use a kernel density estimate, computed at the solution of statsmodels' iterative fit, and may differ from those of Stata's qreg in the second digit.

## 6. Choices the paper does not state
Each is a switch in `code/settings.py`, listed in `out/choices.tsv`.
- Adoption window: 1998 to 2002 (pages 24 and 25 speak of adoption "after 1997"); 1997 to 2002 is the alternative.
- Sign of CNC quality: the fall in the log number of machines on the main product (pages 20 and 21 fix the sign).
- Production times: log change, as in equation (7); the heading of Table 4 says "percentage change". Zero times are dropped.
- Plants with zero CNC machines on the main product in 1997 or 2002 have no log change in machines and leave Table 4.
- New CNC machine: at least one CNC machine less than five years old (page 16).
- Age of plant: five dummies, bands of 10 years from 10 to 50 and over (the paper gives no bands).
- Shopfloor workers in levels; union as a dummy.
- Table 5: one common sample for all columns (N is 182 in every column).
- Marginal effects at the mean, discrete change for 0/1 regressors (the rule of Stata's dprobit).
- Median regression: the exact minimum; when the minimum is not unique, the run says so, since the printed digits may then rest on one of several equal fits.

## 7. How to get the data
The survey answers belong to the authors (the survey was run by the Office for Survey Research of Michigan State University in 2002 and 2003). They are not public; only the authors can give access. Nothing was obtained. The repository holds no data.

## 8. How to run it
Python 3.11 with numpy 1.26, pandas 2.2, scipy 1.13 and statsmodels 0.14. From the folder `improved/`:
- `python3 test/make_fake.py test/fake212 212 11` writes the made-up example file of 212 plants (not kept in the repository).
- `python3 code/run_all.py <inputs folder> [<out folder>]` with `survey.csv` (and `columns.tsv` if the column names differ).
- `python3 -I test/run_tests.py` and `python3 -I test/plant.py` for the tests.
- `python3 -I test/compare.py <out folder> --targets test/targets.tsv`, only for outputs from the authors' file.

## 9. Files
`code/` (run_all.py, chain.py, settings.py, columns-template.tsv), `test/` (make_fake.py, run_tests.py, plant.py, compare.py, targets.tsv, RESULTS.txt), `inputs/` (README.txt and SOURCES.tsv; no data), `out/` (outputs from the made-up example written by `test/make_fake.py`, marked as such), `log/frozen.txt` (the choices, written before any code ran). Nothing of the authors is included.
