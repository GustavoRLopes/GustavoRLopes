"""Column and value normalization for Brazilian investment data."""

import logging
import re
import unicodedata

import pandas as pd

try:
    from unidecode import unidecode
except ImportError:  # pragma: no cover
    # Lightweight fallback: strip combining marks via NFD decomposition.
    def unidecode(text: str) -> str:  # type: ignore[misc]
        nfkd = unicodedata.normalize("NFKD", text)
        return "".join(c for c in nfkd if not unicodedata.combining(c))

from apurador.config import COLUMN_ALIASES, PERCENTAGE_FIELDS

logger = logging.getLogger(__name__)

# Pre-built lookup tables (created once at import time)
_EXACT: dict[str, str] = dict(COLUMN_ALIASES)
_LOWER: dict[str, str] = {k.lower(): v for k, v in COLUMN_ALIASES.items()}
_ASCII: dict[str, str] = {
    unidecode(k).lower(): v for k, v in COLUMN_ALIASES.items()
}

# Common sub-string patterns for fuzzy/partial matching.  Each tuple is
# (pattern_substring, canonical_name).  Order matters -- first match wins.
_PARTIAL_PATTERNS: list[tuple[str, str]] = [
    ("margem", "margem_seguranca"),
    ("seguranca", "margem_seguranca"),
    ("segurança", "margem_seguranca"),
    ("preco teto", "preco_teto"),
    ("preço teto", "preco_teto"),
    ("preco-teto", "preco_teto"),
    ("cotacao", "cotacao"),
    ("cotação", "cotacao"),
    ("dividend yield", "dy"),
    ("div yield", "dy"),
    ("payout", "payout"),
    ("cagr", "cagr_lucros_5a"),
    ("lucro liquido", "lucro_liquido"),
    ("lucro líquido", "lucro_liquido"),
    ("valor de mercado", "valor_mercado"),
    ("valor mercado", "valor_mercado"),
    ("ebitda", "div_liq_ebitda"),
    ("ticker", "ticker"),
    ("empresa", "empresa"),
    ("setor", "setor"),
    ("acoes", "qtd_acoes"),
    ("ações", "qtd_acoes"),
]


def _match_column(col: str) -> str | None:
    """Try to match *col* to a canonical name through progressively fuzzier strategies."""
    # 1. Exact match
    if col in _EXACT:
        return _EXACT[col]

    # 2. Case-insensitive
    lower = col.lower()
    if lower in _LOWER:
        return _LOWER[lower]

    # 3. ASCII (accent-stripped), case-insensitive
    ascii_lower = unidecode(col).lower()
    if ascii_lower in _ASCII:
        return _ASCII[ascii_lower]

    # 4. Partial / fuzzy substring match
    for pattern, canonical in _PARTIAL_PATTERNS:
        if pattern in lower or pattern in ascii_lower:
            return canonical

    return None


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Rename DataFrame columns to canonical internal names.

    The function applies a multi-step matching strategy:
      1. Exact match against ``COLUMN_ALIASES``
      2. Case-insensitive match
      3. Accent-removed (unidecoded) match
      4. Partial / fuzzy sub-string match

    Columns that cannot be matched are kept as-is and logged as warnings.

    Parameters
    ----------
    df:
        Input DataFrame (not modified in place).

    Returns
    -------
    pd.DataFrame
        A new DataFrame with renamed columns.
    """
    rename_map: dict[str, str] = {}
    used_canonical: set[str] = set()

    for col in df.columns:
        stripped = col.strip() if isinstance(col, str) else str(col)
        canonical = _match_column(stripped)

        if canonical is not None and canonical not in used_canonical:
            rename_map[col] = canonical
            used_canonical.add(canonical)
        elif canonical is not None and canonical in used_canonical:
            logger.warning(
                "Column '%s' maps to '%s' which is already used; keeping original name.",
                col,
                canonical,
            )
        else:
            logger.warning("Unmatched column: '%s'", col)

    return df.rename(columns=rename_map)


# ---------------------------------------------------------------------------
# Value normalization
# ---------------------------------------------------------------------------

# Sentinel values that should become NaN
_NA_SENTINELS = {"", "-", "N/A", "n/a", "N/a", "NA", "na", "--", "---"}

# Regex to detect R$ prefix
_RE_CURRENCY = re.compile(r"^\s*R\$\s*")

# Regex to detect percentage suffix
_RE_PERCENT = re.compile(r"%\s*$")

# Brazilian large-number format: digits grouped by periods, optional comma-decimal
_RE_BRAZILIAN_NUM = re.compile(r"^-?\s*\d{1,3}(?:\.\d{3})+(?:,\d+)?$")


def _parse_brazilian_string(value: str) -> float | None:
    """Parse a single Brazilian-formatted string to float, or return None."""
    text = value.strip()

    if text in _NA_SENTINELS:
        return None  # will become NaN

    # Strip currency prefix
    text = _RE_CURRENCY.sub("", text).strip()

    # Strip percentage suffix (keep the number as-is)
    text = _RE_PERCENT.sub("", text).strip()

    if not text:
        return None

    # Handle Brazilian thousand/decimal format
    if _RE_BRAZILIAN_NUM.match(text):
        text = text.replace(".", "").replace(",", ".")
    elif "," in text and "." not in text:
        # Simple comma-as-decimal, e.g. "12,34"
        text = text.replace(",", ".")

    try:
        return float(text)
    except ValueError:
        return None


def normalize_values(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and convert cell values in the DataFrame.

    Processing steps:
      1. Replace sentinel strings (empty, ``"-"``, ``"N/A"``) with ``NaN``.
      2. For string columns containing ``"R$"``, strip the prefix and
         convert to ``float``.
      3. For string columns containing ``"%"``, strip the suffix and
         convert to ``float`` (percentage value, not decimal).
      4. Convert Brazilian number formats (period as thousands separator,
         comma as decimal separator).
      5. Cast all numeric-looking columns to ``float64``.

    Parameters
    ----------
    df:
        Input DataFrame (not modified in place).

    Returns
    -------
    pd.DataFrame
        A new DataFrame with cleaned / converted values.
    """
    df = df.copy()

    for col in df.columns:
        series = df[col]

        if pd.api.types.is_numeric_dtype(series):
            df[col] = series.astype("float64")
            if col in PERCENTAGE_FIELDS:
                non_null = df[col].dropna()
                if not non_null.empty and non_null.abs().max() <= 1.5:
                    df[col] = df[col] * 100
            continue

        if not pd.api.types.is_string_dtype(series) and series.dtype != object:
            continue

        # Check if the column has any string markers that need conversion
        str_vals = series.dropna().astype(str)
        if str_vals.empty:
            continue

        has_currency = str_vals.str.contains(r"R\$", regex=True, na=False).any()
        has_percent = str_vals.str.contains(r"%", regex=False, na=False).any()
        # Also check for Brazilian number patterns or simple numeric strings
        has_numeric_pattern = str_vals.str.match(
            r"^\s*-?\s*[\d.,]+\s*$", na=False
        ).any()

        if has_currency or has_percent or has_numeric_pattern:
            converted = series.map(
                lambda v: _parse_brazilian_string(str(v))
                if pd.notna(v)
                else None
            )
            # If at least some values converted successfully, use the result
            if converted.notna().any():
                df[col] = converted.astype("float64")
                continue

        # Replace sentinels in remaining object columns
        df[col] = series.replace(
            {s: pd.NA for s in _NA_SENTINELS}  # type: ignore[arg-type]
        )

    return df
