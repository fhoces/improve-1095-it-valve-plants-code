"""Compare an out/ folder made from the authors' survey file with the printed numbers (test/targets.tsv). Only for real data:
made-up files give no number of the study.

    python3 -I test/compare.py <out folder> --targets test/targets.tsv

Match rule (log/frozen.txt): N first; then within 4 percent, same sign, and rounding to the printed digits; SE beside it.
"""
import argparse
import decimal

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--targets", required=True)
a = ap.parse_args()
T = pd.read_csv(a.targets, sep="\t", dtype=str, keep_default_na=False)
ours = pd.concat([pd.read_csv(f"{a.out}/{f}.tsv", sep="\t") for f in ("table4", "table5")]).set_index("name")
desc = pd.read_csv(f"{a.out}/descriptives.tsv", sep="\t").set_index("name")
for _, t in T.iterrows():
    if t["name"] in ours.index:
        o = ours.loc[t["name"]]
        val, se, n = o.estimate, o.se, int(o.n)
    else:
        o = desc.loc[t["name"]]
        val, se, n = o.value, float("nan"), int(o.n)
    p = float(t.printed)
    digits = -decimal.Decimal(t.printed).as_tuple().exponent
    n_ok = t.printed_n == "" or int(t.printed_n) == n
    match = n_ok and (val * p > 0) and abs(val - p) <= 0.04 * abs(p) and round(val, digits) == round(p, digits)
    print(f"{'match' if match else 'MISS '}  {t['name']}: ours {val:.{digits}f} ({se:.3f}) N {n}; printed {t.printed} ({t.printed_se}) "
          f"N {t.printed_n or '-'}  [{t.place}]")
