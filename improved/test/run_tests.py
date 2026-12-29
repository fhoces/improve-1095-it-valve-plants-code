"""Tests of our code on made-up files. Made-up data give no number of the study.

    python3 -I test/run_tests.py [--code <code folder>] [--work <scratch folder>]

Each test prints PASS or FAIL. Exit status 1 if any fails. test/plant.py runs this on planted copies of the code.
"""
import argparse
import importlib
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd
from scipy import optimize, stats
import statsmodels.api as sm

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--code", default=os.path.join(os.path.dirname(HERE), "code"))
ap.add_argument("--work", default=None)
a = ap.parse_args()
sys.path.insert(0, a.code)
sys.path.insert(0, HERE)
chain = importlib.import_module("chain")
S = importlib.import_module("settings")
import make_fake  # noqa: E402

work = a.work or tempfile.mkdtemp(prefix="t1095-")
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")


def run(inputs, out):
    return subprocess.run([sys.executable, "-I", os.path.join(a.code, "run_all.py"), inputs, out],
                          capture_output=True, text=True)


# ---- T1: the chain runs on a made-up file of 212 plants and its N checks pass
f212 = os.path.join(work, "fake212")
os.makedirs(f212 + "_in", exist_ok=True)
make_fake.make(212, 11).to_csv(os.path.join(f212 + "_in", "survey.csv"), index=False)
r = run(f212 + "_in", f212)
txt = open(os.path.join(f212, "checks.txt")).read() if r.returncode == 0 else r.stderr
check("T1 run on 212 made-up plants, N checks", r.returncode == 0 and "FAILED" not in txt, txt.splitlines()[1] if r.returncode == 0 else txt)

# built data for independent computations
raw = chain.load(os.path.join(f212 + "_in", "survey.csv"))
d, controls = chain.build(raw)
t4 = pd.read_csv(os.path.join(f212, "table4.tsv"), sep="\t").set_index("name")
t5 = pd.read_csv(os.path.join(f212, "table5.tsv"), sep="\t").set_index("name")


# ---- T2: independent probit (own likelihood, scipy) and marginal effects at the mean by hand, Table 5 column 3
def own_probit(y, X):
    def nll(b):
        xb = X @ b
        return -(y * stats.norm.logcdf(xb) + (1 - y) * stats.norm.logcdf(-xb)).sum()

    def grad(b):
        xb = X @ b
        lam = np.where(y == 1, np.exp(stats.norm.logpdf(xb) - stats.norm.logcdf(xb)),
                       -np.exp(stats.norm.logpdf(xb) - stats.norm.logcdf(-xb)))
        return -(X.T @ lam)
    b = optimize.minimize(nll, np.zeros(X.shape[1]), jac=grad, method="BFGS", options={"gtol": 1e-11}).x
    xb = X @ b
    q = 2 * y - 1
    lam = q * np.exp(stats.norm.logpdf(q * xb) - stats.norm.logcdf(q * xb))
    w = lam * (lam + xb)
    V = np.linalg.inv((X * w[:, None]).T @ X)
    return b, V


its = ["new_cad3d", "new_cnc", "new_fms", "new_sensors"]
sub = d[["catalog_down"] + its + controls].dropna()
y = sub.catalog_down.values
X = np.column_stack([np.ones(len(sub))] + [sub[c].values for c in its + controls])
b, V = own_probit(y, X)
xbar = X.mean(axis=0)


def me_discrete(beta, j):
    x1, x0 = xbar.copy(), xbar.copy()
    x1[j], x0[j] = 1, 0
    return stats.norm.cdf(x1 @ beta) - stats.norm.cdf(x0 @ beta)


worst = 0
for j, v in enumerate(its, start=1):
    me = me_discrete(b, j)
    g = np.array([(me_discrete(b + h, j) - me_discrete(b - h, j)) / 2e-7 for h in np.eye(len(b)) * 1e-7])
    se = np.sqrt(g @ V @ g)
    ours = t5.loc[f"table5_col3_{v}"]
    worst = max(worst, abs(ours.estimate - me), abs(ours.se - se))
