from typing import Iterable, List, Dict, Optional, Any
import pandas as pd
import numpy as np


def queryset_to_df(rows: Iterable[Dict[str, Any]], normalize_keys: bool = True) -> pd.DataFrame:
    rows_list = list(rows) or []
    if not rows_list:
        return pd.DataFrame()

    if normalize_keys:
        def normalize(d):
            return {k.replace('__', '_'): v for k, v in d.items()}
        rows_list = [normalize(r) for r in rows_list]

    df = pd.DataFrame.from_records(rows_list)

    for col in df.columns:
        try:
            series = df[col]
            if pd.api.types.is_datetime64_any_dtype(series):
                continue
            df[col] = pd.to_numeric(series, errors='ignore')
        except Exception:
            pass

    return df


def df_to_json_payload(df: pd.DataFrame) -> Dict[str, Any]:
    if df is None or df.empty:
        return {"columns": [], "records": [], "dtypes": {}, "shape": [0, 0]}

    df_copy = df.copy()

    for col in df_copy.columns:
        series = df_copy[col]
        if pd.api.types.is_datetime64_any_dtype(series):
            df_copy[col] = series.dt.strftime('%Y-%m-%dT%H:%M:%S%z').astype(object)
        elif pd.api.types.is_timedelta64_dtype(series):
            df_copy[col] = series.astype(str)
        elif pd.api.types.is_numeric_dtype(series):
            df_copy[col] = series.where(series.notnull(), None).apply(lambda x: (int(x) if pd.notnull(x) and float(x).is_integer() else float(x)) if pd.notnull(x) else None)
        else:
            df_copy[col] = series.where(series.notnull(), None).apply(_to_native_python)

    records = df_copy.to_dict(orient='records')

    dtypes = {col: str(dtype) for col, dtype in df.dtypes.items()}

    return {"columns": list(df.columns), "records": records, "dtypes": dtypes, "shape": list(df.shape)}


def _to_native_python(value):
    if value is None:
        return None
    if isinstance(value, (np.generic,)):
        return value.item()
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    try:
        from decimal import Decimal
        if isinstance(value, Decimal):
            return float(value)
    except Exception:
        pass
    try:
        if isinstance(value, (bytes, bytearray)):
            return value.decode('utf-8', errors='ignore')
        return value
    except Exception:
        return str(value)


def compute_basic_stats(df: pd.DataFrame, columns: Optional[List[str]] = None) -> Dict[str, Dict[str, Optional[float]]]:
    if df is None or df.empty:
        return {}

    if columns is None:
        columns = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]

    stats = {}
    for col in columns:
        if col not in df.columns:
            continue
        if not pd.api.types.is_numeric_dtype(df[col]):
            continue
        series = df[col].dropna().astype(float)
        if series.empty:
            stats[col] = {"mean": None, "median": None, "min": None, "max": None, "count": 0, "std": None}
            continue
        stats[col] = {
            "mean": float(series.mean()),
            "median": float(series.median()),
            "min": float(series.min()),
            "max": float(series.max()),
            "count": int(series.count()),
            "std": float(series.std(ddof=0)),
        }
    return stats


def df_groupby_aggregate(df: pd.DataFrame, groupby_cols: List[str], agg_map: Dict[str, List[str]]) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    grouped = df.groupby(groupby_cols).agg(agg_map)
    grouped.columns = ['_'.join(filter(None, map(str, col))).strip() for col in grouped.columns.values]
    grouped = grouped.reset_index()
    return grouped