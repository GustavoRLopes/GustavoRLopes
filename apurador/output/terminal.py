"""Saida formatada no terminal usando a biblioteca rich.

Todas as mensagens estao em portugues brasileiro.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

import pandas as pd
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

console = Console()


# ---------------------------------------------------------------------------
# Helpers de formatacao
# ---------------------------------------------------------------------------


def format_brl(value: Any) -> str:
    """Formata um valor numerico como moeda brasileira ``R$ 1.234,56``.

    Parameters
    ----------
    value : Any
        Valor a ser formatado. Se nao for numerico, retorna ``"—"``.
    """
    if value is None:
        return "—"
    try:
        v = float(value)
    except (ValueError, TypeError):
        return "—"

    negativo = v < 0
    v = abs(v)

    # Separar parte inteira e decimal
    inteiro = int(v)
    decimal = round((v - inteiro) * 100)
    if decimal >= 100:
        inteiro += 1
        decimal = 0

    # Formatar inteiro com pontos como separador de milhar
    int_str = f"{inteiro:,}".replace(",", ".")
    resultado = f"R$ {int_str},{decimal:02d}"

    if negativo:
        resultado = f"-{resultado}"
    return resultado


def format_pct(value: Any) -> str:
    """Formata um valor numerico como percentual ``12,3%``.

    Parameters
    ----------
    value : Any
        Valor a ser formatado. Se nao for numerico, retorna ``"—"``.
    """
    if value is None:
        return "—"
    try:
        v = float(value)
    except (ValueError, TypeError):
        return "—"

    return f"{v:,.1f}%".replace(",", "X").replace(".", ",").replace("X", ".")


def _color_value(value: float | None, good_direction: int = 1) -> str:
    """Retorna estilo de cor baseado no valor e direcao desejada.

    good_direction=1: valores altos sao bons (verde).
    good_direction=-1: valores baixos sao bons (verde).
    """
    if value is None:
        return "white"
    if good_direction == 1:
        if value > 0:
            return "green"
        elif value < 0:
            return "red"
    else:
        if value < 0:
            return "green"
        elif value > 0:
            return "red"
    return "white"


def _severity_icon(severity: str) -> str:
    """Retorna icone de severidade para alertas."""
    mapping = {
        "info": "\U0001f7e2",        # green circle
        "oportunidade": "\U0001f7e2",
        "aviso": "\U0001f7e1",        # yellow circle
        "critico": "\U0001f534",      # red circle
        "perigo": "\U0001f534",
    }
    return mapping.get(severity.lower(), "\U0001f7e1")


# ---------------------------------------------------------------------------
# Secoes do relatorio
# ---------------------------------------------------------------------------


def _print_header(df: pd.DataFrame) -> None:
    """A) Painel de cabecalho."""
    now = datetime.now()
    month_year = now.strftime("%m/%Y")
    date_str = now.strftime("%d/%m/%Y %H:%M")
    count = len(df)

    header_text = (
        f"[bold white]APURADOR DE CARTEIRA — {month_year}[/bold white]\n"
        f"[dim]{count} acoes analisadas | {date_str}[/dim]"
    )
    console.print(Panel(header_text, style="bold blue", expand=True))
    console.print()


def _print_market_temperature(df: pd.DataFrame, stats: dict) -> None:
    """B) Termometro do mercado."""
    temp = stats.get("temperatura_mercado", {})
    avg_pl = temp.get("pl_medio") or stats.get("avg_pl") or 0
    avg_dy = temp.get("dy_medio") or stats.get("avg_dy") or 0
    pct_below_ceiling = temp.get("pct_acoes_com_desconto") or stats.get("pct_below_ceiling") or 0

    indicadores = stats.get("indicadores", {})
    cagr_info = indicadores.get("cagr_lucros_5a", {})
    avg_cagr = cagr_info.get("mean") or stats.get("avg_cagr") or 0

    # Determinar cores
    pl_color = "green" if avg_pl < 15 else ("yellow" if avg_pl < 25 else "red")
    dy_color = "green" if avg_dy > 5 else ("yellow" if avg_dy > 3 else "red")
    ceiling_color = (
        "green" if pct_below_ceiling > 40
        else ("yellow" if pct_below_ceiling > 20 else "red")
    )
    cagr_color = (
        "green" if avg_cagr > 10
        else ("yellow" if avg_cagr > 5 else "red")
    )

    table = Table(
        title="TERMOMETRO DO MERCADO",
        title_style="bold cyan",
        expand=True,
    )
    table.add_column("Indicador", style="bold")
    table.add_column("Valor", justify="right")
    table.add_column("Avaliacao", justify="center")

    table.add_row(
        "P/L Medio",
        f"[{pl_color}]{avg_pl:.1f}[/{pl_color}]",
        f"[{pl_color}]{'Barato' if avg_pl < 15 else 'Moderado' if avg_pl < 25 else 'Caro'}[/{pl_color}]",
    )
    table.add_row(
        "DY Medio",
        f"[{dy_color}]{format_pct(avg_dy)}[/{dy_color}]",
        f"[{dy_color}]{'Bom' if avg_dy > 5 else 'Regular' if avg_dy > 3 else 'Baixo'}[/{dy_color}]",
    )
    table.add_row(
        "Acoes abaixo do teto",
        f"[{ceiling_color}]{format_pct(pct_below_ceiling)}[/{ceiling_color}]",
        (
            f"[{ceiling_color}]"
            f"{'Muitas oportunidades' if pct_below_ceiling > 40 else 'Algumas' if pct_below_ceiling > 20 else 'Poucas'}"
            f"[/{ceiling_color}]"
        ),
    )
    table.add_row(
        "CAGR Medio 5a",
        f"[{cagr_color}]{format_pct(avg_cagr)}[/{cagr_color}]",
        f"[{cagr_color}]{'Alto' if avg_cagr > 10 else 'Moderado' if avg_cagr > 5 else 'Baixo'}[/{cagr_color}]",
    )

    console.print(table)
    console.print()


def _print_top_scores(scores_df: pd.DataFrame, top_n: int = 20) -> None:
    """C) Top N por score composto."""
    if scores_df.empty:
        return

    table = Table(
        title=f"TOP {top_n} POR SCORE COMPOSTO",
        title_style="bold cyan",
        expand=True,
    )
    table.add_column("#", justify="right", style="dim", width=4)
    table.add_column("Ticker", style="bold yellow")
    table.add_column("Empresa", max_width=25)
    table.add_column("Setor", max_width=20, style="dim")
    table.add_column("Cotacao", justify="right")
    table.add_column("P/L Proj.", justify="right")
    table.add_column("DY%", justify="right")
    table.add_column("CAGR 5a", justify="right")
    table.add_column("Div/EBITDA", justify="right")
    table.add_column("Margem Seg.", justify="right")
    table.add_column("Score", justify="right", style="bold")

    top = scores_df.head(top_n)
    for i, (_, row) in enumerate(top.iterrows(), start=1):
        pl_val = row.get("pl_projetado")
        pl_color = (
            "green" if pl_val is not None and pl_val < 15
            else "red" if pl_val is not None and pl_val > 25
            else "white"
        )

        dy_val = row.get("dy")
        dy_color = (
            "green" if dy_val is not None and dy_val > 5
            else "red" if dy_val is not None and dy_val < 2
            else "white"
        )

        ms_val = row.get("margem_seguranca")
        ms_color = (
            "green" if ms_val is not None and ms_val > 0
            else "red" if ms_val is not None and ms_val < -20
            else "white"
        )

        div_val = row.get("div_liq_ebitda")
        div_color = (
            "green" if div_val is not None and div_val < 2
            else "red" if div_val is not None and div_val > 4
            else "white"
        )

        table.add_row(
            str(i),
            str(row.get("ticker", "")),
            str(row.get("empresa", ""))[:25],
            str(row.get("setor", ""))[:20],
            format_brl(row.get("cotacao")),
            f"[{pl_color}]{pl_val:.1f}[/{pl_color}]" if pl_val is not None else "—",
            f"[{dy_color}]{format_pct(dy_val)}[/{dy_color}]",
            format_pct(row.get("cagr_lucros_5a")),
            f"[{div_color}]{div_val:.1f}[/{div_color}]" if div_val is not None else "—",
            f"[{ms_color}]{format_pct(ms_val)}[/{ms_color}]",
            f"{row.get('score', 0):.1f}",
        )

    console.print(table)
    console.print()


def _print_rankings(rankings: list[dict]) -> None:
    """D) Rankings por indicador."""
    console.print(
        Panel("[bold]RANKINGS POR INDICADOR[/bold]", style="cyan", expand=True)
    )

    for ranking in rankings:
        title = ranking.get("title", "")
        field = ranking.get("field", "")
        data = ranking.get("data", [])

        if not data:
            continue

        table = Table(
            title=title, title_style="bold", expand=False, min_width=50,
        )
        table.add_column("#", justify="right", width=4, style="dim")
        table.add_column("Ticker", style="bold yellow", width=10)
        table.add_column("Valor", justify="right", width=15)

        for entry in data[:10]:
            val = entry.get("value")
            if field in ("cotacao", "valor_mercado", "lpa", "dpa"):
                val_str = format_brl(val)
            elif field in (
                "dy", "payout", "cagr_lucros_5a",
                "margem_seguranca", "desvio_pl",
            ):
                val_str = format_pct(val)
            else:
                val_str = f"{val:.2f}" if val is not None else "—"

            table.add_row(
                str(entry.get("rank", "")),
                str(entry.get("ticker", "")),
                val_str,
            )

        console.print(table)

    console.print()


def _print_filters(filters_results: dict) -> None:
    """E) Filtros de investimento."""
    console.print(
        Panel(
            "[bold]FILTROS DE INVESTIMENTO[/bold]",
            style="cyan",
            expand=True,
        )
    )

    # --- Filtro Bazin ---
    bazin = filters_results.get("bazin", [])
    items = _to_list_of_dicts(bazin)
    if items:
        table = Table(
            title="Filtro Bazin", title_style="bold green", expand=True,
        )
        table.add_column("Ticker", style="bold yellow")
        table.add_column("Empresa", max_width=25)
        table.add_column("DY%", justify="right")
        table.add_column("Preco Teto", justify="right")
        table.add_column("Cotacao", justify="right")
        table.add_column("Margem Seg.", justify="right")

        for stock in items:
            ms_val = _safe_float(stock.get("margem_seguranca"))
            ms_color = "green" if ms_val is not None and ms_val > 0 else "red"
            table.add_row(
                str(stock.get("ticker", "")),
                str(stock.get("empresa", ""))[:25],
                format_pct(stock.get("dy")),
                format_brl(stock.get("preco_teto")),
                format_brl(stock.get("cotacao")),
                f"[{ms_color}]{format_pct(ms_val)}[/{ms_color}]",
            )
        console.print(table)
    else:
        console.print("[dim]Filtro Bazin: nenhuma acao qualificada.[/dim]")

    # --- Filtro Graham ---
    graham = filters_results.get("graham", [])
    items = _to_list_of_dicts(graham)
    if items:
        table = Table(
            title="Filtro Graham", title_style="bold green", expand=True,
        )
        table.add_column("Ticker", style="bold yellow")
        table.add_column("Empresa", max_width=25)
        table.add_column("P/L Proj.", justify="right")
        table.add_column("Div/EBITDA", justify="right")
        table.add_column("DY%", justify="right")
        table.add_column("CAGR 5a", justify="right")

        for stock in items:
            table.add_row(
                str(stock.get("ticker", "")),
                str(stock.get("empresa", ""))[:25],
                f"{_safe_float(stock.get('pl_projetado'), 0):.1f}",
                f"{_safe_float(stock.get('div_liq_ebitda'), 0):.1f}",
                format_pct(stock.get("dy")),
                format_pct(stock.get("cagr_lucros_5a")),
            )
        console.print(table)
    else:
        console.print("[dim]Filtro Graham: nenhuma acao qualificada.[/dim]")

    # --- Formula Magica ---
    magica = filters_results.get("formula_magica", [])
    items = _to_list_of_dicts(magica)
    if items:
        table = Table(
            title="Formula Magica — Top 20",
            title_style="bold green",
            expand=True,
        )
        table.add_column("#", justify="right", width=4, style="dim")
        table.add_column("Ticker", style="bold yellow")
        table.add_column("Empresa", max_width=25)
        table.add_column("Rank Combinado", justify="right")

        for i, stock in enumerate(items[:20], start=1):
            table.add_row(
                str(i),
                str(stock.get("ticker", "")),
                str(stock.get("empresa", ""))[:25],
                str(stock.get("combined_rank", stock.get("rank_combined", ""))),
            )
        console.print(table)
    else:
        console.print("[dim]Formula Magica: dados insuficientes.[/dim]")

    # --- Filtro Conservador ---
    conservador = filters_results.get("conservador", [])
    items = _to_list_of_dicts(conservador)
    if items:
        table = Table(
            title="Filtro Conservador",
            title_style="bold green",
            expand=True,
        )
        table.add_column("Ticker", style="bold yellow")
        table.add_column("Empresa", max_width=25)
        table.add_column("DY%", justify="right")
        table.add_column("Div/EBITDA", justify="right")
        table.add_column("Margem Seg.", justify="right")

        for stock in items:
            table.add_row(
                str(stock.get("ticker", "")),
                str(stock.get("empresa", ""))[:25],
                format_pct(stock.get("dy")),
                f"{_safe_float(stock.get('div_liq_ebitda'), 0):.1f}",
                format_pct(stock.get("margem_seguranca")),
            )
        console.print(table)
    else:
        console.print(
            "[dim]Filtro Conservador: nenhuma acao qualificada.[/dim]"
        )

    console.print()


def _print_alerts(alerts: list[dict]) -> None:
    """F) Alertas."""
    if not alerts:
        console.print("[dim]Nenhum alerta gerado.[/dim]")
        console.print()
        return

    console.print(
        Panel("[bold]ALERTAS[/bold]", style="cyan", expand=True)
    )

    for alert in alerts:
        severity = alert.get("severity", alert.get("severidade", "aviso"))
        icon = _severity_icon(severity)
        ticker = alert.get("ticker", "")
        message = alert.get("message", alert.get("mensagem", ""))
        value = alert.get("value", alert.get("valor", ""))

        color = (
            "green" if severity in ("info", "oportunidade")
            else "yellow" if severity == "aviso"
            else "red"
        )

        val_str = ""
        if value is not None and value != "":
            try:
                val_str = f" ({float(value):.2f})"
            except (ValueError, TypeError):
                val_str = f" ({value})"

        console.print(
            f"  {icon} [{color}][bold]{ticker}[/bold]: "
            f"{message}{val_str}[/{color}]"
        )

    console.print()


def _print_sector_analysis(df: pd.DataFrame, stats: dict) -> None:
    """G) Analise setorial."""
    sector_data = stats.get("sector_analysis", stats.get("setores", {}))

    is_empty = (
        (isinstance(sector_data, pd.DataFrame) and sector_data.empty)
        or (isinstance(sector_data, dict) and not sector_data)
        or sector_data is None
    )
    if is_empty:
        # Calcular a partir do DataFrame
        if "setor" not in df.columns:
            return
        sector_data = {}
        numeric_cols = [
            "pl_projetado", "dy", "cagr_lucros_5a",
            "div_liq_ebitda", "margem_seguranca",
        ]
        for setor, group in df.groupby("setor"):
            if pd.isna(setor) or str(setor).strip() == "":
                continue
            info: dict[str, Any] = {"count": len(group)}
            for col in numeric_cols:
                if col in group.columns:
                    info[f"avg_{col}"] = group[col].mean()
            # Melhor acao por margem de seguranca
            if (
                "margem_seguranca" in group.columns
                and "ticker" in group.columns
            ):
                valid = group.dropna(subset=["margem_seguranca"])
                if not valid.empty:
                    best_idx = valid["margem_seguranca"].idxmax()
                    info["melhor_ticker"] = group.loc[best_idx, "ticker"]
            sector_data[str(setor)] = info

    if isinstance(sector_data, dict) and not sector_data:
        return

    console.print(
        Panel("[bold]ANALISE SETORIAL[/bold]", style="cyan", expand=True)
    )

    table = Table(expand=True)
    table.add_column("Setor", style="bold", max_width=25)
    table.add_column("Qtd", justify="right", width=5)
    table.add_column("P/L Medio", justify="right")
    table.add_column("DY Medio", justify="right")
    table.add_column("CAGR Medio", justify="right")
    table.add_column("Div/EBITDA", justify="right")
    table.add_column("Melhor Acao", style="yellow")

    if isinstance(sector_data, pd.DataFrame):
        for _, row in sector_data.iterrows():
            setor = str(row.get("setor", ""))[:25]
            qtd = str(int(row.get("qtd_acoes", 0)))
            avg_pl = row.get("P/L Médio", row.get("P/L Medio"))
            avg_dy = row.get("DY Médio (%)", row.get("DY Medio (%)"))
            avg_cagr = row.get("CAGR Médio (%)", row.get("CAGR Medio (%)"))
            avg_div = row.get("Dív.Líq./EBITDA Médio", row.get("Div.Liq./EBITDA Medio"))
            melhor = str(row.get("melhor_acao", "—"))
            table.add_row(
                setor, qtd,
                f"{avg_pl:.1f}" if avg_pl is not None and not pd.isna(avg_pl) else "—",
                format_pct(avg_dy if avg_dy is not None and not pd.isna(avg_dy) else None),
                format_pct(avg_cagr if avg_cagr is not None and not pd.isna(avg_cagr) else None),
                f"{avg_div:.1f}" if avg_div is not None and not pd.isna(avg_div) else "—",
                melhor,
            )
    else:
        for setor, info in sorted(sector_data.items()):
            if isinstance(info, dict):
                avg_pl = info.get("avg_pl_projetado")
                avg_div = info.get("avg_div_liq_ebitda")
                table.add_row(
                    str(setor)[:25],
                    str(info.get("count", "")),
                    f"{avg_pl:.1f}" if avg_pl is not None else "—",
                    format_pct(info.get("avg_dy")),
                    format_pct(info.get("avg_cagr_lucros_5a")),
                    f"{avg_div:.1f}" if avg_div is not None else "—",
                    str(info.get("melhor_ticker", "—")),
                )

    console.print(table)
    console.print()


def _print_comparison(comparison: dict) -> None:
    """H) Comparacao mes a mes."""
    console.print(
        Panel(
            "[bold]COMPARACAO MES A MES[/bold]",
            style="cyan",
            expand=True,
        )
    )

    summary = comparison.get("summary", {})
    console.print(
        f"  Acoes no periodo atual: [bold]{summary.get('total_atual', 0)}[/bold]"
        f"  |  Anterior: [bold]{summary.get('total_anterior', 0)}[/bold]"
        f"  |  Variacao media de preco: "
        f"[bold]{format_pct(summary.get('variacao_media_preco', 0))}[/bold]"
    )
    console.print()

    # -- Maiores altas --
    movers_up = comparison.get("price_movers_up", [])
    if movers_up:
        table = Table(
            title="Maiores Altas de Preco",
            title_style="bold green",
            expand=True,
        )
        table.add_column("Ticker", style="bold yellow")
        table.add_column("Empresa", max_width=25)
        table.add_column("Preco Anterior", justify="right")
        table.add_column("Preco Atual", justify="right")
        table.add_column("Variacao %", justify="right")

        for m in movers_up:
            table.add_row(
                str(m.get("ticker", "")),
                str(m.get("empresa", ""))[:25],
                format_brl(m.get("old_price")),
                format_brl(m.get("new_price")),
                f"[green]+{format_pct(m.get('pct_change'))}[/green]",
            )
        console.print(table)

    # -- Maiores quedas --
    movers_down = comparison.get("price_movers_down", [])
    if movers_down:
        table = Table(
            title="Maiores Quedas de Preco",
            title_style="bold red",
            expand=True,
        )
        table.add_column("Ticker", style="bold yellow")
        table.add_column("Empresa", max_width=25)
        table.add_column("Preco Anterior", justify="right")
        table.add_column("Preco Atual", justify="right")
        table.add_column("Variacao %", justify="right")

        for m in movers_down:
            table.add_row(
                str(m.get("ticker", "")),
                str(m.get("empresa", ""))[:25],
                format_brl(m.get("old_price")),
                format_brl(m.get("new_price")),
                f"[red]{format_pct(m.get('pct_change'))}[/red]",
            )
        console.print(table)

    # -- Novas entradas e saidas --
    new_entries = comparison.get("new_entries", [])
    exits = comparison.get("exits", [])
    if new_entries or exits:
        console.print()
        if new_entries:
            console.print(
                f"  [green]Novas entradas ({len(new_entries)}):[/green] "
                + ", ".join(new_entries)
            )
        if exits:
            console.print(
                f"  [red]Saidas ({len(exits)}):[/red] "
                + ", ".join(exits)
            )

    # -- Mudancas de valuation --
    val_changes = comparison.get("valuation_changes", [])
    if val_changes:
        console.print()
        table = Table(
            title="Mudancas Significativas de P/L (>15%)",
            title_style="bold",
            expand=True,
        )
        table.add_column("Ticker", style="bold yellow")
        table.add_column("Empresa", max_width=25)
        table.add_column("P/L Anterior", justify="right")
        table.add_column("P/L Atual", justify="right")
        table.add_column("Variacao %", justify="right")

        for v in val_changes:
            pct = v.get("pct_change", 0)
            color = "green" if pct < 0 else "red"
            table.add_row(
                str(v.get("ticker", "")),
                str(v.get("empresa", ""))[:25],
                f"{v.get('old_pl', 0):.1f}",
                f"{v.get('new_pl', 0):.1f}",
                f"[{color}]{format_pct(pct)}[/{color}]",
            )
        console.print(table)

    console.print()


# ---------------------------------------------------------------------------
# Helpers internos
# ---------------------------------------------------------------------------


def _safe_float(value: Any, default: float | None = None) -> float | None:
    """Converte para float de forma segura."""
    if value is None:
        return default
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def _to_list_of_dicts(data: Any) -> list[dict]:
    """Converte dados de filtro para lista de dicts.

    Aceita list[dict], pd.DataFrame, ou qualquer coisa vazia.
    """
    if data is None:
        return []
    if isinstance(data, list):
        return data
    if isinstance(data, pd.DataFrame):
        if data.empty:
            return []
        return data.to_dict("records")
    return []


# ---------------------------------------------------------------------------
# Funcao principal de relatorio
# ---------------------------------------------------------------------------


def print_full_report(
    df: pd.DataFrame,
    rankings: list[dict],
    scores_df: pd.DataFrame,
    filters_results: dict,
    alerts: list[dict],
    stats: dict,
    comparison: Optional[dict] = None,
) -> None:
    """Imprime o relatorio completo no terminal com formatacao rich.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame com os dados de todas as acoes.
    rankings : list[dict]
        Lista de rankings gerados por ``generate_rankings``.
    scores_df : pd.DataFrame
        DataFrame ordenado por score composto.
    filters_results : dict
        Dicionario com resultados dos filtros (bazin, graham, etc.).
    alerts : list[dict]
        Lista de alertas gerados.
    stats : dict
        Estatisticas gerais do mercado (medias, percentuais).
    comparison : dict, optional
        Resultado de ``compare_snapshots``, se disponivel.
    """
    console.print()
    console.rule("[bold blue]RELATORIO DE ANALISE DE CARTEIRA[/bold blue]")
    console.print()

    # A) Cabecalho
    _print_header(df)

    # B) Termometro do mercado
    _print_market_temperature(df, stats)

    # C) Top scores
    _print_top_scores(scores_df)

    # D) Rankings
    _print_rankings(rankings)

    # E) Filtros
    _print_filters(filters_results)

    # F) Alertas
    _print_alerts(alerts)

    # G) Analise setorial
    _print_sector_analysis(df, stats)

    # H) Comparacao (se disponivel)
    if comparison is not None:
        _print_comparison(comparison)

    console.rule("[bold blue]FIM DO RELATORIO[/bold blue]")
    console.print()
