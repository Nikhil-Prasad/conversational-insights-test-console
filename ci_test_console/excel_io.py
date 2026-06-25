from __future__ import annotations

from io import BytesIO
from typing import Any

import pandas as pd

REQUIRED_EMAIL_COLUMNS = {"subject", "body"}
OPTIONAL_EMAIL_COLUMNS = {"email_id", "sender", "expected_intent", "notes"}


def read_uploaded_table(uploaded_file: Any) -> pd.DataFrame:
    """Read a Streamlit uploaded CSV/XLSX file into a DataFrame."""
    name = getattr(uploaded_file, "name", "").lower()
    if name.endswith(".csv"):
        return pd.read_csv(uploaded_file)
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(uploaded_file)
    raise ValueError("Unsupported file type. Upload a .csv, .xlsx, or .xls file.")


def validate_email_table(df: pd.DataFrame) -> list[str]:
    errors: list[str] = []
    missing = REQUIRED_EMAIL_COLUMNS - set(df.columns)
    if missing:
        errors.append(f"Missing required column(s): {', '.join(sorted(missing))}")
    if df.empty:
        errors.append("Uploaded file contains no rows.")
    return errors


def normalize_cell(value: Any) -> str:
    if pd.isna(value):
        return ""
    return str(value)


def dataframe_to_excel_bytes(df: pd.DataFrame, sheet_name: str = "Results") -> bytes:
    """Serialize a DataFrame to a basic XLSX file for download."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        export_df = df.copy()
        for col in export_df.columns:
            if export_df[col].dtype == "object":
                export_df[col] = export_df[col].map(
                    lambda value: str(value) if isinstance(value, (dict, list)) else value
                )
        export_df.to_excel(writer, index=False, sheet_name=sheet_name)
        worksheet = writer.sheets[sheet_name]
        for idx, column in enumerate(export_df.columns):
            values = export_df[column].astype(str).head(200).tolist()
            max_len = max([len(str(column)), *(len(v) for v in values)], default=10)
            worksheet.set_column(idx, idx, min(max(max_len + 2, 10), 60))
    return output.getvalue()
