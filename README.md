# Customer Churn: Data Quality and Exploratory Analysis

## How to reproduce
```
pip install pandas numpy matplotlib
python clean_and_eda.py <your_churn_file.csv> .
```

## Files
- `clean_and_eda.py` - profiles, cleans, validates and analyses the data (fully reproducible)
- `churn_cleaned.csv` - cleaned dataset
- `quality_log.csv` - every cleaning decision, with column, issue, action and rows affected
- `data_quality_summary.md` - data-quality report with summary statistics and initial patterns
- `charts/` - distributions and churn-rate charts

## Method
1. **Profile**: types, missing values and placeholders, outliers, duplicates.
2. **Clean**: standardise text and labels, strip currency symbols, remove duplicates, null out invalid values, flag outliers, impute with median (numeric) or mode (categorical).
3. **Validate**: assertions for no nulls, no duplicates, no negatives, and a Yes/No target.
4. **Analyse**: summary statistics, churn rate by category, correlations.

## Notes
Outliers are flagged and kept, not deleted. Imputation is simple and can reduce variance. Findings are descriptive, not causal.
