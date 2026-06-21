"""File loading utilities for Brazilian investment data spreadsheets."""

import logging
import re
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def _convert_brazilian_value(value: str) -> str | float:
    """Convert a single Brazilian-formatted string value to a numeric type.

    Handles:
      - "R$ 1.234.567,89" -> 1234567.89
      - "18.6%" -> 18.6
      - "123.728.626,00" -> 123728626.00
      - Plain numbers pass through unchanged
    """
    if not isinstance(value, str):
        return value

    original = value.strip()
    if not original:
        return original

    # Strip R$ prefix (with optional whitespace / non-breaking spaces)
    text = re.sub(r"^R\$\s*", "", original)

    # Strip percentage suffix – keep the number, caller decides semantics
    is_pct = text.endswith("%")
    if is_pct:
        text = text[:-1].strip()

    # Detect Brazilian large-number format:
    # Pattern has period(s) as thousands separator and comma as decimal.
    # Examples: "1.234,56", "123.728.626,00", "1.234"
    # We distinguish from a plain decimal like "18.6" by requiring the
    # period-separated groups to be exactly 3 digits.
    brazilian_number_re = re.compile(
        r"^-?\s*\d{1,3}(?:\.\d{3})+(?:,\d+)?$"
    )

    if brazilian_number_re.match(text):
        # Remove thousand separators (periods), replace decimal comma
        text = text.replace(".", "").replace(",", ".")
    elif "," in text and "." not in text:
        # Simple comma-decimal without thousands separator: "1234,56"
        text = text.replace(",", ".")

    try:
        return float(text)
    except ValueError:
        return original


def _try_convert_series(series: pd.Series) -> pd.Series:
    """Attempt Brazilian number conversion on a pandas Series.

    Only converts the series if at least some values look like Brazilian
    formatted numbers (contain R$, %, or the thousand-separator pattern).
    """
    if not pd.api.types.is_string_dtype(series) and series.dtype != object:
        return series

    sample = series.dropna().head(50)
    if sample.empty:
        return series

    # Check if any values look like they need Brazilian conversion
    needs_conversion = sample.astype(str).str.contains(
        r"R\$|%|\d\.\d{3}", regex=True, na=False
    ).any()

    if not needs_conversion:
        return series

    converted = series.apply(_convert_brazilian_value)

    # Try to cast the whole series to numeric after conversion
    numeric = pd.to_numeric(converted, errors="coerce")
    # If we managed to convert at least half of non-null values, use numeric
    non_null = converted.notna().sum()
    numeric_non_null = numeric.notna().sum()
    if non_null > 0 and numeric_non_null / non_null >= 0.5:
        return numeric

    return converted


def load_file(file_path: str) -> pd.DataFrame:
    """Load a CSV or XLSX file and return a raw DataFrame.

    Auto-detects format by extension.  For XLSX files the sheet named
    "Dados" is preferred when it exists; otherwise the first sheet is used.
    For CSV files the function tries semicolon, comma, and tab separators
    in order.

    Brazilian number formats (R$ prefix, percentage suffix, period as
    thousands separator, comma as decimal) are converted automatically.

    Parameters
    ----------
    file_path:
        Path to the input file (.csv or .xlsx / .xls).

    Returns
    -------
    pd.DataFrame
        The loaded (and lightly cleaned) DataFrame.

    Raises
    ------
    FileNotFoundError
        If *file_path* does not exist.
    ValueError
        If the file extension is not supported or the file is empty.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    suffix = path.suffix.lower()

    if suffix in (".xlsx", ".xls"):
        df = _load_excel(path)
    elif suffix == ".csv":
        df = _load_csv(path)
    else:
        raise ValueError(
            f"Unsupported file extension '{suffix}'. Use .csv, .xlsx, or .xls."
        )

    if df.empty:
        raise ValueError(f"The file '{file_path}' produced an empty DataFrame.")

    # Apply Brazilian number conversion column-by-column
    for col in df.columns:
        df[col] = _try_convert_series(df[col])

    logger.info(
        "Loaded %d rows x %d columns from '%s'",
        len(df),
        len(df.columns),
        file_path,
    )

    return df


# ---- private helpers --------------------------------------------------------


def _find_header_row(path: Path, sheet: str) -> int:
    """Detect the header row by looking for known column names."""
    known_headers = {"empresa", "código", "codigo", "ticker", "ação", "acao", "atuação", "atuacao"}
    df_preview = pd.read_excel(path, sheet_name=sheet, header=None, nrows=10, engine="openpyxl")
    for idx, row in df_preview.iterrows():
        values = [str(v).strip().lower() for v in row if v is not None and str(v).strip()]
        if any(v in known_headers for v in values):
            return int(idx)
    return 0


def _load_excel(path: Path) -> pd.DataFrame:
    """Load an Excel workbook, preferring the 'Dados' sheet."""
    xls = pd.ExcelFile(path, engine="openpyxl")
    sheet_names = xls.sheet_names

    if "Dados" in sheet_names:
        sheet = "Dados"
        logger.info("Using sheet 'Dados' from '%s'", path.name)
    else:
        sheet = sheet_names[0]
        logger.info(
            "Sheet 'Dados' not found; using first sheet '%s' from '%s'",
            sheet,
            path.name,
        )

    header_row = _find_header_row(path, sheet)
    logger.info("Detected header at row %d", header_row)

    df = pd.read_excel(xls, sheet_name=sheet, header=header_row)
    return df


def _load_csv(path: Path) -> pd.DataFrame:
    """Load a CSV, auto-detecting the separator."""
    separators = [";", ",", "\t"]

    for sep in separators:
        try:
            df = pd.read_csv(
                path,
                sep=sep,
                dtype=str,
                encoding="utf-8",
                on_bad_lines="warn",
            )
        except UnicodeDecodeError:
            df = pd.read_csv(
                path,
                sep=sep,
                dtype=str,
                encoding="latin-1",
                on_bad_lines="warn",
            )

        # A successful separator should produce more than one column
        # (unless the file genuinely has a single column).
        if len(df.columns) > 1:
            logger.info(
                "CSV loaded with separator %r (%d columns)",
                sep,
                len(df.columns),
            )
            return df

    # Fallback: return the last attempt (tab) even if single-column
    logger.warning(
        "Could not auto-detect CSV separator for '%s'; "
        "falling back to tab-separated with %d column(s).",
        path.name,
        len(df.columns),
    )
    return df
