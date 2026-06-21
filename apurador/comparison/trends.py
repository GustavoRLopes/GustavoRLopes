"""Analise de tendencias historicas a partir de multiplos snapshots."""

from __future__ import annotations

import logging
from typing import Any

from apurador.comparison.snapshots import list_snapshots, load_snapshot

logger = logging.getLogger(__name__)


def _extract_metric_history(
    snapshots_data: list[dict],
    metric: str,
) -> dict[str, list[dict[str, Any]]]:
    """Extrai historico de uma metrica para cada ticker ao longo dos snapshots.

    Returns
    -------
    dict[str, list[dict]]
        Mapa ticker -> lista de ``{"date": str, "value": float|None}``.
    """
    history: dict[str, list[dict[str, Any]]] = {}

    for snap in snapshots_data:
        date = snap.get("metadata", {}).get("date", "")
        data = snap.get("data", {})

        for ticker, record in data.items():
            if ticker not in history:
                history[ticker] = []
            raw = record.get(metric)
            value: float | None = None
            if raw is not None:
                try:
                    value = float(raw)
                except (ValueError, TypeError):
                    pass
            history[ticker].append({"date": date, "value": value})

    return history


def _is_consistently_increasing(values: list[float | None]) -> bool:
    """Verifica se os valores validos formam uma sequencia crescente."""
    clean = [v for v in values if v is not None]
    if len(clean) < 3:
        return False
    for i in range(1, len(clean)):
        if clean[i] <= clean[i - 1]:
            return False
    return True


def _is_consistently_decreasing(values: list[float | None]) -> bool:
    """Verifica se os valores validos formam uma sequencia decrescente."""
    clean = [v for v in values if v is not None]
    if len(clean) < 3:
        return False
    for i in range(1, len(clean)):
        if clean[i] >= clean[i - 1]:
            return False
    return True


def analyze_trends(snapshots_dir: str = "snapshots") -> dict:
    """Analisa tendencias a partir de todos os snapshots disponiveis.

    Requisitos minimos: 3 snapshots para identificar tendencias.

    Parameters
    ----------
    snapshots_dir : str
        Diretorio onde os snapshots estao armazenados.

    Returns
    -------
    dict
        Dicionario com categorias de tendencia:

        - ``margem_seguranca_melhorando`` : Tickers com margem crescente
        - ``pl_diminuindo`` : Tickers com P/L decrescente (ficando mais baratos)
        - ``dy_aumentando`` : Tickers com DY crescente
        - ``mensagem`` : Mensagem informativa (presente quando < 3 snapshots)

        Cada categoria contem lista de dicts com ``ticker`` e ``historico``.
    """
    all_snapshots = list_snapshots(snapshots_dir)

    if len(all_snapshots) < 3:
        return {
            "margem_seguranca_melhorando": [],
            "pl_diminuindo": [],
            "dy_aumentando": [],
            "mensagem": (
                f"Apenas {len(all_snapshots)} snapshot(s) encontrado(s). "
                "Sao necessarios pelo menos 3 para analise de tendencias."
            ),
        }

    # Carregar todos os snapshots
    snapshots_data: list[dict] = []
    for snap_info in all_snapshots:
        try:
            snapshots_data.append(load_snapshot(snap_info["path"]))
        except Exception as exc:
            logger.warning(
                "Erro ao carregar snapshot %s: %s", snap_info["path"], exc
            )

    if len(snapshots_data) < 3:
        return {
            "margem_seguranca_melhorando": [],
            "pl_diminuindo": [],
            "dy_aumentando": [],
            "mensagem": "Snapshots insuficientes apos carga.",
        }

    # --- Margem de seguranca melhorando ---
    ms_history = _extract_metric_history(snapshots_data, "margem_seguranca")
    margem_melhorando: list[dict] = []
    for ticker, entries in ms_history.items():
        values = [e["value"] for e in entries]
        if _is_consistently_increasing(values):
            margem_melhorando.append({
                "ticker": ticker,
                "historico": entries,
            })

    # --- P/L diminuindo (ficando mais barato) ---
    pl_history = _extract_metric_history(snapshots_data, "pl_projetado")
    pl_diminuindo: list[dict] = []
    for ticker, entries in pl_history.items():
        values = [e["value"] for e in entries]
        if _is_consistently_decreasing(values):
            pl_diminuindo.append({
                "ticker": ticker,
                "historico": entries,
            })

    # --- DY aumentando ---
    dy_history = _extract_metric_history(snapshots_data, "dy")
    dy_aumentando: list[dict] = []
    for ticker, entries in dy_history.items():
        values = [e["value"] for e in entries]
        if _is_consistently_increasing(values):
            dy_aumentando.append({
                "ticker": ticker,
                "historico": entries,
            })

    logger.info(
        "Tendencias: margem+=%d, P/L-=%d, DY+=%d",
        len(margem_melhorando),
        len(pl_diminuindo),
        len(dy_aumentando),
    )

    return {
        "margem_seguranca_melhorando": margem_melhorando,
        "pl_diminuindo": pl_diminuindo,
        "dy_aumentando": dy_aumentando,
    }
