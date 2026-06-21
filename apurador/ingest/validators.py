"""Data validation for ingested Brazilian investment DataFrames."""

import logging

import pandas as pd

logger = logging.getLogger(__name__)

# Canonical numeric indicator columns (everything except identifiers).
_NUMERIC_INDICATORS = {
    "qtd_acoes",
    "valor_mercado",
    "lucro_liquido",
    "pl_projetado",
    "pl_medio_10a",
    "desvio_pl",
    "cagr_lucros_5a",
    "div_liq_ebitda",
    "lpa",
    "payout",
    "dpa",
    "dy",
    "cotacao",
    "preco_teto",
    "margem_seguranca",
}

_MIN_NUMERIC_COLUMNS = 2
_HIGH_MISSING_THRESHOLD = 0.50


def validate_data(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, list[str]]:
    """Validate and clean a normalised investment DataFrame.

    Checks performed:
      1. The ``ticker`` column must be present (raises ``ValueError`` if not).
      2. Rows with empty / NaN ticker values are removed.
      3. Duplicate tickers are removed (first occurrence kept).
      4. At least *ticker* plus two numeric indicator columns must exist.
      5. Columns with more than 50 % missing values generate a warning.

    Parameters
    ----------
    df:
        A DataFrame that has already been through column and value
        normalisation (see :mod:`apurador.ingest.normalizer`).

    Returns
    -------
    tuple[pd.DataFrame, list[str]]
        A ``(cleaned_df, warnings)`` pair.  ``warnings`` is a list of
        human-readable warning strings (may be empty).

    Raises
    ------
    ValueError
        If the ``ticker`` column is missing.
    """
    warnings: list[str] = []
    df = df.copy()

    # ---- 1. Ticker column must exist ----------------------------------------
    if "ticker" not in df.columns:
        raise ValueError(
            "Required column 'ticker' not found in the DataFrame. "
            "Available columns: " + ", ".join(str(c) for c in df.columns)
        )

    # ---- 2. Remove rows with empty / NaN ticker ----------------------------
    before = len(df)
    df["ticker"] = df["ticker"].astype(str).str.strip()
    df = df[df["ticker"].notna() & (df["ticker"] != "") & (df["ticker"] != "nan")]
    dropped_empty = before - len(df)
    if dropped_empty:
        msg = f"Removed {dropped_empty} row(s) with empty ticker."
        warnings.append(msg)
        logger.warning(msg)

    # ---- 3. Remove duplicate tickers (keep first) ---------------------------
    before = len(df)
    df = df.drop_duplicates(subset="ticker", keep="first")
    dropped_dupes = before - len(df)
    if dropped_dupes:
        msg = f"Removed {dropped_dupes} duplicate ticker(s)."
        warnings.append(msg)
        logger.warning(msg)

    # ---- 4. Minimum column check --------------------------------------------
    present_numeric = [c for c in df.columns if c in _NUMERIC_INDICATORS]
    if len(present_numeric) < _MIN_NUMERIC_COLUMNS:
        msg = (
            f"Only {len(present_numeric)} numeric indicator column(s) found "
            f"({present_numeric}); expected at least {_MIN_NUMERIC_COLUMNS}. "
            "Results may be unreliable."
        )
        warnings.append(msg)
        logger.warning(msg)

    # ---- 5. High-missing-value columns --------------------------------------
    for col in df.columns:
        missing_frac = df[col].isna().mean()
        if missing_frac > _HIGH_MISSING_THRESHOLD:
            pct = missing_frac * 100
            msg = (
                f"Column '{col}' has {pct:.1f}% missing values "
                f"(threshold: {_HIGH_MISSING_THRESHOLD * 100:.0f}%)."
            )
            warnings.append(msg)
            logger.warning(msg)

    df = df.reset_index(drop=True)
    return df, warnings
