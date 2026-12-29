# Bartel, Ichniowski and Shaw (2005): code written from the paper

The authors published no code and no data. This folder holds code written from the paper for Tables 4 and 5, ready to run on the
authors' plant survey, and tests on made-up files. What was done, how it was checked and every open choice: see
[../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/settings.py`: every choice the paper leaves open, one named switch each, with its page.
- `code/chain.py`, `code/run_all.py`: from the survey file to the tables; `out/` holds their outputs on the made-up example.
- `test/`: the generator of made-up files, the tests, the planted errors, and the printed numbers of Tables 3 to 5 (`targets.tsv`), read only by
  `compare.py` for outputs made from the authors' file.
- `log/frozen.txt`: the choices and the match rule, written before any code ran.
