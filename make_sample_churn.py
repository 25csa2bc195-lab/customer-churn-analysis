"""Builds a SAMPLE customer churn CSV with deliberate data-quality problems (for testing the pipeline)."""
import numpy as np, pandas as pd

rng = np.random.default_rng(42)
n = 500
contract = rng.choice(["Month-to-month", "One year", "Two year"], n, p=[.55, .25, .20])
tenure = np.clip(rng.gamma(3, 10, n).astype(int), 1, 72)
monthly = np.round(rng.normal(65, 25, n).clip(18, 120), 2)
age = rng.integers(18, 80, n)
calls = rng.poisson(2, n)
p = 0.15 + 0.35 * (contract == "Month-to-month") - 0.002 * tenure + 0.04 * calls
churn = np.where(rng.random(n) < p.clip(0.02, 0.9), "Yes", "No")
df = pd.DataFrame({
    "customer_id": [f"C{1000+i}" for i in range(n)],
    "gender": rng.choice(["Male", "Female"], n),
    "age": age, "tenure_months": tenure, "contract": contract,
    "monthly_charges": monthly,
    "total_charges": np.round(monthly * tenure, 2).astype(object),
    "support_calls": calls,
    "payment_method": rng.choice(["Credit card", "UPI", "Bank transfer", "Cash"], n),
    "churn": churn,
})

# ---- inject mistakes ----
idx = lambda k: rng.choice(n, k, replace=False)
df.loc[idx(25), "age"] = np.nan                       # missing numeric
df.loc[idx(3), "age"] = [999, 150, -5]                # impossible ages
df.loc[idx(20), "monthly_charges"] = np.nan
df.loc[idx(4), "tenure_months"] = -3                  # negative tenure
df.loc[idx(15), "gender"] = np.nan
i = idx(30); df.loc[i, "gender"] = df.loc[i, "gender"].map({"Male": "MALE", "Female": " female "})
i = idx(20); df.loc[i, "contract"] = "month-to-month"
df.loc[idx(12), "payment_method"] = "?"
i = idx(40); df.loc[i, "total_charges"] = df.loc[i, "total_charges"].apply(lambda v: f"${v}")
df.loc[idx(10), "total_charges"] = " "                # blank strings
i = idx(30); df.loc[i, "churn"] = df.loc[i, "churn"].map({"Yes": "Y", "No": "N"})
df.loc[idx(5), "support_calls"] = 60                  # outlier
df = pd.concat([df, df.sample(12, random_state=1)], ignore_index=True)   # exact duplicates
df.to_csv("churn_sample_dirty.csv", index=False)
print(df.shape)
