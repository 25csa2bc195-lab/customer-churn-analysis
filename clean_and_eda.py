"""Reproducible data-quality audit, cleaning and EDA for a customer churn CSV.

Usage:  python clean_and_eda.py <input.csv> [output_dir]
Outputs: churn_cleaned.csv, quality_log.csv, data_quality_summary.md, charts/*.png
Every decision is written to the log, so the report is defensible.
"""
import sys, os, re
import numpy as np, pandas as pd

src = sys.argv[1] if len(sys.argv) > 1 else "churn_sample_dirty.csv"
out = sys.argv[2] if len(sys.argv) > 2 else "."
os.makedirs(f"{out}/charts", exist_ok=True)
log = []
def note(step, column, issue, action, count):
    log.append(dict(step=step, column=column, issue=issue, action=action, rows_affected=int(count)))

raw = pd.read_csv(src, dtype=str, keep_default_na=False)
df = raw.copy()
n_raw = len(df)

# ---------- 1. PROFILE (before) ----------
PLACEHOLDERS = {"", " ", "na", "n/a", "nan", "null", "none", "?", "-", "--"}
def is_missing(s): return s.astype(str).str.strip().str.lower().isin(PLACEHOLDERS)
profile_before = pd.DataFrame({
    "missing_or_placeholder": {c: int(is_missing(df[c]).sum()) for c in df.columns},
    "unique_values": {c: df[c].nunique() for c in df.columns},
})
dup_exact_before = int(df.duplicated().sum())

# ---------- 2. CLEAN ----------
# column names
df.columns = [re.sub(r"\W+", "_", c.strip().lower()).strip("_") for c in df.columns]
raw.columns = df.columns

# whitespace + placeholders -> NaN
for c in df.columns:
    df[c] = df[c].astype(str).str.strip()
    m = is_missing(df[c])
    if m.sum(): note("standardise", c, "placeholder/blank text", "converted to NaN", m.sum())
    df.loc[m, c] = np.nan

# numeric detection ($ , % stripped)
for c in df.columns:
    cleaned = df[c].astype(str).str.replace(r"[$,%₹]", "", regex=True)
    parsed = pd.to_numeric(cleaned, errors="coerce")
    ok = df[c].notna()
    if ok.sum() and parsed[ok].notna().mean() >= 0.9:
        sym = int((df[c].astype(str).str.contains(r"[$,%₹]") & ok).sum())
        bad = int((parsed.isna() & ok).sum())
        if sym: note("type", c, "currency/percent symbols in numbers", "stripped symbols, cast to numeric", sym)
        if bad: note("type", c, "non-numeric text in numeric column", "set to NaN", bad)
        df[c] = parsed

obj_cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]

# target column
target = next((c for c in df.columns if "churn" in c), None)
if target:
    mp = {"y": "Yes", "yes": "Yes", "1": "Yes", "true": "Yes", "n": "No", "no": "No", "0": "No", "false": "No"}
    before = df[target].copy()
    df[target] = df[target].astype(str).str.lower().map(mp).where(df[target].notna())
    note("standardise", target, "inconsistent labels (Y/N/yes/no...)", "mapped to Yes/No", (before != df[target]).sum())
    miss_t = df[target].isna().sum()
    if miss_t:
        df = df[df[target].notna()]
        note("missing", target, "missing target", "rows dropped (cannot impute label)", miss_t)

# categorical case/spacing
for c in [c for c in obj_cols if c != target and df[c].nunique() <= 20]:
    key = df[c].str.lower().str.strip()
    canon = df.groupby(key)[c].agg(lambda s: s.value_counts().index[0])
    new = key.map(canon)
    ch = int((new != df[c]).sum() - df[c].isna().sum())
    if ch > 0:
        note("standardise", c, "inconsistent casing/spacing", "mapped to most common spelling", ch)
    df[c] = new

# duplicates
d = df.duplicated().sum()
if d: note("duplicates", "all", "exact duplicate rows", "kept first occurrence", d); df = df.drop_duplicates()
idc = next((c for c in df.columns if c.endswith("id")), None)
if idc:
    d = df.duplicated(subset=[idc]).sum()
    if d: note("duplicates", idc, "repeated ID", "kept first occurrence", d); df = df.drop_duplicates(subset=[idc])

# impossible values (negatives in columns that are otherwise non-negative)
num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
for c in num_cols:
    neg = (df[c] < 0).sum()
    if neg: note("validity", c, "negative values (invalid)", "set to NaN then imputed", neg); df.loc[df[c] < 0, c] = np.nan
RULES = {"age": (0, 100)}
for c, (lo, hi) in RULES.items():
    if c in df:
        bad = ((df[c] < lo) | (df[c] > hi)).sum()
        if bad: note("validity", c, f"outside plausible range {lo}-{hi}", "set to NaN then imputed", bad)
        df.loc[(df[c] < lo) | (df[c] > hi), c] = np.nan

