"""Streamlit entry point for the data cleaning and reporting application."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd
import streamlit as st

from src.data_analyzer import compare_quality, important_findings, statistical_summary
from src.data_cleaner import CleaningConfig, clean_dataset
from src.data_loader import load_dataset, load_uploaded_file
from src.data_validator import QUALITY_SCORE_EXPLANATION, profile_dataset
from src.report_generator import (
    cleaned_csv_export,
    cleaned_excel_export,
    create_pdf_report,
    quality_summary_csv,
)
from src.visualizer import (
    category_chart,
    correlation_heatmap,
    duplicate_summary_chart,
    missing_values_chart,
    numeric_distribution_chart,
    quality_comparison_chart,
)


ROOT = Path(__file__).parent

st.set_page_config(
    page_title="Data Cleaning & Reporting Automation",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _apply_styles() -> None:
    css_path = ROOT / "assets" / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def _init_state() -> None:
    defaults = {"original": None, "cleaned": None, "operations": [], "dataset_name": ""}
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _set_dataset(frame: pd.DataFrame, name: str) -> None:
    st.session_state.original = frame.copy(deep=True)
    st.session_state.cleaned = None
    st.session_state.operations = []
    st.session_state.dataset_name = name
    st.session_state.pop("preview", None)
    st.session_state.pop("preview_operations", None)


def _render_overview(frame: pd.DataFrame, caption: str = "") -> None:
    profile = profile_dataset(frame)
    columns = st.columns(4)
    columns[0].metric("Rows", f"{profile['rows']:,}")
    columns[1].metric("Columns", f"{profile['columns']:,}")
    columns[2].metric("Missing values", f"{profile['missing_values']:,}")
    columns[3].metric("Quality score", f"{profile['quality_score']:.1f}/100")
    if caption:
        st.caption(caption)


def _dataset_source_page() -> None:
    st.header("Upload & profile")
    st.write("Upload a CSV or Excel workbook, or load the included sample file to explore the workflow.")
    uploaded = st.file_uploader(
        "Choose a dataset",
        type=["csv", "xlsx", "xls"],
        help="CSV and Excel files are processed locally in this application session.",
    )
    button_col, note_col = st.columns([1, 3])
    load_sample = button_col.button("Load sample dataset", type="secondary")
    note_col.caption("Sample: messy sales data with missing values, duplicates, inconsistent text, and invalid values.")

    if uploaded is not None:
        try:
            upload_fingerprint = hashlib.sha256(uploaded.getvalue()).hexdigest()
            if st.session_state.get("loaded_upload_name") != uploaded.name or (
                st.session_state.get("loaded_upload_content") != upload_fingerprint
            ):
                _set_dataset(load_uploaded_file(uploaded), uploaded.name)
                st.session_state.loaded_upload_name = uploaded.name
                st.session_state.loaded_upload_content = upload_fingerprint
        except ValueError as exc:
            st.error(str(exc))
            return
    if load_sample:
        sample_path = ROOT / "sample_data" / "messy_sales.csv"
        try:
            _set_dataset(load_dataset(sample_path), sample_path.name)
            st.session_state.loaded_upload_name = uploaded.name if uploaded is not None else None
            st.session_state.loaded_upload_content = (
                hashlib.sha256(uploaded.getvalue()).hexdigest() if uploaded is not None else None
            )
            st.success("Sample dataset loaded.")
        except (OSError, ValueError) as exc:
            st.error(f"Could not load sample dataset: {exc}")

    original = st.session_state.original
    if original is None:
        st.info("Upload a file or load the sample dataset to begin.")
        return
    st.subheader(f"Original dataset: {st.session_state.dataset_name}")
    _render_overview(original, "This is the original, unchanged dataset.")
    left, right = st.columns([1.2, 1])
    with left:
        st.markdown("**Data preview**")
        st.dataframe(original.head(100), width="stretch", height=360)
    with right:
        st.markdown("**Column-level quality overview**")
        st.dataframe(profile_dataset(original)["column_summary"], width="stretch", height=360)


def _cleaning_page() -> None:
    st.header("Cleaning studio")
    original = st.session_state.original
    if original is None:
        st.info("Load a dataset in Upload & profile first.")
        return
    columns = list(original.columns)
    st.caption("Choose the transformations you want. The original data remains unchanged; review the preview before applying.")

    with st.form("cleaning_configuration"):
        col_a, col_b = st.columns(2)
        with col_a:
            trim_whitespace = st.checkbox("Trim leading/trailing whitespace", value=True)
            drop_duplicates = st.checkbox("Remove duplicate records (keep first)", value=True)
            text_format = st.selectbox("Text case normalization", ["none", "lower", "title", "upper"])
            numeric_columns = st.multiselect("Convert selected columns to numeric", columns)
        with col_b:
            date_columns = st.multiselect("Convert selected columns to dates", columns)
            date_day_first = st.checkbox("Interpret ambiguous dates as day-first")
            missing_strategy = st.selectbox(
                "Missing-value handling",
                ["none", "fill", "drop_rows"],
                format_func=lambda value: {
                    "none": "Leave missing values unchanged",
                    "fill": "Fill selected columns",
                    "drop_rows": "Drop rows missing selected values",
                }[value],
            )
            missing_columns = st.multiselect(
                "Columns for missing-value handling",
                columns,
                help="Leave empty to apply the selected strategy to all columns.",
            )
            numeric_fill_value = st.number_input("Numeric fill value", value=0.0)
            text_fill_value = st.text_input("Text fill value", value="Unknown")
        preview = st.form_submit_button("Preview cleaning", type="primary")

    if preview:
        config = CleaningConfig(
            drop_duplicates=drop_duplicates,
            trim_whitespace=trim_whitespace,
            text_format=text_format,
            missing_strategy=missing_strategy,
            missing_columns=missing_columns,
            numeric_columns=numeric_columns,
            date_columns=date_columns,
            numeric_fill_value=numeric_fill_value,
            text_fill_value=text_fill_value,
            date_day_first=date_day_first,
        )
        try:
            candidate, operations = clean_dataset(original, config)
            st.session_state.preview = candidate
            st.session_state.preview_operations = operations
        except (TypeError, ValueError) as exc:
            st.error(f"Cleaning preview failed: {exc}")

    candidate = st.session_state.get("preview")
    if candidate is not None:
        st.subheader("Preview changes")
        st.write("Review the proposed output. Applying it will not overwrite the original dataset.")
        original_profile = profile_dataset(original)
        preview_profile = profile_dataset(candidate)
        metrics = st.columns(4)
        metrics[0].metric("Rows", f"{original_profile['rows']:,} → {preview_profile['rows']:,}")
        metrics[1].metric("Missing values", f"{original_profile['missing_values']:,} → {preview_profile['missing_values']:,}")
        metrics[2].metric("Duplicates", f"{original_profile['duplicate_records']:,} → {preview_profile['duplicate_records']:,}")
        metrics[3].metric("Quality score", f"{original_profile['quality_score']:.1f} → {preview_profile['quality_score']:.1f}")
        st.dataframe(candidate.head(100), width="stretch")
        st.markdown("**Proposed operations**")
        for operation in st.session_state.get("preview_operations", []):
            st.write(f"- {operation}")
        if st.button("Apply this cleaning", type="primary"):
            st.session_state.cleaned = candidate.copy(deep=True)
            st.session_state.operations = list(st.session_state.preview_operations)
            st.success("Cleaning applied. The original dataset is still preserved.")

    if st.session_state.cleaned is not None:
        st.success(f"Applied cleaned dataset is ready ({len(st.session_state.cleaned):,} rows).")


def _quality_page() -> None:
    st.header("Quality analysis & visualizations")
    original = st.session_state.original
    if original is None:
        st.info("Load a dataset in Upload & profile first.")
        return
    cleaned = st.session_state.cleaned if st.session_state.cleaned is not None else original
    st.caption("Charts use the uploaded dataset and, after applying cleaning, its cleaned version.")
    left, right = st.columns(2)
    with left:
        st.plotly_chart(missing_values_chart(cleaned), width="stretch")
    with right:
        st.plotly_chart(duplicate_summary_chart(cleaned), width="stretch")

    numeric_columns = list(cleaned.select_dtypes(include="number").columns)
    category_columns = [
        column for column in cleaned.columns
        if column not in numeric_columns and cleaned[column].nunique(dropna=True) <= 100
    ]
    chart_left, chart_right = st.columns(2)
    if numeric_columns:
        with chart_left:
            selected_numeric = st.selectbox("Numerical distribution", numeric_columns)
            st.plotly_chart(numeric_distribution_chart(cleaned, selected_numeric), width="stretch")
    if category_columns:
        with chart_right:
            selected_category = st.selectbox("Category-wise analysis", category_columns)
            st.plotly_chart(category_chart(cleaned, selected_category), width="stretch")
    if len(numeric_columns) >= 2:
        st.plotly_chart(correlation_heatmap(cleaned), width="stretch")

    if st.session_state.cleaned is not None:
        st.subheader("Before-and-after comparison")
        st.plotly_chart(quality_comparison_chart(original, cleaned), width="stretch")
        st.dataframe(compare_quality(original, cleaned), width="stretch", hide_index=True)
    st.subheader("Data quality calculation")
    st.info(QUALITY_SCORE_EXPLANATION)
    st.subheader("Column quality summary")
    st.dataframe(profile_dataset(cleaned)["column_summary"], width="stretch", hide_index=True)


def _reports_page() -> None:
    st.header("Reports & downloads")
    original = st.session_state.original
    if original is None:
        st.info("Load a dataset in Upload & profile first.")
        return
    cleaned = st.session_state.cleaned
    if cleaned is None:
        st.warning("Apply a cleaning preview first. You can still download a report of the unchanged original.")
        report_data = original
        operations = ["No cleaning has been applied."]
    else:
        report_data = cleaned
        operations = st.session_state.operations

    st.subheader("Automated report findings")
    for finding in important_findings(original, report_data):
        st.write(f"- {finding}")
    statistics = statistical_summary(report_data)
    if not statistics.empty:
        st.subheader("Numeric statistical summary")
        st.dataframe(statistics, width="stretch", hide_index=True)
    else:
        st.caption("No numeric columns are available for statistical summary.")

    st.subheader("Download files")
    csv_bytes = cleaned_csv_export(report_data)
    excel_bytes = cleaned_excel_export(report_data)
    pdf_bytes = create_pdf_report(
        original, report_data, operations,
        dataset_name=st.session_state.dataset_name or "Uploaded dataset",
    )
    summary_bytes = quality_summary_csv(report_data)
    first, second, third, fourth = st.columns(4)
    first.download_button("Download cleaned CSV", csv_bytes, "cleaned_data.csv", "text/csv", width="stretch")
    second.download_button(
        "Download cleaned Excel", excel_bytes, "cleaned_data.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )
    third.download_button("Download PDF report", pdf_bytes, "data_quality_report.pdf", "application/pdf", width="stretch")
    fourth.download_button("Download quality summary", summary_bytes, "data_quality_summary.csv", "text/csv", width="stretch")


def main() -> None:
    _apply_styles()
    _init_state()
    with st.sidebar:
        st.title("CleanReport")
        st.caption("Data quality, made actionable.")
        page = st.radio(
            "Navigation",
            ["Dashboard", "Upload & profile", "Cleaning studio", "Quality & charts", "Reports & downloads"],
            label_visibility="collapsed",
        )
        st.divider()
        if st.session_state.original is not None:
            st.caption(f"Dataset: {st.session_state.dataset_name}")
            st.caption(f"Rows: {len(st.session_state.original):,}")
            st.caption("Cleaning applied" if st.session_state.cleaned is not None else "Original preserved")

    if page == "Dashboard":
        st.markdown(
            '<div class="hero"><h1>Data Cleaning &amp; Reporting Automation System</h1>'
            '<p>Profile, clean, validate, visualize, and report — with a review step before every cleaning change.</p></div>',
            unsafe_allow_html=True,
        )
        if st.session_state.original is None:
            st.info("Start by opening Upload & profile in the sidebar.")
            st.markdown(
                """
                **Your workflow**
                1. Upload a CSV or Excel dataset, or load the sample.
                2. Explore data quality and configure cleaning.
                3. Preview the changes, then explicitly apply them.
                4. Review the dashboard and export CSV, Excel, PDF, and quality summary files.
                """
            )
        else:
            current = (
                st.session_state.cleaned
                if st.session_state.cleaned is not None
                else st.session_state.original
            )
            _render_overview(current, "Metrics reflect the cleaned dataset when one has been applied.")
            st.subheader("Latest quality comparison")
            st.plotly_chart(
                quality_comparison_chart(st.session_state.original, current),
                width="stretch",
            )
    elif page == "Upload & profile":
        _dataset_source_page()
    elif page == "Cleaning studio":
        _cleaning_page()
    elif page == "Quality & charts":
        _quality_page()
    else:
        _reports_page()


if __name__ == "__main__":
    main()
