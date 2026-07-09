"""Sistema de alertas automáticos para o portfólio."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd


# ---------------------------------------------------------------------------
# Definição das regras de alerta
# Cada regra: (nome, coluna, condição, severidade, mensagem)
# ---------------------------------------------------------------------------

_AlertRule = tuple[str, str, Any, str, str]

_ALERT_RULES: list[_AlertRule] = [
    (
        "P/L negativo",
        "pl_projetado",
        lambda v: v < 0,
        "warning",
        "Empresa com prejuízo projetado",
    ),
    (
        "P/L muito baixo",
        "pl_projetado",
        lambda v: 0 < v < 5,
        "info",
        "P/L muito atrativo",
    ),
    (
        "DY excepcional",
        "dy",
        lambda v: v > 10,
        "info",
        "Dividend Yield excepcional",
    ),
    (
        "Dívida elevada",
        "div_liq_ebitda",
        lambda v: v > 3,
        "warning",
        "Dívida líquida elevada em relação ao EBITDA",
    ),
    (
        "Caixa líquido",
        "div_liq_ebitda",
        lambda v: v < 0,
        "info",
        "Caixa líquido (dívida líquida negativa)",
    ),
    (
        "CAGR negativo",
        "cagr_lucros_5a",
        lambda v: v < 0,
        "warning",
        "Lucros em queda",
    ),
    (
        "CAGR alto",
        "cagr_lucros_5a",
        lambda v: v > 20,
        "info",
        "Crescimento acelerado",
    ),
    (
        "Grande desconto Bazin",
        "margem_seguranca",
        lambda v: v > 30,
        "opportunity",
        "Grande desconto em relação ao preço teto de Bazin",
    ),
    (
        "Acima do preço teto",
        "margem_seguranca",
        lambda v: v < 0,
        "warning",
        "Acima do preço teto",
    ),
    (
        "P/L muito acima da média",
        "desvio_pl",
        lambda v: v > 30,
        "warning",
        "P/L muito acima da média histórica",
    ),
    (
        "P/L muito abaixo da média",
        "desvio_pl",
        lambda v: v < -30,
        "opportunity",
        "P/L muito abaixo da média histórica",
    ),
]


def check_alerts(df: pd.DataFrame) -> list[dict]:
    """Verifica cada ação contra as regras de alerta.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame com colunas canônicas.

    Returns
    -------
    list[dict]
        Lista de alertas, cada um com as chaves:
        ``ticker``, ``empresa``, ``alert_name``, ``severity``
        (info / warning / danger / opportunity), ``message`` e ``value``.
    """

    alerts: list[dict] = []

    for _, row in df.iterrows():
        ticker = row.get("ticker", "")
        empresa = row.get("empresa", "")

        for alert_name, col, condition, severity, message in _ALERT_RULES:
            if col not in df.columns:
                continue

            value = row.get(col)

            # Ignorar valores ausentes / não-numéricos
            if value is None or (isinstance(value, float) and math.isnan(value)):
                continue

            try:
                if condition(value):
                    alerts.append(
                        {
                            "ticker": ticker,
                            "empresa": empresa,
                            "alert_name": alert_name,
                            "severity": severity,
                            "message": message,
                            "value": value,
                        }
                    )
            except (TypeError, ValueError):
                continue

    return alerts
