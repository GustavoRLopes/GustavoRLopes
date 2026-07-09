"""Estatísticas descritivas e temperatura do mercado."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


# Indicadores numéricos para os quais calcular estatísticas descritivas
_NUMERIC_INDICATORS = [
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
    "valor_mercado",
    "lucro_liquido",
]


def compute_statistics(df: pd.DataFrame) -> dict[str, Any]:
    """Calcula estatísticas descritivas e indicadores de mercado.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame com colunas canônicas.

    Returns
    -------
    dict
        Dicionário estruturado com:

        - ``indicadores``: para cada indicador numérico —
          count, mean, median, std, min, max, Q1, Q3.
        - ``temperatura_mercado``: P/L médio, DY médio,
          percentual de ações com margem > 0.
        - ``contagem_setorial``: contagem de ações por setor.
        - ``resumo_geral``: total de ações, total de setores.
    """

    result: dict[str, Any] = {}

    # -----------------------------------------------------------------
    # 1. Estatísticas descritivas por indicador
    # -----------------------------------------------------------------
    indicadores: dict[str, dict[str, float | int]] = {}

    for col in _NUMERIC_INDICATORS:
        if col not in df.columns:
            continue

        series = df[col].dropna()

        if series.empty:
            continue

        indicadores[col] = {
            "count": int(series.count()),
            "mean": round(float(series.mean()), 4),
            "median": round(float(series.median()), 4),
            "std": round(float(series.std()), 4),
            "min": round(float(series.min()), 4),
            "max": round(float(series.max()), 4),
            "Q1": round(float(series.quantile(0.25)), 4),
            "Q3": round(float(series.quantile(0.75)), 4),
        }

    result["indicadores"] = indicadores

    # -----------------------------------------------------------------
    # 2. Temperatura do mercado
    # -----------------------------------------------------------------
    temperatura: dict[str, float | None] = {}

    if "pl_projetado" in df.columns:
        pl_valid = df["pl_projetado"].dropna()
        pl_positive = pl_valid[pl_valid > 0]
        temperatura["pl_medio"] = (
            round(float(pl_positive.mean()), 2) if not pl_positive.empty else None
        )
    else:
        temperatura["pl_medio"] = None

    if "dy" in df.columns:
        dy_valid = df["dy"].dropna()
        temperatura["dy_medio"] = (
            round(float(dy_valid.mean()), 2) if not dy_valid.empty else None
        )
    else:
        temperatura["dy_medio"] = None

    if "margem_seguranca" in df.columns:
        ms_valid = df["margem_seguranca"].dropna()
        if not ms_valid.empty:
            pct_desconto = (ms_valid > 0).sum() / len(ms_valid) * 100
            temperatura["pct_acoes_com_desconto"] = round(float(pct_desconto), 2)
        else:
            temperatura["pct_acoes_com_desconto"] = None
    else:
        temperatura["pct_acoes_com_desconto"] = None

    result["temperatura_mercado"] = temperatura

    # -----------------------------------------------------------------
    # 3. Contagem por setor
    # -----------------------------------------------------------------
    if "setor" in df.columns:
        contagem = (
            df["setor"]
            .value_counts(dropna=False)
            .rename_axis("setor")
            .reset_index(name="quantidade")
        )
        result["contagem_setorial"] = contagem.to_dict(orient="records")
    else:
        result["contagem_setorial"] = []

    # -----------------------------------------------------------------
    # 4. Resumo geral
    # -----------------------------------------------------------------
    total_acoes = len(df)
    total_setores = df["setor"].nunique(dropna=True) if "setor" in df.columns else 0

    result["resumo_geral"] = {
        "total_acoes": total_acoes,
        "total_setores": total_setores,
    }

    return result
