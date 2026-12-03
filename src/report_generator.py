"""Generate downloadable PDF and data-quality summary reports."""

from __future__ import annotations

from io import BytesIO
from html import escape

import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
import seaborn as sns

from src.data_analyzer import important_findings, statistical_summary
from src.data_validator import QUALITY_SCORE_EXPLANATION, profile_dataset


def quality_summary_csv(dataframe: pd.DataFrame) -> bytes:
    """Serialize per-column quality metrics as a downloadable CSV."""
    summary = profile_dataset(dataframe)["column_summary"]
    return summary.to_csv(index=False).encode("utf-8-sig")


def cleaned_csv_export(dataframe: pd.DataFrame) -> bytes:
    """Serialize a dataset as a UTF-8-with-BOM CSV for spreadsheet compatibility."""
    return dataframe.to_csv(index=False).encode("utf-8-sig")


def cleaned_excel_export(dataframe: pd.DataFrame) -> bytes:
    """Serialize a dataset as an in-memory XLSX workbook."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        dataframe.to_excel(writer, sheet_name="Cleaned Data", index=False)
    return output.getvalue()


def create_pdf_report(
    original: pd.DataFrame,
    cleaned: pd.DataFrame,
    operations: list[str],
    dataset_name: str = "Uploaded dataset",
) -> bytes:
    """Create an in-memory PDF report from the original and cleaned datasets."""
    output = BytesIO()
    document = SimpleDocTemplate(
        output, pagesize=letter, rightMargin=0.65 * inch, leftMargin=0.65 * inch,
        topMargin=0.65 * inch, bottomMargin=0.65 * inch,
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Data Cleaning &amp; Reporting Automation System", styles["Title"]),
        Paragraph(f"Automated data quality report - {escape(dataset_name)}", styles["Normal"]),
        Spacer(1, 14),
    ]

    before = profile_dataset(original)
    after = profile_dataset(cleaned)
    overview = [
        ["Metric", "Original", "Cleaned"],
        ["Rows", str(before["rows"]), str(after["rows"])],
        ["Columns", str(before["columns"]), str(after["columns"])],
        ["Missing values", str(before["missing_values"]), str(after["missing_values"])],
        ["Duplicate records", str(before["duplicate_records"]), str(after["duplicate_records"])],
        ["Quality score", f"{before['quality_score']:.2f}", f"{after['quality_score']:.2f}"],
    ]
    story.extend([Paragraph("Dataset overview", styles["Heading2"]), _table(overview), Spacer(1, 10)])
    chart_bytes = _quality_chart(before, after)
    story.extend(
        [
            Paragraph("Quality comparison", styles["Heading2"]),
            Image(BytesIO(chart_bytes), width=6.9 * inch, height=2.45 * inch),
            Spacer(1, 8),
        ]
    )
    story.extend(
        [
            Paragraph("Quality score methodology", styles["Heading2"]),
            Paragraph(QUALITY_SCORE_EXPLANATION, styles["BodyText"]),
            Spacer(1, 10),
            Paragraph("Cleaning operations", styles["Heading2"]),
        ]
    )
    story.extend(Paragraph(f"- {escape(operation)}", styles["BodyText"]) for operation in operations)
    story.extend([Spacer(1, 8), Paragraph("Important findings", styles["Heading2"])])
    story.extend(
        Paragraph(f"- {escape(finding)}", styles["BodyText"])
        for finding in important_findings(original, cleaned)
    )

    statistics = statistical_summary(cleaned)
    if not statistics.empty:
        story.extend([Spacer(1, 8), Paragraph("Numeric statistical summary", styles["Heading2"])])
        story.append(_table([statistics.columns.tolist()] + statistics.astype(str).values.tolist()))

    document.build(story)
    return output.getvalue()


def _quality_chart(before: dict[str, object], after: dict[str, object]) -> bytes:
    sns.set_theme(style="whitegrid")
    figure, axes = plt.subplots(1, 2, figsize=(10, 3.5))
    comparison = pd.DataFrame(
        [
            {"Dataset": "Original", "Metric": "Quality score", "Value": before["quality_score"]},
            {"Dataset": "Cleaned", "Metric": "Quality score", "Value": after["quality_score"]},
            {"Dataset": "Original", "Metric": "Missing values", "Value": before["missing_values"]},
            {"Dataset": "Cleaned", "Metric": "Missing values", "Value": after["missing_values"]},
            {"Dataset": "Original", "Metric": "Duplicates", "Value": before["duplicate_records"]},
            {"Dataset": "Cleaned", "Metric": "Duplicates", "Value": after["duplicate_records"]},
        ]
    )
    sns.barplot(
        data=comparison[comparison["Metric"] == "Quality score"],
        x="Dataset", y="Value", hue="Dataset", palette=["#9aa9b5", "#117c83"],
        legend=False, ax=axes[0],
    )
    axes[0].set(title="Quality score (0-100)", xlabel="", ylabel="Score", ylim=(0, 100))
    sns.barplot(
        data=comparison[comparison["Metric"] != "Quality score"],
        x="Metric", y="Value", hue="Dataset", palette=["#9aa9b5", "#117c83"],
        ax=axes[1],
    )
    axes[1].set(title="Issues identified", xlabel="", ylabel="Count")
    axes[1].legend(title="", frameon=False, loc="upper right")
    figure.tight_layout()
    image = BytesIO()
    figure.savefig(image, format="png", dpi=150, bbox_inches="tight")
    plt.close(figure)
    return image.getvalue()


def _table(rows: list[list[str]]) -> Table:
    table = Table(rows, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#15324b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d7e0e8")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f6f9")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table
