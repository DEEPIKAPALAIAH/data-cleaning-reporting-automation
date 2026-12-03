"""Dataset profiling and explainable quality metrics."""

from __future__ import annotations

import pandas as pd


QUALITY_SCORE_EXPLANATION = (
    "Quality score = 80% completeness + 20% row uniqueness. "
    "Completeness is the percentage of non-missing cells; row uniqueness is the "
    "percentage of records that are not duplicates. Both components are weighted "
    "equally across all columns/rows, respectively. Empty datasets score 0."
)


def quality_score(dataframe: pd.DataFrame) -> float:
    """Calculate a transparent 0–100 score from completeness and uniqueness."""
    if dataframe.empty or len(dataframe.columns) == 0:
        return 0.0
    completeness = float(dataframe.notna().to_numpy().mean())
    uniqueness = 1.0 - (float(dataframe.duplicated().sum()) / len(dataframe))
    return round((0.8 * completeness + 0.2 * uniqueness) * 100, 2)


def profile_dataset(dataframe: pd.DataFrame) -> dict[str, object]:
    """Return overall and column-level quality metrics for a DataFrame."""
    missing = dataframe.isna().sum()
    columns = pd.DataFrame(
        {
            "column": dataframe.columns.astype(str),
            "data_type": [str(dtype) for dtype in dataframe.dtypes],
            "missing_count": [int(missing[column]) for column in dataframe.columns],
            "missing_percent": [
                round(float(missing[column] / len(dataframe) * 100), 2) if len(dataframe) else 0.0
                for column in dataframe.columns
            ],
            "unique_values": [int(dataframe[column].nunique(dropna=True)) for column in dataframe.columns],
        }
    )
    return {
        "rows": int(len(dataframe)),
        "columns": int(len(dataframe.columns)),
        "missing_values": int(missing.sum()),
        "duplicate_records": int(dataframe.duplicated().sum()),
        "quality_score": quality_score(dataframe),
        "column_summary": columns,
    }
