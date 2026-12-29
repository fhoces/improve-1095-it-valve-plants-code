"""Made-up survey files shaped as the paper describes the survey (pages 14-16, Table 3 notes): one row per plant, blanks where
plants did not answer, 1997 percent catalog mostly blank, some zero inspection times, adoption years from the 1970s to 2002.
The effects below are our own round numbers, chosen to test recovery. They are not the authors' estimates.

    python3 test/make_fake.py <out folder> <n plants> <seed>
"""
import os
import sys

import numpy as np
import pandas as pd

TRUE = {  # our own values for the recovery test
    "setup": {"cnc_quality": -0.8, "new_fms": -0.2, "new_sensors": 0.0, "new_techtrain": -0.5, "new_teams": 0.0},
    "run": {"cnc_quality": -0.4, "new_fms": -0.2, "new_sensors": 0.0, "new_techtrain": -0.3, "new_teams": 0.0},
    "insp": {"cnc_quality": 0.0, "new_fms": 0.0, "new_sensors": -0.9, "new_techtrain": 0.0, "new_teams": 0.0},
    "probit": {"const": -1.2, "new_cad3d": 0.5, "new_cnc": 0.45, "new_fms": -0.6, "new_sensors": 0.0},
}
WINDOW = (1998, 2002)


def item(rng, n, p_have, p_new):
    """has (0/1) and year; among haves, a share p_new adopted 1998-2002, some in 1997 exactly, the rest earlier."""
    has = (rng.random(n) < p_have).astype(int)
    u = rng.random(n)
    year = np.where(u < p_new, rng.integers(1998, 2003, n),
                    np.where(u < p_new + 0.12, 1997, rng.integers(1975, 1997, n))).astype(float)
    year[has == 0] = np.nan
    new = ((has == 1) & (year >= WINDOW[0]) & (year <= WINDOW[1])).astype(int)
    return has, year, new


def make(n, seed):
    rng = np.random.default_rng(seed)
    d = pd.DataFrame({"plant_id": [f"P{i:04d}" for i in range(1, n + 1)]})
    news = {}
    for it, ph, pn in (("fms", 0.35, 0.45), ("sensors", 0.3, 0.45), ("cad3d", 0.75, 0.5),
                       ("techtrain", 0.7, 0.3), ("teams", 0.65, 0.45)):
        has, year, new = item(rng, n, ph, pn)
        d[it], d[it + "_year"], news[it] = has, year, new
    d["plant_age"] = rng.integers(3, 90, n)
    d["shopfloor_workers"] = np.round(np.exp(rng.normal(4.0, 0.8, n)))
    d["union"] = (rng.random(n) < 0.3).astype(int)
    age_eff = 0.002 * d.plant_age.values
    wk_eff = 0.0005 * d.shopfloor_workers.values
    # CNC machines on the main product; quality rises when machines fall
    n97 = rng.integers(1, 12, n)
    fall = rng.random(n) < 0.5
    n02 = np.where(fall, np.maximum(1, n97 - rng.integers(1, 4, n)), n97 + (rng.random(n) < 0.1))
    d["ncnc_97"], d["ncnc_02"] = n97, n02
    q = np.log(n97) - np.log(n02)
    # plant-wide CNC counts by age; a new CNC machine is one less than 5 years old
    newcnc = (rng.random(n) < 0.7 + 0.2 * fall).astype(int)
    d["cnc_lt5"] = newcnc * rng.integers(1, 6, n)
    d["cnc_5to10"] = rng.integers(0, 6, n)
    d["cnc_gt10"] = rng.integers(0, 8, n)
    X = {"cnc_quality": q, "new_fms": news["fms"], "new_sensors": news["sensors"],
         "new_techtrain": news["techtrain"], "new_teams": news["teams"]}
    for t, base97, sd in (("setup", 3.0, 0.9), ("run", 0.3, 0.9), ("insp", 0.2, 0.9)):
        t97 = np.exp(np.log(base97) + rng.normal(0, sd, n))
        dl = -0.1 + sum(TRUE[t][k] * X[k] for k in X) + age_eff + wk_eff + rng.laplace(0, 0.25, n)
        d[t + "_97"], d[t + "_02"] = np.round(t97, 4), np.round(t97 * np.exp(dl), 4)
    zero = rng.random(n) < 0.03
    d.loc[zero, "insp_02"] = 0.0
    P = TRUE["probit"]
    lat = (P["const"] + P["new_cad3d"] * news["cad3d"] + P["new_cnc"] * newcnc + P["new_fms"] * news["fms"]
           + P["new_sensors"] * news["sensors"] + age_eff + wk_eff + rng.normal(0, 1, n))
    down = lat > 0
    up = (~down) & (rng.random(n) < 0.17)
    d["pctcat_dir"] = np.where(down, "decreased", np.where(up, "increased", "same"))
    d["pctcat_02"] = rng.integers(0, 101, n)
    d["pctcat_97"] = np.where(d.pctcat_dir == "same", d.pctcat_02, np.clip(d.pctcat_02 + rng.integers(-20, 21, n), 0, 100))
    for it in ("fms", "sensors", "cad3d", "techtrain", "teams"):
        d[it + "_year"] = d[it + "_year"].astype("Int64")
    d = d.astype(object)
    # blanks, as in a telephone survey
    for cols, p in ((["setup_97", "setup_02"], 0.25), (["run_97", "run_02"], 0.28), (["insp_97", "insp_02"], 0.24),
                    (["pctcat_dir"], 0.13), (["pctcat_97"], 0.65), (["pctcat_02"], 0.07), (["cnc_lt5"], 0.04),
                    (["fms_year", "sensors_year"], 0.02), (["shopfloor_workers"], 0.03), (["ncnc_97", "ncnc_02"], 0.05)):
        m = rng.random(n) < p
        for c in cols:
            d.loc[m, c] = ""
    d = d.where(d.notna(), "")
    return d


if __name__ == "__main__":
    out, n, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    os.makedirs(out, exist_ok=True)
    make(n, seed).to_csv(os.path.join(out, "survey.csv"), index=False)
    print(f"wrote {out}/survey.csv, {n} plants")
