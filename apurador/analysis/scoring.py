"""Motor de pontuação composta multi-fator usando percentis."""

from __future__ import annotations

import numpy as np
import pandas as pd

from apurador.config import SCORE_PROFILES


def compute_scores(
    df: pd.DataFrame,
    profile: str = "balanced",
) -> pd.DataFrame:
    """Calcula pontuação composta para cada ação conforme o perfil escolhido.

    Etapas:
    1. Para cada indicador no perfil, calcula o rank percentil (0-100).
    2. Se ``direction == -1`` (menor é melhor), inverte: ``100 - percentil``.
    3. Multiplica cada percentil pelo peso do indicador.
    4. Soma ponderada normalizada para 0-100.
    5. Valores ausentes são ignorados e os pesos renormalizados.
    6. Adiciona colunas ``score`` e ``score_rank`` ao DataFrame.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame com colunas canônicas.
    profile : str
        Nome do perfil de pontuação (``value``, ``growth``, ``dividend``,
        ``balanced``).

    Returns
    -------
    pd.DataFrame
        Cópia do DataFrame original acrescida de ``score`` e ``score_rank``,
        ordenada por ``score`` decrescente.

    Raises
    ------
    ValueError
        Se o perfil solicitado não existir em ``SCORE_PROFILES``.
    """

    if profile not in SCORE_PROFILES:
        available = ", ".join(sorted(SCORE_PROFILES.keys()))
        raise ValueError(
            f"Perfil '{profile}' não encontrado. Perfis disponíveis: {available}"
        )

    weights_def = SCORE_PROFILES[profile]
    result = df.copy()

    # Armazena percentis ponderados e flags de disponibilidade por ação
    weighted_scores = pd.DataFrame(index=result.index, dtype=float)
    weight_available = pd.DataFrame(index=result.index, dtype=float)

    for col, (direction, weight) in weights_def.items():
        if col not in result.columns:
            continue

        series = result[col].copy()
        not_null = series.notna()

        # Rank percentil (0-100) — método min para empates
        percentile = series.rank(pct=True, method="min") * 100

        # Inverter se "menor é melhor"
        if direction == -1:
            percentile = 100 - percentile

        # Ponderar
        weighted = percentile * weight

        # Guardar apenas onde o valor original não é nulo
        weighted_scores[col] = np.where(not_null, weighted, np.nan)
        weight_available[col] = np.where(not_null, weight, np.nan)

    # Soma ponderada com renormalização para dados ausentes
    total_weighted = weighted_scores.sum(axis=1, skipna=True)
    total_weight = weight_available.sum(axis=1, skipna=True)

    # Evitar divisão por zero quando não há indicadores disponíveis
    total_weight_safe = total_weight.replace(0, np.nan)

    # Normalizar para 0-100
    # total_weighted já contém percentis (0-100) ponderados por pesos;
    # dividindo pela soma dos pesos obtemos a média ponderada em escala 0-100.
    result["score"] = total_weighted / total_weight_safe
    result["score"] = result["score"].round(2)

    # Ranking (1 = melhor)
    result["score_rank"] = (
        result["score"]
        .rank(ascending=False, method="min")
        .astype("Int64")
    )

    result = result.sort_values("score", ascending=False).reset_index(drop=True)

    return result