check("T2 Table 5 col 3: own probit and discrete marginal effects agree (< 0.000005)", worst < 5e-6, f"largest gap {worst:.2e}")

# ---- T3: Table 4. Median columns: our sum of absolute deviations is no larger than that of an independent solver
#      (statsmodels' iterative reweighting) and the solution is a vertex (at least as many zero residuals as coefficients).
#      Least-squares column: own least squares agree (< 0.000005).
notes, ok = [], True
for k, (t, method) in enumerate(S.TABLE4, start=1):
    sub = d[["d_" + t] + S.TABLE4_IT + controls].dropna()
    yy = sub["d_" + t].values
    XX = np.column_stack([np.ones(len(sub))] + [sub[c].values for c in S.TABLE4_IT + controls])
    if method == "median":
        full = chain.lad(yy, XX)  # the full vector; its IT part must equal what the run wrote
        ours_it = np.array([t4.loc[f"table4_col{k}_{v}"].estimate for v in S.TABLE4_IT])
        same_it = np.abs(full[1:1 + len(S.TABLE4_IT)] - ours_it).max() < 5e-6
        irls = sm.QuantReg(yy, XX).fit(q=0.5, max_iter=20000, p_tol=1e-10).params
        sad_ours, sad_irls = np.abs(yy - XX @ full).sum(), np.abs(yy - XX @ irls).sum()
        zeros = int((np.abs(yy - XX @ full) < 1e-7).sum())
        good = same_it and sad_ours <= sad_irls + 1e-7 and zeros >= XX.shape[1]
        notes.append(f"col{k} SAD {sad_ours:.6f} vs {sad_irls:.6f}, zero residuals {zeros} of {XX.shape[1]} needed")
    else:
        bb = np.linalg.lstsq(XX, yy, rcond=None)[0]
        gap = max(abs(t4.loc[f"table4_col{k}_{v}"].estimate - bb[j]) for j, v in enumerate(S.TABLE4_IT, start=1))
        good = gap < 5e-6
        notes.append(f"col{k} OLS gap {gap:.1e}")
    ok = ok and good
check("T3 Table 4: median columns at the exact minimum, least squares agree", ok, "; ".join(notes))

# ---- T8 (added at the second check): N counted from the raw file, without chain.py, so that a row filter inside the
#      code (at load or at build) is caught. Coding of log/frozen.txt; a plant counts when every variable of the column is known.
rawcsv = pd.read_csv(os.path.join(f212 + "_in", "survey.csv"))


def known_item(it):
    h, yr = rawcsv[it], rawcsv[it + "_year"]
    return (h == 0) | ((h == 1) & yr.notna())


ctrl_ok = rawcsv.plant_age.notna() & rawcsv.shopfloor_workers.notna() & rawcsv.union.notna()
n5 = int((rawcsv.pctcat_dir.notna() & known_item("cad3d") & rawcsv.cnc_lt5.notna() & known_item("fms")
          & known_item("sensors") & ctrl_ok).sum())
it4 = known_item("fms") & known_item("sensors") & known_item("techtrain") & known_item("teams") & ctrl_ok \
    & (rawcsv.ncnc_97 > 0) & (rawcsv.ncnc_02 > 0)
n4 = [int((it4 & (rawcsv[t + "_97"] > 0) & (rawcsv[t + "_02"] > 0)).sum()) for t, _ in S.TABLE4]
used5 = int(t5.loc["table5_col3_new_cad3d"].n)
used4 = [int(t4.loc[f"table4_col{k}_cnc_quality"].n) for k in (1, 2, 3)]
in_file = "plants in the file: %d" % len(rawcsv) in (open(os.path.join(f212, "checks.txt")).read() if r.returncode == 0 else "")
check("T8 N from the raw file: Table 5 and Table 4 columns, plants in the file", used5 == n5 and used4 == n4 and in_file,
      f"Table 5 {used5} vs {n5}; Table 4 {used4} vs {n4}; file rows {len(rawcsv)}")

