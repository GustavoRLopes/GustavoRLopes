"""Análise setorial do universo de ações."""

from __future__ import annotations

import numpy as np
import pandas as pd


def analyze_sectors(df: pd.DataFrame) -> pd.DataFrame:
    """Agrupa ações por setor e calcula estatísticas resumidas.

    Para cada setor calcula:
    - Quantidade de ações
    - Médias de P/L projetado, DY, CAGR lucros, Dív. Líq./EBITDA e
      Margem de segurança
    - Melhor ação (pela ``score`` se disponível, senão por
      ``margem_seguranca``)

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame com colunas canônicas.

    Returns
    -------
    pd.DataFrame
        Resumo setorial com uma linha por setor, ordenado por quantidade
        decrescente.
    """

    if "setor" not in df.columns:
        raise KeyError("Coluna 'setor' não encontrada no DataFrame.")

    # Colunas para agregar (apenas as presentes no DataFrame)
    agg_cols = {
        "pl_projetado": "P/L Médio",
        "dy": "DY Médio (%)",
        "cagr_lucros_5a": "CAGR Médio (%)",
        "div_liq_ebitda": "Dív.Líq./EBITDA Médio",
        "margem_seguranca": "Margem Seg. Média (%)",
    }

    available_cols = {c: label for c, label in agg_cols.items() if c in df.columns}

    grouped = df.groupby("setor", dropna=False)

    # Montar dicionário de agregações
    agg_dict: dict = {}
    agg_dict["ticker"] = "count"
    for col in available_cols:
        agg_dict[col] = "mean"

    summary = grouped.agg(agg_dict).rename(columns={"ticker": "qtd_acoes"})

    # Renomear colunas de média
    rename_map = {col: label for col, label in available_cols.items()}
    summary = summary.rename(columns=rename_map)

    # Arredondar valores
    numeric_cols = summary.select_dtypes(include="number").columns
    summary[numeric_cols] = summary[numeric_cols].round(2)

    # Encontrar melhor ação por setor
    best_col = _pick_best_column(df)
    if best_col is not None:
        best_stocks = (
            grouped.apply(
                lambda g: _best_in_group(g, best_col),
                include_groups=False,
            )
        )
        summary["melhor_acao"] = best_stocks
    else:
        summary["melhor_acao"] = np.nan

    summary = summary.sort_values("qtd_acoes", ascending=False).reset_index()

    return summary


def _pick_best_column(df: pd.DataFrame) -> str | None:
    """Escolhe a coluna usada para determinar a melhor ação do setor."""
    if "score" in df.columns and df["score"].notna().any():
        return "score"
    if "margem_seguranca" in df.columns:
        return "margem_seguranca"
    return None


def _best_in_group(group: pd.DataFrame, col: str) -> str:
    """Retorna o ticker da melhor ação do grupo pelo indicador escolhido."""
    valid = group.dropna(subset=[col])
    if valid.empty:
        return ""
    idx = valid[col].idxmax()
    # Acessar o DataFrame original (group vem do groupby)
    row = group.loc[idx] if idx in group.index else valid.iloc[0]
    ticker = row.get("ticker", "")
    return str(ticker)
