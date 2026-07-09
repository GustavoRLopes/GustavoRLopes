"""Gerenciamento de snapshots mensais da carteira."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd

logger = logging.getLogger(__name__)


def save_snapshot(
    df: pd.DataFrame,
    date_str: str,
    source_file: str,
    snapshots_dir: str = "snapshots",
) -> str:
    """Salva o DataFrame como snapshot JSON.

    O arquivo e gravado em ``{snapshots_dir}/{date_str}.json`` contendo
    metadados e os dados indexados por ticker.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame com colunas canonicas do apurador.
    date_str : str
        Identificador do periodo (ex.: ``"2026-05"``).
    source_file : str
        Caminho do arquivo de origem utilizado para carregar os dados.
    snapshots_dir : str
        Diretorio onde os snapshots serao armazenados.

    Returns
    -------
    str
        Caminho completo do arquivo JSON criado.
    """
    dir_path = Path(snapshots_dir)
    dir_path.mkdir(parents=True, exist_ok=True)

    # Converte o DataFrame para dict de dicts indexado por ticker
    if "ticker" not in df.columns:
        raise ValueError("DataFrame deve conter a coluna 'ticker'.")

    data_by_ticker: dict[str, dict] = {}
    for _, row in df.iterrows():
        ticker = str(row["ticker"])
        record: dict = {}
        for col in df.columns:
            val = row[col]
            if pd.isna(val):
                record[col] = None
            elif isinstance(val, float):
                record[col] = val
            else:
                record[col] = str(val)
        data_by_ticker[ticker] = record

    snapshot = {
        "metadata": {
            "date": date_str,
            "source_file": source_file,
            "loaded_at": datetime.now().isoformat(),
            "stock_count": len(data_by_ticker),
        },
        "data": data_by_ticker,
    }

    file_path = dir_path / f"{date_str}.json"
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)

    logger.info(
        "Snapshot salvo: %s (%d acoes)", file_path, len(data_by_ticker)
    )
    return str(file_path)


def load_snapshot(path: str) -> dict:
    """Carrega um snapshot JSON e retorna o dicionario completo.

    Parameters
    ----------
    path : str
        Caminho do arquivo ``.json`` do snapshot.

    Returns
    -------
    dict
        Dicionario com chaves ``metadata`` e ``data``.

    Raises
    ------
    FileNotFoundError
        Se o arquivo nao existir.
    """
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Snapshot nao encontrado: {path}")

    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def list_snapshots(snapshots_dir: str = "snapshots") -> list[dict]:
    """Lista todos os snapshots no diretorio, ordenados por data.

    Parameters
    ----------
    snapshots_dir : str
        Diretorio onde os snapshots estao armazenados.

    Returns
    -------
    list[dict]
        Lista de dicts com ``date``, ``path`` e ``stock_count``, ordenada
        por data (mais antigo primeiro).
    """
    dir_path = Path(snapshots_dir)
    if not dir_path.exists():
        return []

    snapshots: list[dict] = []
    for file in sorted(dir_path.glob("*.json")):
        try:
            data = load_snapshot(str(file))
            meta = data.get("metadata", {})
            snapshots.append({
                "date": meta.get("date", file.stem),
                "path": str(file),
                "stock_count": meta.get("stock_count", 0),
            })
        except (json.JSONDecodeError, KeyError) as exc:
            logger.warning("Snapshot invalido ignorado: %s (%s)", file, exc)

    return snapshots


def get_latest_snapshot(snapshots_dir: str = "snapshots") -> Optional[dict]:
    """Retorna o snapshot mais recente, ou None se nenhum existir.

    Parameters
    ----------
    snapshots_dir : str
        Diretorio onde os snapshots estao armazenados.

    Returns
    -------
    Optional[dict]
        Dicionario completo do snapshot (metadata + data), ou ``None``.
    """
    all_snapshots = list_snapshots(snapshots_dir)
    if not all_snapshots:
        return None

    latest = all_snapshots[-1]
    return load_snapshot(latest["path"])
