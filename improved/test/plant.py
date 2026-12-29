"""Planted errors: each makes a copy of code/, changes one line, runs test/run_tests.py on the copy, and expects the named test to fail.

    python3 -I test/plant.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(os.path.dirname(HERE), "code")
PLANTS = [
    ("a. adoption window counts 1997", "settings.py", "ADOPT_WINDOW = (1998, 2002)", "ADOPT_WINDOW = (1997, 2002)", "T4"),
    ("b. CNC quality sign flipped", "settings.py", 'CNC_QUALITY = "ln97_minus_ln02"', 'CNC_QUALITY = "ln02_minus_ln97"', "T5"),
    ("d. marginal effects as derivatives", "settings.py", 'PROBIT_ME = "discrete"', 'PROBIT_ME = "derivative"', "T2"),
    ("e. three rows dropped in silence", "chain.py", "        sub = d[cols].dropna()\n", "        sub = d[cols].dropna().iloc[3:]\n", "T1"),
    ("f. wrong answer coded as catalog down", "settings.py", 'CATALOG_DOWN = "decreased"\nCATALOG_OTHER = ("increased", "same")',
     'CATALOG_DOWN = "increased"\nCATALOG_OTHER = ("decreased", "same")', "T5"),
    ("g. plants answering 'same' dropped at load (second check)", "chain.py", '    out["pctcat_dir"] = lab.replace("", np.nan)\n',
     '    out["pctcat_dir"] = lab.replace("", np.nan)\n    out = out[out["pctcat_dir"] != "same"].reset_index(drop=True)\n', "T8"),
    ("h. plants above 100 shopfloor workers dropped at load (second check)", "chain.py", '    out["pctcat_dir"] = lab.replace("", np.nan)\n',
     '    out["pctcat_dir"] = lab.replace("", np.nan)\n    out = out[~(out["shopfloor_workers"] > 100)].reset_index(drop=True)\n', "T8"),
]
bad = 0
for label, fname, old, new, must in PLANTS:
    tmp = tempfile.mkdtemp(prefix="plant1095-")
    code = os.path.join(tmp, "code")
    shutil.copytree(CODE, code, ignore=shutil.ignore_patterns("__pycache__"))
    p = os.path.join(code, fname)
    s = open(p).read()
    assert s.count(old) == 1, f"plant text not found once: {label}"
    open(p, "w").write(s.replace(old, new))
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "run_tests.py"), "--code", code], capture_output=True, text=True)
    failed = [l.split()[1] for l in r.stdout.splitlines() if l.startswith("FAIL")]
    ok = must in failed
    bad += not ok
    print(f"{'CAUGHT' if ok else 'MISSED'}  {label}: failing tests {sorted(set(failed))}, expected {must}")
    shutil.rmtree(tmp, ignore_errors=True)
print(f"{len(PLANTS) - bad} of {len(PLANTS)} planted errors caught")
sys.exit(1 if bad else 0)
