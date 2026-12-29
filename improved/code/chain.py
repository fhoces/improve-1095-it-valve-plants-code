"""From the plant survey file to Tables 3 (parts), 4 and 5 of Bartel, Ichniowski and Shaw (NBER WP 11773, 2005).

Our code, written from the paper. It has never run on the authors' data, which are not published.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import optimize

import settings as S

NEEDED = ["plant_id", "setup_97", "setup_02", "run_97", "run_02", "insp_97", "insp_02", "ncnc_97", "ncnc_02",
          "cnc_lt5", "cnc_5to10", "cnc_gt10", "fms", "fms_year", "sensors", "sensors_year", "cad3d", "cad3d_year",
          "techtrain", "techtrain_year", "teams", "teams_year", "pctcat_97", "pctcat_02", "pctcat_dir",
          "plant_age", "shopfloor_workers", "union"]
ITEMS = ["fms", "sensors", "cad3d", "techtrain", "teams"]


class Stop(Exception):
    pass


def load(path, colmap=None):
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    if colmap:
        df = df.rename(columns={theirs: ours for ours, theirs in colmap.items()})
    missing = [c for c in NEEDED if c not in df.columns]
    if missing:
        raise Stop("columns missing from the survey file: " + ", ".join(missing))
    out = pd.DataFrame({"plant_id": df["plant_id"]})
    for c in NEEDED:
        if c in ("plant_id", "pctcat_dir"):
            continue
        s = df[c].str.strip()
        bad = s[(s != "") & pd.to_numeric(s, errors="coerce").isna()]
        if len(bad):
            raise Stop(f"column {c}: values that are not numbers, e.g. {bad.iloc[0]!r}")
        out[c] = pd.to_numeric(s.replace("", np.nan))
    lab = df["pctcat_dir"].str.strip()
    allowed = {S.CATALOG_DOWN, *S.CATALOG_OTHER, ""}
    odd = sorted(set(lab) - allowed)
    if odd:
        raise Stop(f"pctcat_dir has labels outside {sorted(allowed - {''})}: {odd}")
    out["pctcat_dir"] = lab.replace("", np.nan)
    if out["plant_id"].duplicated().any():
        raise Stop("plant_id is not unique")
    for c in ITEMS + ["union"]:
        if not out[c].dropna().isin([0, 1]).all():
            raise Stop(f"column {c} must be 1, 0 or blank")
    return out


def adopted(has, year):
    """1 if the plant has the item and adopted it inside the window, 0 if it does not have it or adopted it outside, NaN if unknown."""
    lo, hi = S.ADOPT_WINDOW
    r = pd.Series(np.nan, index=has.index)
    r[has == 0] = 0
    inside = (has == 1) & year.between(lo, hi)
    outside = (has == 1) & year.notna() & ~year.between(lo, hi)
    r[inside] = 1
    r[outside] = 0
    return r


def build(raw):
    d = raw.copy()
    for it in ITEMS:
        d["new_" + it] = adopted(d[it], d[it + "_year"])
    ok = (d.ncnc_97 > 0) & (d.ncnc_02 > 0)
    lq = np.log(d.ncnc_97.where(ok)) - np.log(d.ncnc_02.where(ok))
    d["cnc_quality"] = lq if S.CNC_QUALITY == "ln97_minus_ln02" else -lq
    d["ln_cnc_change"] = -lq
    for t in ("setup", "run", "insp"):
        a, b = d[t + "_97"], d[t + "_02"]
        okt = (a > 0) & (b > 0)
        if S.TIME_CHANGE == "log":
            d["d_" + t] = np.log(b.where(okt)) - np.log(a.where(okt))
        else:
            d["d_" + t] = ((b - a) / a).where(okt)
    d["new_cnc"] = np.where(d.cnc_lt5.isna(), np.nan, (d.cnc_lt5 >= S.NEW_CNC_MIN).astype(float))
    d["catalog_down"] = np.where(d.pctcat_dir.isna(), np.nan, (d.pctcat_dir == S.CATALOG_DOWN).astype(float))
    d["catalog_up"] = np.where(d.pctcat_dir.isna(), np.nan, (d.pctcat_dir == "increased").astype(float))
    controls = []
    if S.AGE_CONTROLS == "dummies":
        edges = list(S.AGE_EDGES) + [np.inf]
        for lo, hi in zip(edges[:-1], edges[1:]):
            name = f"age_{lo}_{'up' if hi == np.inf else int(hi) - 1}"
            d[name] = np.where(d.plant_age.isna(), np.nan, d.plant_age.between(lo, hi - 1e-9).astype(float))
            controls.append(name)
    else:
        controls.append("plant_age")
    d["workers"] = d.shopfloor_workers if S.WORKERS == "level" else np.log(d.shopfloor_workers.where(d.shopfloor_workers > 0))
    controls += ["workers", "union"]
    return d, controls


def descriptives(d):
    rows = []
    for it in ITEMS:
        s = d["new_" + it].dropna()
        rows.append(("table3_A_adopt_" + it, s.mean(), len(s)))
    s = d.new_cnc.dropna()
    rows.append(("table3_A_new_cnc", s.mean(), len(s)))
    s = d.ln_cnc_change.dropna()
    rows.append(("table3_B_logchange_cnc", s.mean(), len(s)))
    for t in ("setup", "run", "insp"):
        s = d["d_" + t].dropna()
        rows.append((f"table3_C_change_{t}", s.mean(), len(s)))
    for name, col in (("table3_D_catalog_fell", "catalog_down"), ("table3_D_catalog_rose", "catalog_up")):
        s = d[col].dropna()
        rows.append((name, s.mean(), len(s)))
    return pd.DataFrame(rows, columns=["name", "value", "n"])


def table4(d, controls):
    rows = []
    for k, (t, method) in enumerate(S.TABLE4, start=1):
        cols = ["d_" + t] + S.TABLE4_IT + controls
        sub = d[cols].dropna()
        y, X = sub["d_" + t], sm.add_constant(sub[S.TABLE4_IT + controls], has_constant="add")
        unique = ""
        if method == "median":
            # exact minimum of the sum of absolute deviations (a vertex, as Stata's qreg returns), by linear programming
            beta = lad(y.values, X.values)
            # standard errors from statsmodels' iid formula (kernel density of residuals, Hall-Sheather bandwidth)
            r = sm.QuantReg(y, X).fit(q=0.5, vcov=S.QREG_VCOV, bandwidth=S.QREG_BANDWIDTH, max_iter=5000)
            params, bse = pd.Series(beta, index=X.columns), r.bse
            sad = np.abs(y.values - X.values @ beta).sum()
            # pseudo R2 as Stata's qreg reports it: 1 - sum of absolute deviations / those about the raw median
            fit = 1 - sad / np.abs(y - y.median()).sum()
            # a second minimiser with the same objective and other coefficients means the solution is not unique
            same = abs(np.abs(r.resid).sum() - sad) < 1e-5
            unique = "no" if same and np.abs(r.params.values - beta).max() > 1e-4 else "yes"
        else:
            r = sm.OLS(y, X).fit()
            params, bse, fit = r.params, r.bse, r.rsquared
        for v in S.TABLE4_IT:
            rows.append((f"table4_col{k}_{v}", params[v], bse[v], len(sub), fit, unique))
    return pd.DataFrame(rows, columns=["name", "estimate", "se", "n", "fit", "lad_unique"])


def lad(y, X):
    n, k = X.shape
    c = np.r_[np.zeros(k), np.ones(2 * n)]
    A = np.hstack([X, np.eye(n), -np.eye(n)])
    r = optimize.linprog(c, A_eq=A, b_eq=y, bounds=[(None, None)] * k + [(0, None)] * (2 * n), method="highs-ds")
    if r.status != 0:
        raise Stop("median regression: linear program did not solve: " + r.message)
    return r.x[:k]


def table5(d, controls):
    full = S.TABLE5_COLS[-1]
    common = d[["catalog_down"] + full + controls].dropna().index
    rows = []
    for k, its in enumerate(S.TABLE5_COLS, start=1):
        cols = ["catalog_down"] + its + controls
        sub = d.loc[common, cols] if S.TABLE5_SAMPLE == "common" else d[cols].dropna()
        y, X = sub["catalog_down"], sm.add_constant(sub[its + controls], has_constant="add")
        r = sm.Probit(y, X).fit(disp=0, method="newton", maxiter=200)
        me = r.get_margeff(at="mean", method="dydx", dummy=(S.PROBIT_ME == "discrete"))
        names = list(X.columns[1:])
        for v in its:
            i = names.index(v)
            rows.append((f"table5_col{k}_{v}", me.margeff[i], me.margeff_se[i], len(sub), r.prsquared))
        rows.append((f"table5_col{k}_dep_mean", y.mean(), np.nan, len(sub), r.prsquared))
    return pd.DataFrame(rows, columns=["name", "estimate", "se", "n", "fit"])


def complete_counts(d, controls):
    """Rows complete for each column, counted directly: the N check of out/checks.txt."""
    out = {}
    for k, (t, _) in enumerate(S.TABLE4, start=1):
        out[f"table4_col{k}"] = int(d[["d_" + t] + S.TABLE4_IT + controls].notna().all(axis=1).sum())
    out["table5"] = int(d[["catalog_down"] + S.TABLE5_COLS[-1] + controls].notna().all(axis=1).sum())
    return out