# ---- T4: adoption coding on a hand table (rule of log/frozen.txt, choice 1)
has = pd.Series([1, 1, 1, 1, 0, 1, np.nan, 1])
yr = pd.Series([1998, 2002, 1997, 1985, np.nan, np.nan, np.nan, 2003])
want = [1, 1, 0, 0, 0, np.nan, np.nan, 0]
got = chain.adopted(has, yr).tolist()
check("T4 adoption coding 1998-2002 on a hand table", all((g == w) or (np.isnan(g) and np.isnan(w)) for g, w in zip(got, want)),
      f"got {got}")

# ---- T5: recovery of our own known effects on 5,000 made-up plants
f5k = os.path.join(work, "fake5000")
os.makedirs(f5k + "_in", exist_ok=True)
make_fake.make(5000, 7).to_csv(os.path.join(f5k + "_in", "survey.csv"), index=False)
r = run(f5k + "_in", f5k)
if r.returncode != 0:
    check("T5 recovery at n 5,000", False, r.stderr[-300:])
else:
    T4 = pd.read_csv(os.path.join(f5k, "table4.tsv"), sep="\t").set_index("name")
    T5 = pd.read_csv(os.path.join(f5k, "table5.tsv"), sep="\t").set_index("name")
    zs = []
    for k, (t, _) in enumerate(S.TABLE4, start=1):
        for v in S.TABLE4_IT:
            row = T4.loc[f"table4_col{k}_{v}"]
            zs.append((f"t4 {t} {v}", (row.estimate - make_fake.TRUE[t][v]) / row.se))
    raw5 = chain.load(os.path.join(f5k + "_in", "survey.csv"))
    d5, c5 = chain.build(raw5)
    s5 = d5[["catalog_down"] + its + c5 + ["plant_age", "shopfloor_workers"]].dropna()
    P = make_fake.TRUE["probit"]
    base = P["const"] + 0.002 * s5.plant_age.mean() + 0.0005 * s5.shopfloor_workers.mean()
    base_x = base + sum(P[v] * s5[v].mean() for v in its)
    for v in its:
        rest = base_x - P[v] * s5[v].mean()
        true_me = stats.norm.cdf(rest + P[v]) - stats.norm.cdf(rest)
        row = T5.loc[f"table5_col3_{v}"]
        zs.append((f"t5 {v}", (row.estimate - true_me) / row.se))
    bad = [(n, round(z, 1)) for n, z in zs if abs(z) > 3]
    check("T5 recovery of known effects at n 5,000 (each within 3 SE)", not bad,
          f"worst {max(abs(z) for _, z in zs):.2f} SE" + (f"; off: {bad}" if bad else ""))

# ---- T6: file errors must stop the run with a message
for label, change in (("label 'Decreased'", lambda x: x.assign(pctcat_dir=x.pctcat_dir.replace("decreased", "Decreased"))),
                      ("column teams_year missing", lambda x: x.drop(columns=["teams_year"])),
                      ("text in a number column", lambda x: x.assign(setup_97=x.setup_97.astype(str).replace("", "n/a")))):
    fin = os.path.join(work, "bad_" + str(abs(hash(label)) % 10 ** 6))
    os.makedirs(fin, exist_ok=True)
    change(pd.read_csv(os.path.join(f212 + "_in", "survey.csv"), dtype=str, keep_default_na=False)).to_csv(
        os.path.join(fin, "survey.csv"), index=False)
    r = run(fin, fin + "_out")
    check(f"T6 stop on {label}", r.returncode != 0 and "STOP" in r.stderr, r.stderr.strip()[:90])

# ---- T7: a missing input stops with a message
r = run(os.path.join(work, "nothing_here"), os.path.join(work, "x"))
check("T7 stop when survey.csv is missing", r.returncode != 0 and "STOP" in r.stderr, r.stderr.strip()[:60])

npass = sum(ok for _, ok in results)
print(f"{npass} of {len(results)} passed")
if a.work is None:
    shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if npass == len(results) else 1)
