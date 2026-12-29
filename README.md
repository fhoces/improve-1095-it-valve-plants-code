# Improvement of "How Does Information Technology Affect Productivity? Plant-Level Comparisons of Product Innovation, Process Improvement, and Worker Skills" (Bartel, Ichniowski and Shaw)

NBER Working Paper 11773, November 2005 (journal version 2007).

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, that goes from a plant survey file shaped as the paper describes to Table 5 (probits of "percent catalog down" on new
3D-CAD and new CNC machines) and Table 4 (median and least-squares models of production times), with tests on made-up files. The code has never
run on the authors' data. Everything is in `improved/`. It holds none of the authors' materials and no data.

## Where to get the original materials

- **The paper**: https://www.nber.org/papers/w11773. The authors published no code and no data for it. Section 2 of the report lists the places
  searched.
- **The survey of 212 valve-making plants** (telephone interviews, 2002 and 2003, with recall answers for 1997): the authors' own data, not
  public. Only the authors can give access.

## Running

Python 3 with numpy, pandas, scipy and statsmodels. From `improved/`:

    python3 test/make_fake.py test/fake212 212 11       # a made-up file of 212 plants (no number of the study)
    python3 code/run_all.py test/fake212 out             # the chain: Tables 3 (parts), 4 and 5
    python3 -I test/run_tests.py                         # tests on made-up files, about 15 seconds
    python3 -I test/plant.py                             # planted errors, each must be caught

With the authors' file: put it in `inputs/` as `survey.csv` (and `columns.tsv`, see `code/columns-template.tsv`), run
`python3 code/run_all.py inputs out`, then `python3 -I test/compare.py out --targets test/targets.tsv`.
