"""One command for the whole chain.

    python3 code/run_all.py <inputs folder> [<out folder>]

The inputs folder holds survey.csv (one row per plant, the authors' survey answers) and, if the authors' column names differ from ours,
columns.tsv (two columns: ours, theirs; see code/columns-template.tsv). The out folder defaults to out/ next to code/.
Writes descriptives.tsv, table4.tsv, table5.tsv, checks.txt and choices.tsv. No number of the paper is held here.
"""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chain  # noqa: E402
import settings as S  # noqa: E402


def main(inputs, out):
    survey = os.path.join(inputs, "survey.csv")
    if not os.path.isfile(survey):
        sys.exit(f"STOP: no survey.csv in {inputs}. The survey answers of the authors are not published; see inputs/README.txt.")
    colmap = None
    cm = os.path.join(inputs, "columns.tsv")
    if os.path.isfile(cm):
        t = pd.read_csv(cm, sep="\t", dtype=str).dropna()
        colmap = dict(zip(t["ours"], t["theirs"]))
    try:
        raw = chain.load(survey, colmap)
    except chain.Stop as e:
        sys.exit(f"STOP: {e}")
    d, controls = chain.build(raw)
    os.makedirs(out, exist_ok=True)
    desc = chain.descriptives(d)
    t4 = chain.table4(d, controls)
    t5 = chain.table5(d, controls)
    for name, df in (("descriptives", desc), ("table4", t4), ("table5", t5)):
        df.to_csv(os.path.join(out, name + ".tsv"), sep="\t", index=False, float_format="%.6f")

    counts = chain.complete_counts(d, controls)
    lines = [f"plants in the file: {len(raw)}"]
    for k in (1, 2, 3):
        n_used = int(t4[t4.name.str.startswith(f"table4_col{k}_")].n.iloc[0])
        c = counts[f"table4_col{k}"]
        lines.append(f"Table 4 column {k}: N used {n_used}, complete rows counted {c}: {'passed' if n_used == c else 'FAILED'}")
    for k in (1, 2, 3):
        n_used = int(t5[t5.name.str.startswith(f"table5_col{k}_")].n.iloc[0])
        c = counts["table5"]
        ok = n_used == c if S.TABLE5_SAMPLE == "common" else True
        lines.append(f"Table 5 column {k}: N used {n_used}, complete rows of column 3 {c}: {'passed' if ok else 'FAILED'}")
    for k in (1, 2):
        u = t4[t4.name.str.startswith(f"table4_col{k}_")].lad_unique.iloc[0]
        lines.append(f"Table 4 column {k}: median regression solution unique: {u}"
                     + ("" if u == "yes" else " (another set of coefficients gives the same fit: printed digits may differ)"))
    lines.append("No printed number is compared here: the authors' data are not published (made-up files give no number of the study).")
    with open(os.path.join(out, "checks.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")

    choices = [
        ("ADOPT_WINDOW", f"{S.ADOPT_WINDOW[0]}-{S.ADOPT_WINDOW[1]}", "Tables 4 and 5 ('97-02'); pages 24-25 ('after 1997')"),
        ("CNC_QUALITY", S.CNC_QUALITY, "Table 4; pages 20-21 (a fall in machines read as a reduction in setup time)"),
        ("TIME_CHANGE", S.TIME_CHANGE, "equation (7), pages 19-20; Table 4 heading says percentage change"),
        ("NEW_CNC_MIN", str(S.NEW_CNC_MIN), "page 16 (machines less than 5 years old, 'newcnc'); Table 5"),
        ("CATALOG_DOWN", S.CATALOG_DOWN, "page 27; Table 5 note b"),
        ("AGE_CONTROLS", f"{S.AGE_CONTROLS} {S.AGE_EDGES}", "Table 4 note a ('five age dummies', bands not given); Table 5 note a"),
        ("WORKERS", S.WORKERS, "notes of Tables 4 and 5 ('number of shopfloor workers')"),
        ("TABLE5_SAMPLE", S.TABLE5_SAMPLE, "Table 5 (the same N printed in every column)"),
        ("PROBIT_ME", S.PROBIT_ME, "Table 5 note b ('probit evaluated at the mean')"),
        ("QREG_VCOV", f"{S.QREG_VCOV} {S.QREG_BANDWIDTH}", "Table 4 note (median regression); kind of standard error not stated"),
        ("BLANK_OR_ZERO_TIME", "dropped from that column", "equation (7): log of a zero time is undefined"),
        ("ZERO_CNC_MACHINES", "dropped from Table 4", "pages 16 and 20: log change in machines undefined at zero; not stated"),
        ("TABLE3_LOG_CHANGE", "mean of plant log changes", "Table 3 panels B to D; not stated"),
    ]
    pd.DataFrame(choices, columns=["switch", "value", "place_in_paper"]).to_csv(
        os.path.join(out, "choices.tsv"), sep="\t", index=False)
    print("\n".join(lines))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python3 code/run_all.py <inputs folder> [<out folder>]")
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(HERE), "out"))
