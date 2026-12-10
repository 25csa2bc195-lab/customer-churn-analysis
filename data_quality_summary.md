# Data Quality Summary

Source file: `churn_sample_dirty.csv`

- Rows before: **512**, after cleaning: **500** (12 removed)
- Columns: 10 original, 11 after (flags added)
- Exact duplicate rows found: 12

## Profile before cleaning

```
                 missing_or_placeholder  unique_values
customer_id                           0            500
gender                               15              5
age                                  25             66
tenure_months                         0             71
contract                              0              4
monthly_charges                      20            446
total_charges                        10            488
support_calls                         0              9
payment_method                       12              5
churn                                 0              4
```

## Cleaning decisions

```
       step          column                               issue                                 action  rows_affected
standardise          gender              placeholder/blank text                       converted to NaN             15
standardise             age              placeholder/blank text                       converted to NaN             25
standardise monthly_charges              placeholder/blank text                       converted to NaN             20
standardise   total_charges              placeholder/blank text                       converted to NaN             10
standardise  payment_method              placeholder/blank text                       converted to NaN             12
       type   total_charges currency/percent symbols in numbers      stripped symbols, cast to numeric             40
standardise           churn inconsistent labels (Y/N/yes/no...)                       mapped to Yes/No             30
standardise          gender         inconsistent casing/spacing         mapped to most common spelling             28
standardise        contract         inconsistent casing/spacing         mapped to most common spelling             21
 duplicates             all                exact duplicate rows                  kept first occurrence             12
   validity             age           negative values (invalid)                set to NaN then imputed              1
   validity   tenure_months           negative values (invalid)                set to NaN then imputed              4
   validity             age       outside plausible range 0-100                set to NaN then imputed              2
   outliers   support_calls             extreme values (3x IQR) kept, flagged in *_outlier_flag column              5
    missing          gender                 missing categorical             imputed with mode (Female)             15
    missing             age                     missing numeric            imputed with median (46.00)             28
    missing   tenure_months                     missing numeric            imputed with median (26.00)              4
    missing monthly_charges                     missing numeric            imputed with median (60.76)             20
    missing   total_charges                     missing numeric          imputed with median (1480.59)             10
    missing  payment_method                 missing categorical                imputed with mode (UPI)             12
```

## Validation checks (all passed)
- No nulls, no duplicates, no negatives, target is Yes/No only.

## Summary statistics

```
                 count     mean      std    min     25%      50%      75%      max
age              500.0    47.46    17.51  18.00   34.00    46.00    62.00    79.00
tenure_months    500.0    28.55    15.85   1.00   17.00    26.00    37.00    72.00
monthly_charges  500.0    60.81    23.51  18.00   44.95    60.76    76.97   120.00
total_charges    500.0  1750.69  1238.45  35.95  801.25  1480.59  2356.06  7018.92
support_calls    500.0     2.58     5.96   0.00    1.00     2.00     3.00    60.00
```

## Initial patterns

Overall churn rate: **36.8%**
- Churn by **gender**: Female 35.2%, Male 38.8%
- Churn by **contract**: Month-to-month 53.4%, One year 15.8%, Two year 16.7%
- Churn by **payment_method**: Bank transfer 44.1%, Cash 34.5%, Credit card 35.5%, UPI 34.2%
- Correlation of numeric fields with churn: age 0.06, tenure_months -0.2, monthly_charges -0.02, total_charges -0.15, support_calls 0.01

## Assumptions and limits
- Median/mode imputation used; simple but can shrink variance.
- Outliers flagged, not deleted, because they may be genuine customers.
- Correlation is not causation; patterns are descriptive only.
