"""Dataset loading and input validation helpers."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import BinaryIO

import pandas as pd


SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def load_dataset(source: str | Path | BinaryIO | BytesIO, filename: str | None = None) -> pd.DataFrame:
    """Load a CSV or Excel file without modifying its contents."""
    inferred_name = filename or getattr(source, "name", None)
    if not inferred_name and isinstance(source, (str, Path)):
        inferred_name = str(source)
    if not inferred_name:
        raise ValueError("A filename is required to determine the dataset format.")

    extension = Path(inferred_name).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported file type. Upload a CSV, XLSX, or XLS file.")

    try:
        if extension == ".csv":
            frame = pd.read_csv(source)
        else:
            frame = pd.read_excel(source)
    except (UnicodeDecodeError, pd.errors.ParserError, ValueError, OSError, ImportError) as exc:
        raise ValueError(f"Unable to read '{Path(inferred_name).name}': {exc}") from exc

    if frame.empty and len(frame.columns) == 0:
        raise ValueError("The uploaded file does not contain a readable table.")
    if len(frame.columns) == 0:
        raise ValueError("The uploaded file has no columns.")
    return frame


def load_uploaded_file(uploaded_file: object) -> pd.DataFrame:
    """Load a Streamlit UploadedFile using its original filename."""
    name = getattr(uploaded_file, "name", None)
    if not name or not hasattr(uploaded_file, "getvalue"):
        raise ValueError("The uploaded file is missing a name or readable content.")
    return load_dataset(BytesIO(uploaded_file.getvalue()), filename=name)
