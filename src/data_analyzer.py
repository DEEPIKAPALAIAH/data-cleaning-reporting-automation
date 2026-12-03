"""Statistical summaries and before/after analysis."""

from __future__ import annotations

import pandas as pd

from src.data_validator import profile_dataset


def compare_quality(before: pd.DataFrame, after: pd.DataFrame) -> pd.DataFrame:
    """Build comparable data-quality metrics for the original and cleaned data."""
    before_profile = profile_dataset(before)
    after_profile = profile_dataset(after)
    metrics = [
        ("Rows", before_profile["rows"], after_profile["rows"]),
        ("Columns", before_profile["columns"], after_profile["columns"]),
        ("Missing values", before_profile["missing_values"], after_profile["missing_values"]),
        ("Duplicate records", before_profile["duplicate_records"], after_profile["duplicate_records"]),
        ("Quality score", before_profile["quality_score"], after_profile["quality_score"]),
    ]
    return pd.DataFrame(metrics, columns=["metric", "before", "after"])


def statistical_summary(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Summarize numeric columns without assuming particular column names."""
    numeric = dataframe.select_dtypes(include="number")
    if numeric.empty:
        return pd.DataFrame()
    return numeric.describe().T.reset_index(names="column").round(3)


def important_findings(before: pd.DataFrame, after: pd.DataFrame) -> list[str]:
    """Create concise findings from the observed data-quality changes."""
    initial = profile_dataset(before)
    final = profile_dataset(after)
    findings = [
        f"Dataset contains {final['rows']:,} row(s) and {final['columns']:,} column(s) after cleaning.",
        f"Missing values changed from {initial['missing_values']:,} to {final['missing_values']:,}.",
        f"Duplicate records changed from {initial['duplicate_records']:,} to {final['duplicate_records']:,}.",
        f"Quality score changed from {initial['quality_score']:.2f} to {final['quality_score']:.2f}.",
    ]
    if final["quality_score"] < initial["quality_score"]:
        findings.append("The quality score decreased; review type conversions and missing-value handling.")
    return findings
