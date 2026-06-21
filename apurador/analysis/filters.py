"""Filtros clássicos de investimento (Bazin, Graham, Conservador, Magic Formula)."""

from __future__ import annotations

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Filtro Bazin
# ---------------------------------------------------------------------------

def apply_bazin_filter(
    df: pd.DataFrame,
    min_dy: float = 6.0,
) -> pd.DataFrame:
    """Filtro de Décio Bazin: ações com alto Dividend Yield e preço abaixo do teto.

    Critérios:
    - ``dy >= min_dy``
    - Possui ``preco_teto`` e ``margem_seguranca`` válidos

    Colunas adicionadas:
    - ``desconto_pct``: margem de segurança (positivo = desconto)
    - ``desconto_reais``: diferença em R$ entre preço teto e cotação

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame com colunas canônicas.
    min_dy : float
        Dividend Yield mínimo (em %).

    Returns
    -------
    pd.DataFrame
        Ações qualificadas, ordenadas por ``margem_seguranca`` decrescente.
    """

    required = {"dy", "preco_teto", "margem_seguranca", "cotacao"}
    if not required.issubset(df.columns):
        missing = required - set(df.columns)
        raise KeyError(f"Colunas ausentes no DataFrame: {missing}")

    mask = (
        df["dy"].notna()
        & (df["dy"] >= min_dy)
        & df["preco_teto"].notna()
        & df["margem_seguranca"].notna()
    )

    result = df.loc[mask].copy()

    # Desconto / prêmio vs preço teto
    result["desconto_pct"] = result["margem_seguranca"]
    result["desconto_reais"] = result["preco_teto"] - result["cotacao"]

    result = result.sort_values("margem_seguranca", ascending=False).reset_index(
        drop=True
    )

    return result


# ---------------------------------------------------------------------------
# Filtro Graham simplificado
# ---------------------------------------------------------------------------

def apply_graham_filter(df: pd.DataFrame) -> pd.DataFrame:
    """Filtro inspirado em Benjamin Graham (simplificado para os dados disponíveis).

    Critérios:
    - ``pl_projetado > 0`` e ``pl_projetado <= 15``
    - ``div_liq_ebitda >= 0`` e ``div_liq_ebitda <= 3``
    - Usa a coluna ``margem_seguranca`` (derivada do preço teto da planilha)
      como proxy de margem de segurança intrínseca.

    Returns
    -------
    pd.DataFrame
        Ações qualificadas, ordenadas por ``margem_seguranca`` decrescente.
    """

    required = {"pl_projetado", "div_liq_ebitda", "margem_seguranca"}
    if not required.issubset(df.columns):
        missing = required - set(df.columns)
        raise KeyError(f"Colunas ausentes no DataFrame: {missing}")

    mask = (
        df["pl_projetado"].notna()
        & (df["pl_projetado"] > 0)
        & (df["pl_projetado"] <= 15)
        & df["div_liq_ebitda"].notna()
        & (df["div_liq_ebitda"] >= 0)
        & (df["div_liq_ebitda"] <= 3)
        & df["margem_seguranca"].notna()
    )

    result = df.loc[mask].copy()
    result = result.sort_values("margem_seguranca", ascending=False).reset_index(
        drop=True
    )

    return result


# ---------------------------------------------------------------------------
# Filtro Conservador
# ---------------------------------------------------------------------------

def apply_conservative_filter(df: pd.DataFrame) -> pd.DataFrame:
    """Filtro conservador: P/L baixo, lucros crescentes, baixa dívida e bom DY.

    Critérios:
    - ``pl_projetado > 0`` e ``pl_projetado < 10``
    - ``cagr_lucros_5a > 0``
    - ``div_liq_ebitda >= 0`` e ``div_liq_ebitda < 2``
    - ``dy > 4``

    Returns
    -------
    pd.DataFrame
        Ações qualificadas, ordenadas por ``score`` (se disponível) ou
        ``margem_seguranca`` decrescente.
    """

    required = {"pl_projetado", "cagr_lucros_5a", "div_liq_ebitda", "dy"}
    if not required.issubset(df.columns):
        missing = required - set(df.columns)
        raise KeyError(f"Colunas ausentes no DataFrame: {missing}")

    mask = (
        df["pl_projetado"].notna()
        & (df["pl_projetado"] > 0)
        & (df["pl_projetado"] < 10)
        & df["cagr_lucros_5a"].notna()
        & (df["cagr_lucros_5a"] > 0)
        & df["div_liq_ebitda"].notna()
        & (df["div_liq_ebitda"] >= 0)
        & (df["div_liq_ebitda"] < 2)
        & df["dy"].notna()
        & (df["dy"] > 4)
    )

    result = df.loc[mask].copy()

    # Ordenar por score se disponível, senão por margem de segurança
    if "score" in result.columns and result["score"].notna().any():
        sort_col = "score"
    elif "margem_seguranca" in result.columns:
        sort_col = "margem_seguranca"
    else:
        sort_col = "dy"

    result = result.sort_values(sort_col, ascending=False).reset_index(drop=True)

    return result


# ---------------------------------------------------------------------------
# Fórmula Mágica (Magic Formula — Greenblatt simplificada)
# ---------------------------------------------------------------------------

_FINANCIAL_SECTOR_KEYWORDS = ("Banco", "Financeiro", "Seguros")


def apply_magic_formula(df: pd.DataFrame) -> pd.DataFrame:
    """Fórmula Mágica de Joel Greenblatt (adaptada aos dados disponíveis).

    Metodologia:
    1. Exclui setor financeiro (contém "Banco", "Financeiro" ou "Seguros").
    2. Earnings Yield rank: ``1 / pl_projetado`` (maior = melhor → rank 1).
    3. CAGR rank: ``cagr_lucros_5a`` (maior = melhor → rank 1).
    4. Rank combinado = soma dos dois ranks.
    5. Retorna as top 20 ações pelo menor rank combinado.

    Returns
    -------
    pd.DataFrame
        Top 20 ações pela Fórmula Mágica com colunas adicionais
        ``earnings_yield``, ``rank_ey``, ``rank_cagr`` e ``rank_combined``.
    """

    required = {"pl_projetado", "cagr_lucros_5a", "setor"}
    if not required.issubset(df.columns):
        missing = required - set(df.columns)
        raise KeyError(f"Colunas ausentes no DataFrame: {missing}")

    # Excluir setor financeiro
    sector_mask = df["setor"].notna() & ~df["setor"].str.contains(
        "|".join(_FINANCIAL_SECTOR_KEYWORDS), case=False, na=False
    )

    # Apenas P/L positivo para earnings yield fazer sentido
    value_mask = (
        df["pl_projetado"].notna()
        & (df["pl_projetado"] > 0)
        & df["cagr_lucros_5a"].notna()
    )

    result = df.loc[sector_mask & value_mask].copy()

    if result.empty:
        return result

    # Earnings Yield = 1 / P/L (quanto maior, melhor)
    result["earnings_yield"] = 1.0 / result["pl_projetado"]

    # Ranking: rank 1 = melhor (maior earnings yield, maior CAGR)
    result["rank_ey"] = result["earnings_yield"].rank(
        ascending=False, method="min"
    ).astype(int)

    result["rank_cagr"] = result["cagr_lucros_5a"].rank(
        ascending=False, method="min"
    ).astype(int)

    result["rank_combined"] = result["rank_ey"] + result["rank_cagr"]

    result = (
        result.sort_values("rank_combined", ascending=True)
        .head(20)
        .reset_index(drop=True)
    )

    return result