# outliers: IQR*3 flagged, not removed (could be real)
for c in num_cols:
    q1, q3 = df[c].quantile([.25, .75]); iqr = q3 - q1
    flag = (df[c] < q1 - 3 * iqr) | (df[c] > q3 + 3 * iqr)
    if flag.sum() and iqr > 0:
        df[f"{c}_outlier_flag"] = flag.astype(int)
        note("outliers", c, "extreme values (3x IQR)", "kept, flagged in *_outlier_flag column", flag.sum())

# missing values
for c in [c for c in df.columns if not c.endswith("_outlier_flag")]:
    m = df[c].isna().sum()
    if not m: continue
    if pd.api.types.is_numeric_dtype(df[c]):
        v = df[c].median(); df[c] = df[c].fillna(v)
        note("missing", c, "missing numeric", f"imputed with median ({v:.2f})", m)
    else:
        v = df[c].mode()[0]; df[c] = df[c].fillna(v)
        note("missing", c, "missing categorical", f"imputed with mode ({v})", m)

# ---------- 3. VALIDATE ----------
assert df.isna().sum().sum() == 0, "nulls remain"
assert not df.duplicated().any(), "duplicates remain"
for c in num_cols: assert (df[c] >= 0).all(), f"negatives in {c}"
if target: assert set(df[target].unique()) <= {"Yes", "No"}
print("All validation checks passed.")

# ---------- 4. EDA ----------
base_num = [c for c in num_cols if not c.endswith("_flag")]
desc = df[base_num].describe().T.round(2)
lines = []
if target:
    rate = (df[target] == "Yes").mean() * 100
    lines.append(f"Overall churn rate: **{rate:.1f}%**")
    for c in [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c]) and c not in (target, idc) and df[c].nunique() <= 10]:
        t = (df.assign(y=(df[target] == "Yes")).groupby(c)["y"].mean() * 100).round(1)
        lines.append(f"- Churn by **{c}**: " + ", ".join(f"{k} {v}%" for k, v in t.items()))
    tn = df.assign(y=(df[target] == "Yes").astype(int))[base_num + ["y"]].corr()["y"].drop("y").round(2)
    lines.append("- Correlation of numeric fields with churn: " + ", ".join(f"{k} {v}" for k, v in tn.items()))

try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    for c in base_num:
        plt.figure(figsize=(5, 3)); df[c].hist(bins=25); plt.title(f"Distribution: {c}")
        plt.tight_layout(); plt.savefig(f"{out}/charts/{c}_hist.png", dpi=120); plt.close()
    if target:
        for c in [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c]) and c not in (target, idc) and df[c].nunique() <= 10]:
            (df.assign(y=(df[target] == "Yes")).groupby(c)["y"].mean() * 100).plot.bar(figsize=(5, 3), title=f"Churn % by {c}")
            plt.ylabel("churn %"); plt.tight_layout(); plt.savefig(f"{out}/charts/churn_by_{c}.png", dpi=120); plt.close()
except Exception as e:
    print("charts skipped:", e)

# ---------- 5. WRITE OUTPUTS ----------
df.to_csv(f"{out}/churn_cleaned.csv", index=False)
logdf = pd.DataFrame(log); logdf.to_csv(f"{out}/quality_log.csv", index=False)
def md(t): return t.to_markdown() if hasattr(t, "to_markdown") and _has_tab else t.to_string()
try:
    import tabulate; _has_tab = True
except ImportError:
    _has_tab = False
with open(f"{out}/data_quality_summary.md", "w") as f:
    f.write(f"# Data Quality Summary\n\nSource file: `{os.path.basename(src)}`\n\n")
    f.write(f"- Rows before: **{n_raw}**, after cleaning: **{len(df)}** ({n_raw-len(df)} removed)\n")
    f.write(f"- Columns: {raw.shape[1]} original, {df.shape[1]} after (flags added)\n- Exact duplicate rows found: {dup_exact_before}\n\n")
    f.write("## Profile before cleaning\n\n```\n" + profile_before.to_string() + "\n```\n\n")
    f.write("## Cleaning decisions\n\n```\n" + (logdf.to_string(index=False) if len(logdf) else "none") + "\n```\n\n")
    f.write("## Validation checks (all passed)\n- No nulls, no duplicates, no negatives, target is Yes/No only.\n\n")
    f.write("## Summary statistics\n\n```\n" + desc.to_string() + "\n```\n\n## Initial patterns\n\n" + "\n".join(lines) + "\n\n")
    f.write("## Assumptions and limits\n- Median/mode imputation used; simple but can shrink variance.\n"
            "- Outliers flagged, not deleted, because they may be genuine customers.\n"
            "- Correlation is not causation; patterns are descriptive only.\n")
print(logdf.to_string(index=False)); print(desc); print("\n".join(lines))
