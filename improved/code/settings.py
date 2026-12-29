"""Every choice the paper leaves open, one switch each, with its place in the paper.

Paper: Bartel, Ichniowski and Shaw, "How Does Information Technology Really Affect Productivity?", NBER Working Paper 11773
(November 2005). Pages are the printed page numbers of the working paper.
"""

# 1. Window of "Introduced ... 97-02" (Tables 4 and 5). Pages 24-25 speak of adoption "after 1997". Alternative: (1997, 2002).
ADOPT_WINDOW = (1998, 2002)

# 2. "Log(Increase CNC Quality) 97-02" (Table 4). Pages 20-21: the median fall in ln(machines) times the column 1 coefficient
#    is read as a "reduction in setup time", so a fall in machines is a positive regressor.
#    Plants with zero (or blank) CNC machines on the main product in 1997 or 2002 have no log change and leave Table 4.
#    "ln97_minus_ln02" (default) or "ln02_minus_ln97".
CNC_QUALITY = "ln97_minus_ln02"

# 3. Dependent variables of Table 4. Equation (7), page 19, and page 20 say log change; the table heading says percentage change.
#    "log" (default) or "pct". Zero or blank times drop the plant from that column.
TIME_CHANGE = "log"

# 4. "Bought New CNC Machine, 97-02" (Table 5): CNC machines less than 5 years old ("newcnc", page 16) above zero.
NEW_CNC_MIN = 1

# 5. "Percent catalog down" (page 27, Table 5 note b): label of the answer that codes 1. Other allowed labels code 0.
CATALOG_DOWN = "decreased"
CATALOG_OTHER = ("increased", "same")

# 6. "five age dummies" (Table 4 note a), bands not given. Lower edges of the five dummy bands; under the first edge is omitted.
#    "dummies" (default) or "linear".
AGE_CONTROLS = "dummies"
AGE_EDGES = (10, 20, 30, 40, 50)

# 7. "number of shopfloor workers" (notes of Tables 4 and 5). "level" (default) or "log".
WORKERS = "level"

# 8. Table 5 sample: one common sample, complete for column 3 (the same N is printed in all columns). "common" (default) or "listwise".
TABLE5_SAMPLE = "common"

# 9. "probit evaluated at the mean" (Table 5 note b): 0/1 regressors as the discrete change at the means of the others
#    (Stata's dprobit rule). "discrete" (default) or "derivative".
PROBIT_ME = "discrete"

# 10. Median regression standard errors: iid, kernel density of residuals, Hall-Sheather bandwidth.
QREG_VCOV = "iid"
QREG_BANDWIDTH = "hsheather"

# Methods by column of Table 4 (note: "Columns 1 and 2 use median regression; column 3 uses least squares").
TABLE4 = [("setup", "median"), ("run", "median"), ("insp", "ols")]
TABLE4_IT = ["cnc_quality", "new_fms", "new_sensors", "new_techtrain", "new_teams"]
TABLE5_COLS = [["new_cad3d"], ["new_cad3d", "new_cnc"], ["new_cad3d", "new_cnc", "new_fms", "new_sensors"]]
