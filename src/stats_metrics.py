import numpy as np
import pandas as pd


def gini(values) -> float:
    arr = np.asarray(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    if arr.size == 0 or np.all(arr == 0):
        return 0.0
    arr = np.sort(arr)
    n = arr.size
    cumulative = np.cumsum(arr)
    return float((n + 1 - 2 * np.sum(cumulative) / cumulative[-1]) / n)


def hhi(values) -> float:
    arr = np.asarray(values, dtype=float)
    total = arr.sum()
    if total == 0:
        return 0.0
    shares = arr / total
    return float(np.sum(shares ** 2))


def coefficient_of_variation(values) -> float:
    arr = np.asarray(values, dtype=float)
    mean = arr.mean()
    if mean == 0:
        return 0.0
    return float(arr.std(ddof=0) / mean)


def theil(values) -> float:
    arr = np.asarray(values, dtype=float)
    arr = arr[arr > 0]
    if arr.size == 0:
        return 0.0
    mean = arr.mean()
    ratios = arr / mean
    return float(np.mean(ratios * np.log(ratios)))


def theil_decomposition(df: pd.DataFrame, value_col: str, group_col: str) -> dict:
    values = df[value_col].astype(float)
    overall_mean = values.mean()
    n = len(df)
    if overall_mean == 0 or n == 0:
        return {"theil_total": 0.0, "theil_between": 0.0, "theil_within": 0.0}
    total = theil(values)
    between = 0.0
    within = 0.0
    for _, group in df.groupby(group_col):
        group_values = group[value_col].astype(float)
        nk = len(group)
        mean_k = group_values.mean()
        if mean_k <= 0:
            continue
        weight = nk / n
        between += weight * (mean_k / overall_mean) * np.log(mean_k / overall_mean)
        within += weight * (mean_k / overall_mean) * theil(group_values)
    return {"theil_total": float(total), "theil_between": float(between), "theil_within": float(within)}


def lorenz_points(values) -> pd.DataFrame:
    arr = np.asarray(values, dtype=float)
    arr = np.sort(arr)
    if arr.sum() == 0:
        y = np.linspace(0, 1, len(arr) + 1)
    else:
        y = np.insert(np.cumsum(arr) / arr.sum(), 0, 0)
    x = np.linspace(0, 1, len(arr) + 1)
    return pd.DataFrame({"cum_province_share": x, "cum_resource_share": y})
