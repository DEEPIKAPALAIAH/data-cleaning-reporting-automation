"""Dynamic Plotly chart builders used by the dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.data_analyzer import compare_quality


PALETTE = ["#117C83", "#F2A65A", "#456990", "#D1495B", "#6A994E"]


def missing_values_chart(dataframe: pd.DataFrame) -> go.Figure:
    counts = dataframe.isna().sum().sort_values(ascending=False)
    chart = px.bar(
        x=counts.index.astype(str), y=counts.values, labels={"x": "Column", "y": "Missing values"},
        color=counts.values, color_continuous_scale=["#bde5df", "#117c83"],
        title="Missing values by column",
    )
    chart.update_layout(showlegend=False, coloraxis_showscale=False)
    return chart


def duplicate_summary_chart(dataframe: pd.DataFrame) -> go.Figure:
    duplicate_count = int(dataframe.duplicated().sum())
    unique_count = max(0, len(dataframe) - duplicate_count)
    chart = px.pie(
        names=["Unique records", "Duplicate records"], values=[unique_count, duplicate_count],
        color_discrete_sequence=[PALETTE[0], PALETTE[3]], title="Record uniqueness",
        hole=0.55,
    )
    return chart


def numeric_distribution_chart(dataframe: pd.DataFrame, column: str) -> go.Figure:
    if column not in dataframe.columns or not pd.api.types.is_numeric_dtype(dataframe[column]):
        raise ValueError(f"'{column}' is not a numeric column in this dataset.")
    chart = px.histogram(dataframe, x=column, nbins=30, color_discrete_sequence=[PALETTE[0]])
    chart.update_layout(title=f"Distribution of {column}", yaxis_title="Frequency")
    return chart


def category_chart(dataframe: pd.DataFrame, column: str) -> go.Figure:
    if column not in dataframe.columns:
        raise ValueError(f"'{column}' is not a column in this dataset.")
    counts = dataframe[column].fillna("(Missing)").astype(str).value_counts().head(20)
    return px.bar(
        x=counts.values, y=counts.index, orientation="h",
        labels={"x": "Records", "y": column}, title=f"Top values in {column}",
        color_discrete_sequence=[PALETTE[0]],
    )


def correlation_heatmap(dataframe: pd.DataFrame) -> go.Figure:
    numeric = dataframe.select_dtypes(include="number")
    if numeric.shape[1] < 2:
        raise ValueError("At least two numeric columns are required for a correlation heatmap.")
    correlation = numeric.corr()
    chart = go.Figure(
        data=go.Heatmap(
            z=correlation.values, x=correlation.columns.astype(str), y=correlation.index.astype(str),
            zmin=-1, zmax=1, colorscale="RdBu", colorbar={"title": "Correlation"},
            text=correlation.round(2).values, texttemplate="%{text}",
        )
    )
    chart.update_layout(title="Numeric correlation heatmap")
    return chart


def quality_comparison_chart(before: pd.DataFrame, after: pd.DataFrame) -> go.Figure:
    comparison = compare_quality(before, after)
    selected = comparison[comparison["metric"].isin(["Missing values", "Duplicate records", "Quality score"])]
    chart = go.Figure()
    for key, color in [("before", "#9aa9b5"), ("after", PALETTE[0])]:
        chart.add_bar(name=key.title(), x=selected["metric"], y=selected[key], marker_color=color)
    chart.update_layout(title="Before-and-after data quality", barmode="group")
    return chart
