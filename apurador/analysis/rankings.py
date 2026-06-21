"""Gerador de rankings por indicador para o universo de ações."""

from __future__ import annotations

import pandas as pd


# ---------------------------------------------------------------------------
# Definição dos rankings
# Cada tupla: (título em pt-BR, coluna, ascending, filtro opcional)
# ---------------------------------------------------------------------------
_RANKING_DEFS: list[dict] = [
    {
        "title": "Menor P/L Projetado",
        "field": "pl_projetado",
        "ascending": True,
        "filter_fn": lambda s: s > 0,
    },
    {
        "title": "Maior Desvio Negativo do P/L",
        "field": "desvio_pl",
        "ascending": True,
        "filter_fn": None,
    },
    {
        "title": "Maior Dividend Yield",
        "field": "dy",
        "ascending": False,
        "filter_fn": None,
    },
    {
        "title": "Maior CAGR de Lucros 5 anos",
        "field": "cagr_lucros_5a",
        "ascending": False,
        "filter_fn": None,
    },
    {
        "title": "Menor Dívida Líq./EBITDA",
        "field": "div_liq_ebitda",
        "ascending": True,
        "filter_fn": lambda s: s >= 0,
    },
    {
        "title": "Maior Payout",
        "field": "payout",
        "ascending": False,
        "filter_fn": None,
    },
    {
        "title": "Maior Margem de Segurança",
        "field": "margem_seguranca",
        "ascending": False,
        "filter_fn": None,
    },
    {
        "title": "Maior LPA",
        "field": "lpa",
        "ascending": False,
        "filter_fn": None,
    },
    {
        "title": "Menor Cotação vs Preço Teto",
        "field": "margem_seguranca",
        "ascending": True,
        "filter_fn": None,
    },
    {
        "title": "Maior Valor de Mercado",
        "field": "valor_mercado",
        "ascending": False,
        "filter_fn": None,
    },
]


def generate_rankings(
    df: pd.DataFrame,
    top_n: int = 20,
) -> list[dict]:
    """Gera listas ranqueadas para cada indicador numérico.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame com colunas canônicas do apurador.
    top_n : int
        Quantidade de ações no topo de cada ranking.

    Returns
    -------
    list[dict]
        Cada elemento contém ``title``, ``field``, ``ascending`` e ``data``
        (lista de dicts com rank, ticker, empresa, setor, value).
    """

    results: list[dict] = []

    for defn in _RANKING_DEFS:
        field: str = defn["field"]
        if field not in df.columns:
            continue

        subset = df.dropna(subset=[field]).copy()

        # Aplicar filtro opcional (ex.: excluir P/L negativo)
        filter_fn = defn.get("filter_fn")
        if filter_fn is not None:
            mask = subset[field].apply(filter_fn)
            subset = subset.loc[mask]

        if subset.empty:
            continue

        sorted_df = subset.sort_values(
            by=field,
            ascending=defn["ascending"],
        ).head(top_n)

        data: list[dict] = []
        for rank, (_, row) in enumerate(sorted_df.iterrows(), start=1):
            data.append(
                {
                    "rank": rank,
                    "ticker": row.get("ticker", ""),
                    "empresa": row.get("empresa", ""),
                    "setor": row.get("setor", ""),
                    "value": row[field],
                }
            )

        results.append(
            {
                "title": defn["title"],
                "field": field,
                "ascending": defn["ascending"],
                "data": data,
            }
        )

    return results
