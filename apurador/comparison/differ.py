"""Comparacao mes a mes entre snapshots da carteira."""

from __future__ import annotations

import pandas as pd


def _safe_pct_change(old: float | None, new: float | None) -> float | None:
    """Calcula variacao percentual de forma segura."""
    if old is None or new is None:
        return None
    if old == 0:
        return None
    return ((new - old) / abs(old)) * 100.0


def _safe_abs_change(old: float | None, new: float | None) -> float | None:
    """Calcula variacao absoluta de forma segura."""
    if old is None or new is None:
        return None
    return new - old


def _get_float(record: dict, key: str) -> float | None:
    """Extrai valor float de um registro, retornando None se ausente."""
    val = record.get(key)
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


def compare_snapshots(current_df: pd.DataFrame, previous: dict) -> dict:
    """Compara o DataFrame atual com um snapshot anterior.

    Parameters
    ----------
    current_df : pd.DataFrame
        DataFrame atual com colunas canonicas.
    previous : dict
        Snapshot anterior (dicionario com chaves ``metadata`` e ``data``).

    Returns
    -------
    dict
        Dicionario com as seguintes chaves:

        - ``price_movers_up`` : Top 10 maiores altas de cotacao
        - ``price_movers_down`` : Top 10 maiores quedas de cotacao
        - ``valuation_changes`` : Acoes com variacao de P/L > 15%
        - ``dy_changes`` : Acoes com variacao de DY > 1 p.p.
        - ``new_entries`` : Tickers novos (presentes no atual, ausentes no anterior)
        - ``exits`` : Tickers removidos (presentes no anterior, ausentes no atual)
        - ``margem_seguranca_changes`` : Top 10 melhoras na margem de seguranca
        - ``summary`` : Contagens e medias gerais
    """
    prev_data: dict[str, dict] = previous.get("data", {})

    current_tickers: set[str] = set()
    current_by_ticker: dict[str, dict] = {}
    for _, row in current_df.iterrows():
        ticker = str(row.get("ticker", ""))
        if ticker:
            current_tickers.add(ticker)
            record: dict = {}
            for col in current_df.columns:
                val = row[col]
                if pd.isna(val):
                    record[col] = None
                else:
                    record[col] = val
            current_by_ticker[ticker] = record

    prev_tickers = set(prev_data.keys())

    # --- Entradas e saidas ---
    new_entries = sorted(current_tickers - prev_tickers)
    exits = sorted(prev_tickers - current_tickers)

    # --- Tickers em comum para comparacao ---
    common = current_tickers & prev_tickers

    price_changes: list[dict] = []
    valuation_changes: list[dict] = []
    dy_changes: list[dict] = []
    margem_changes: list[dict] = []

    for ticker in common:
        cur = current_by_ticker[ticker]
        prev = prev_data[ticker]

        empresa = cur.get("empresa", prev.get("empresa", ""))

        # -- Cotacao --
        old_price = _get_float(prev, "cotacao")
        new_price = _get_float(cur, "cotacao")
        pct = _safe_pct_change(old_price, new_price)
        abs_chg = _safe_abs_change(old_price, new_price)
        if pct is not None:
            price_changes.append({
                "ticker": ticker,
                "empresa": empresa,
                "old_price": old_price,
                "new_price": new_price,
                "pct_change": round(pct, 2),
                "abs_change": round(abs_chg, 2) if abs_chg is not None else None,
            })

        # -- P/L projetado --
        old_pl = _get_float(prev, "pl_projetado")
        new_pl = _get_float(cur, "pl_projetado")
        pl_pct = _safe_pct_change(old_pl, new_pl)
        pl_abs = _safe_abs_change(old_pl, new_pl)
        if pl_pct is not None and abs(pl_pct) > 15:
            valuation_changes.append({
                "ticker": ticker,
                "empresa": empresa,
                "old_pl": old_pl,
                "new_pl": new_pl,
                "pct_change": round(pl_pct, 2),
                "abs_change": round(pl_abs, 2) if pl_abs is not None else None,
            })

        # -- DY --
        old_dy = _get_float(prev, "dy")
        new_dy = _get_float(cur, "dy")
        dy_abs = _safe_abs_change(old_dy, new_dy)
        dy_pct = _safe_pct_change(old_dy, new_dy)
        if dy_abs is not None and abs(dy_abs) > 1.0:
            dy_changes.append({
                "ticker": ticker,
                "empresa": empresa,
                "old_dy": old_dy,
                "new_dy": new_dy,
                "abs_change": round(dy_abs, 2),
                "pct_change": round(dy_pct, 2) if dy_pct is not None else None,
            })

        # -- Margem de seguranca --
        old_ms = _get_float(prev, "margem_seguranca")
        new_ms = _get_float(cur, "margem_seguranca")
        ms_abs = _safe_abs_change(old_ms, new_ms)
        ms_pct = _safe_pct_change(old_ms, new_ms)
        if ms_abs is not None:
            margem_changes.append({
                "ticker": ticker,
                "empresa": empresa,
                "old_margem": old_ms,
                "new_margem": new_ms,
                "abs_change": round(ms_abs, 2),
                "pct_change": round(ms_pct, 2) if ms_pct is not None else None,
            })

    # --- Ordenar e selecionar top 10 ---
    price_changes.sort(key=lambda x: x["pct_change"], reverse=True)
    price_movers_up = price_changes[:10]
    price_movers_down = sorted(
        price_changes, key=lambda x: x["pct_change"]
    )[:10]

    valuation_changes.sort(key=lambda x: abs(x["pct_change"]), reverse=True)

    dy_changes.sort(key=lambda x: abs(x["abs_change"]), reverse=True)

    # Top 10 melhoras (maior incremento positivo na margem)
    margem_changes.sort(key=lambda x: x["abs_change"], reverse=True)
    margem_seguranca_top = margem_changes[:10]

    # --- Resumo ---
    avg_price_change = (
        sum(p["pct_change"] for p in price_changes) / len(price_changes)
        if price_changes
        else 0.0
    )
    summary = {
        "total_atual": len(current_tickers),
        "total_anterior": len(prev_tickers),
        "novos": len(new_entries),
        "removidos": len(exits),
        "em_comum": len(common),
        "variacao_media_preco": round(avg_price_change, 2),
        "acoes_com_mudanca_pl": len(valuation_changes),
        "acoes_com_mudanca_dy": len(dy_changes),
    }

    return {
        "price_movers_up": price_movers_up,
        "price_movers_down": price_movers_down,
        "valuation_changes": valuation_changes,
        "dy_changes": dy_changes,
        "new_entries": new_entries,
        "exits": exits,
        "margem_seguranca_changes": margem_seguranca_top,
        "summary": summary,
    }
