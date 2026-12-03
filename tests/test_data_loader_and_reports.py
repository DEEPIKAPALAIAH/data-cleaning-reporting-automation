from io import BytesIO

import pandas as pd
import pytest

from src.data_loader import load_dataset
from src.report_generator import (
    cleaned_csv_export,
    cleaned_excel_export,
    create_pdf_report,
    quality_summary_csv,
)


def test_csv_loader_and_unsupported_extension():
    loaded = load_dataset(BytesIO(b"name,value\nA,1\n"), filename="sample.csv")
    assert loaded.to_dict(orient="records") == [{"name": "A", "value": 1}]
    with pytest.raises(ValueError, match="Unsupported file type"):
        load_dataset(BytesIO(b"data"), filename="data.json")


def test_report_exports_have_expected_content():
    frame = pd.DataFrame({"amount": [1, 2], "category": ["A", "B"]})
    pdf = create_pdf_report(frame, frame.copy(), ["No changes were needed."], "sample & demo.csv")
    summary = quality_summary_csv(frame)
    csv = cleaned_csv_export(frame)
    excel = cleaned_excel_export(frame)
    assert pdf.startswith(b"%PDF")
    assert b"column,data_type,missing_count" in summary
    assert b"amount" in summary
    assert pd.read_csv(BytesIO(csv)).equals(frame)
    assert pd.read_excel(BytesIO(excel)).equals(frame)
    assert load_dataset(BytesIO(excel), filename="sample.xlsx").equals(frame)
