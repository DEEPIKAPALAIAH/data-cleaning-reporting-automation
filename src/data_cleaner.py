"""Configurable, non-destructive data cleaning operations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

import pandas as pd
from pandas.api.types import is_numeric_dtype


MissingStrategy = Literal["none", "drop_rows", "fill"]
TextFormat = Literal["none", "lower", "title", "upper"]


@dataclass
class CleaningConfig:
    drop_duplicates: bool = True
    trim_whitespace: bool = True
    text_format: TextFormat = "none"
    missing_strategy: MissingStrategy = "none"
    missing_columns: list[str] = field(default_factory=list)
    numeric_columns: list[str] = field(default_factory=list)
    date_columns: list[str] = field(default_factory=list)
    numeric_fill_value: float = 0.0
    text_fill_value: str = "Unknown"
    date_day_first: bool = False


def clean_dataset(
    dataframe: pd.DataFrame, config: CleaningConfig | None = None
) -> tuple[pd.DataFrame, list[str]]:
    """Return a cleaned copy and a human-readable log of applied operations."""
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame.")
    config = config or CleaningConfig()
    cleaned = dataframe.copy(deep=True)
    operations: list[str] = []

    requested_columns = set(config.numeric_columns + config.date_columns + config.missing_columns)
    unknown_columns = requested_columns.difference(cleaned.columns)
    if unknown_columns:
        names = ", ".join(sorted(map(str, unknown_columns)))
        raise ValueError(f"Cleaning options refer to unknown column(s): {names}")
    if config.missing_strategy not in {"none", "drop_rows", "fill"}:
        raise ValueError(f"Unsupported missing-value strategy: {config.missing_strategy}")
    if config.text_format not in {"none", "lower", "title", "upper"}:
        raise ValueError(f"Unsupported text format: {config.text_format}")

    if config.trim_whitespace:
        text_columns = cleaned.select_dtypes(include=["object", "string"]).columns
        changed = 0
        for column in text_columns:
            original = cleaned[column]
            trimmed = original.map(lambda value: value.strip() if isinstance(value, str) else value)
            changed += int((original.ne(trimmed) & original.notna()).sum())
            cleaned[column] = trimmed
        if changed:
            operations.append(f"Trimmed leading/trailing whitespace in {changed} cell(s).")

    if config.text_format != "none":
        text_columns = cleaned.select_dtypes(include=["object", "string"]).columns
        changed = 0
        for column in text_columns:
            original = cleaned[column]
            if config.text_format == "lower":
                formatted = original.map(lambda value: value.lower() if isinstance(value, str) else value)
            elif config.text_format == "upper":
                formatted = original.map(lambda value: value.upper() if isinstance(value, str) else value)
            else:
                formatted = original.map(lambda value: value.title() if isinstance(value, str) else value)
            changed += int((original.ne(formatted) & original.notna()).sum())
            cleaned[column] = formatted
        if changed:
            operations.append(f"Applied {config.text_format} case to {changed} text cell(s).")

    for column in config.numeric_columns:
        original = cleaned[column]
        converted = pd.to_numeric(original, errors="coerce")
        invalid_count = int((original.notna() & converted.isna()).sum())
        cleaned[column] = converted
        if invalid_count:
            operations.append(
                f"Converted {invalid_count} invalid value(s) in '{column}' to missing values."
            )
        else:
            operations.append(f"Converted '{column}' to a numeric data type.")

    for column in config.date_columns:
        original = cleaned[column]
        converted = pd.to_datetime(
            original, errors="coerce", dayfirst=config.date_day_first, format="mixed"
        )
        invalid_count = int((original.notna() & converted.isna()).sum())
        cleaned[column] = converted
        if invalid_count:
            operations.append(
                f"Converted {invalid_count} invalid date value(s) in '{column}' to missing values."
            )
        else:
            operations.append(f"Converted '{column}' to a datetime data type.")

    if config.drop_duplicates:
        duplicate_count = int(cleaned.duplicated().sum())
        if duplicate_count:
            cleaned = cleaned.drop_duplicates(keep="first").reset_index(drop=True)
            operations.append(f"Removed {duplicate_count} duplicate record(s), keeping first occurrences.")

    if config.missing_strategy != "none":
        selected = config.missing_columns or list(cleaned.columns)
        if config.missing_strategy == "drop_rows":
            before = len(cleaned)
            cleaned = cleaned.dropna(subset=selected).reset_index(drop=True)
            removed = before - len(cleaned)
            if removed:
                operations.append(
                    f"Removed {removed} row(s) with missing values in the selected columns."
                )
        else:
            filled = 0
            for column in selected:
                missing_count = int(cleaned[column].isna().sum())
                if not missing_count:
                    continue
                if is_numeric_dtype(cleaned[column]):
                    value = config.numeric_fill_value
                elif pd.api.types.is_datetime64_any_dtype(cleaned[column]):
                    mode = cleaned[column].mode(dropna=True)
                    if mode.empty:
                        continue
                    value = mode.iloc[0]
                else:
                    value = config.text_fill_value
                cleaned[column] = cleaned[column].fillna(value)
                filled += missing_count
            if filled:
                operations.append(f"Filled {filled} missing value(s) in the selected columns.")

    if not operations:
        operations.append("No changes were needed or selected.")
    return cleaned, operations
