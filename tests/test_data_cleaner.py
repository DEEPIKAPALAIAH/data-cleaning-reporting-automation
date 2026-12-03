import pandas as pd
import pytest

from src.data_cleaner import CleaningConfig, clean_dataset
from src.data_validator import profile_dataset, quality_score


def test_cleaning_converts_invalid_values_and_preserves_input():
    original = pd.DataFrame(
        {
            "name": [" Alice ", "Bob", "Bob"],
            "amount": ["12", "bad", "bad"],
            "date": ["2024-01-05", "not-a-date", "not-a-date"],
        }
    )
    cleaned, operations = clean_dataset(
        original,
        CleaningConfig(numeric_columns=["amount"], date_columns=["date"]),
    )

    assert len(cleaned) == 2
    assert cleaned.loc[0, "name"] == "Alice"
    assert cleaned["amount"].isna().sum() == 1
    assert cleaned["date"].isna().sum() == 1
    assert pd.api.types.is_numeric_dtype(cleaned["amount"])
    assert pd.api.types.is_datetime64_any_dtype(cleaned["date"])
    assert any("invalid value" in operation for operation in operations)
    assert original.loc[0, "name"] == " Alice "
    assert original.loc[1, "amount"] == "bad"


def test_missing_values_can_be_filled_only_in_selected_columns():
    original = pd.DataFrame({"score": [2.0, None], "label": ["ok", None]})
    cleaned, operations = clean_dataset(
        original,
        CleaningConfig(
            drop_duplicates=False,
            trim_whitespace=False,
            missing_strategy="fill",
            missing_columns=["score"],
            numeric_fill_value=-1,
        ),
    )

    assert cleaned["score"].tolist() == [2.0, -1.0]
    assert cleaned["label"].isna().sum() == 1
    assert any("Filled 1" in operation for operation in operations)


def test_missing_rows_can_be_dropped_and_unknown_columns_are_rejected():
    frame = pd.DataFrame({"value": [1, None], "other": ["x", "y"]})
    cleaned, _ = clean_dataset(
        frame,
        CleaningConfig(
            drop_duplicates=False,
            trim_whitespace=False,
            missing_strategy="drop_rows",
            missing_columns=["value"],
        ),
    )
    assert len(cleaned) == 1
    with pytest.raises(ValueError, match="unknown column"):
        clean_dataset(frame, CleaningConfig(numeric_columns=["absent"]))


def test_quality_profile_counts_missing_and_duplicate_rows():
    frame = pd.DataFrame({"x": [1, 1, None], "y": ["a", "a", "b"]})
    profile = profile_dataset(frame)
    assert profile["missing_values"] == 1
    assert profile["duplicate_records"] == 1
    assert profile["quality_score"] == quality_score(frame)
    assert 0 <= profile["quality_score"] <= 100
