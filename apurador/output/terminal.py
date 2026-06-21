"""Saida formatada no terminal usando a biblioteca rich."""

from __future__ import annotations

from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text


console = Console()


def format_brl(value: float | None) -> str:
    if value is None:
        return "-"
    if abs(value) >= 1_000_000_000:
        return f"R$ {value / 1_000_000_000:,.2f}B".replace(",", "X").replace(".", ",").replace("X", ".")
    if abs(value) >= 1_000_000:
        return f"R$ {value / 1_000_000:,.2f}M".replace(",", "X").replace(".", ",").replace("X", ".")
    parts = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {parts}"


def format_pct(value: float | None) -> str:
    if value is None:
        return "-"
    formatted = f"{value:.1f}".replace(".", ",")
    return f"{formatted}%"


def format_num(value: float | None, decimals: int = 2) -> str:
    if value is None:
        return "-"
    return f"{value:.{decimals}f}".replace(".", ",")


def _color_value(value: float | None, higher_better: bool = True) -> str:
    if value is None:
        return "white"
    if higher_better:
        return "green" if value > 0 else "red" if value < 0 else "white"
    return "red" if value > 0 else "green" if value < 0 else "white"


def print_header(total_acoes: int, date_str: str = "") -> None:
    title = f"APURADOR DE CARTEIRA"
    if date_str:
        title += f" — {date_str}"
    subtitle = f"{total_acoes} ações analisadas"
    console.print()
    console.print(Panel(
        f"[bold white]{title}[/]\n[dim]{subtitle}[/]",
        border_style="blue",
        padding=(1, 4),
    ))
    console.print()


def print_market_temperature(stats: dict) -> None:
    temp = stats.get("temperatura_mercado", {})
    resumo = stats.get("resumo_geral", {})

    table = Table(title="TERMÔMETRO DO MERCADO", title_style="bold cyan", show_header=False, padding=(0, 2))
    table.add_column("Indicador", style="bold")
    table.add_column("Valor", justify="right")

    pl_medio = temp.get("pl_medio")
    dy_medio = temp.get("dy_medio")
    pct_desconto = temp.get("pct_acoes_com_desconto")

    if pl_medio is not None:
        color = "green" if pl_medio < 10 else "yellow" if pl_medio < 15 else "red"
        table.add_row("P/L Médio", f"[{color}]{format_num(pl_medio)}[/]")

    if dy_medio is not None:
        color = "green" if dy_medio > 6 else "yellow" if dy_medio > 4 else "red"
        table.add_row("DY Médio", f"[{color}]{format_pct(dy_medio)}[/]")

    if pct_desconto is not None:
        color = "green" if pct_desconto > 60 else "yellow" if pct_desconto > 40 else "red"
        table.add_row("Ações abaixo do Preço Teto", f"[{color}]{format_pct(pct_desconto)}[/]")

    table.add_row("Total de Setores", str(resumo.get("total_setores", 0)))

    console.print(table)
    console.print()


def print_scores(scores_df: Any, top_n: int = 20) -> None:
    import pandas as pd
    if not isinstance(scores_df, pd.DataFrame) or scores_df.empty:
        return

    table = Table(
        title="TOP AÇÕES POR SCORE COMPOSTO",
        title_style="bold green",
        show_lines=False,
    )
    table.add_column("#", style="dim", justify="right", width=4)
    table.add_column("Ticker", style="bold cyan", width=8)
    table.add_column("Empresa", width=22)
    table.add_column("Setor", width=20)
    table.add_column("Cotação", justify="right", width=12)
    table.add_column("P/L", justify="right", width=7)
    table.add_column("DY", justify="right", width=7)
    table.add_column("CAGR 5a", justify="right", width=8)
    table.add_column("Dív/EBITDA", justify="right", width=10)
    table.add_column("Margem", justify="right", width=8)
    table.add_column("Score", justify="right", style="bold", width=7)

    for i, (_, row) in enumerate(scores_df.head(top_n).iterrows(), start=1):
        pl = row.get("pl_projetado")
        dy = row.get("dy")
        cagr = row.get("cagr_lucros_5a")
        div = row.get("div_liq_ebitda")
        ms = row.get("margem_seguranca")
        score = row.get("score")

        pl_color = "green" if pl is not None and 0 < pl < 10 else "yellow" if pl is not None and pl < 15 else "red" if pl is not None else "white"
        dy_color = "green" if dy is not None and dy > 6 else "yellow" if dy is not None and dy > 4 else "white"
        cagr_color = "green" if cagr is not None and cagr > 10 else "red" if cagr is not None and cagr < 0 else "white"
        div_color = "green" if div is not None and div < 2 else "red" if div is not None and div > 3 else "white"
        ms_color = "green" if ms is not None and ms > 10 else "red" if ms is not None and ms < 0 else "white"

        table.add_row(
            str(i),
            str(row.get("ticker", "")),
            str(row.get("empresa", ""))[:22],
            str(row.get("setor", ""))[:20],
            format_brl(row.get("cotacao")),
            f"[{pl_color}]{format_num(pl)}[/]",
            f"[{dy_color}]{format_pct(dy)}[/]",
            f"[{cagr_color}]{format_pct(cagr)}[/]",
            f"[{div_color}]{format_num(div)}[/]",
            f"[{ms_color}]{format_pct(ms)}[/]",
            format_num(score, 1) if score is not None else "-",
        )

    console.print(table)
    console.print()


def print_rankings(rankings: list[dict], top_n: int = 10) -> None:
    console.print(Panel("[bold]RANKINGS POR INDICADOR[/]", border_style="yellow"))

    for ranking in rankings:
        title = ranking.get("title", "")
        data = ranking.get("data", [])
        field = ranking.get("field", "")

        if not data:
            continue

        table = Table(title=title, title_style="bold yellow", show_lines=False)
        table.add_column("#", style="dim", justify="right", width=4)
        table.add_column("Ticker", style="bold cyan", width=8)
        table.add_column("Empresa", width=22)
        table.add_column("Setor", width=18)
        table.add_column("Valor", justify="right", width=14)

        for item in data[:top_n]:
            val = item.get("value")
            if field in ("valor_mercado", "lucro_liquido", "cotacao", "preco_teto", "lpa", "dpa"):
                formatted = format_brl(val)
            elif field in ("dy", "payout", "margem_seguranca", "desvio_pl", "cagr_lucros_5a"):
                formatted = format_pct(val)
            else:
                formatted = format_num(val)

            table.add_row(
                str(item.get("rank", "")),
                str(item.get("ticker", "")),
                str(item.get("empresa", ""))[:22],
                str(item.get("setor", ""))[:18],
                formatted,
            )

        console.print(table)
        console.print()


def print_filter_results(
    bazin: Any = None,
    graham: Any = None,
    magic: Any = None,
    conservative: Any = None,
) -> None:
    import pandas as pd

    console.print(Panel("[bold]FILTROS DE INVESTIMENTO[/]", border_style="magenta"))

    if bazin is not None and isinstance(bazin, pd.DataFrame) and not bazin.empty:
        table = Table(title=f"Filtro Bazin — {len(bazin)} ações com DY >= 6%", title_style="bold magenta")
        table.add_column("Ticker", style="bold cyan", width=8)
        table.add_column("Empresa", width=20)
        table.add_column("DY", justify="right", width=7)
        table.add_column("Cotação", justify="right", width=12)
        table.add_column("Preço Teto", justify="right", width=12)
        table.add_column("Margem Seg.", justify="right", width=10)

        for _, row in bazin.iterrows():
            ms = row.get("margem_seguranca")
            ms_color = "green" if ms is not None and ms > 0 else "red"
            table.add_row(
                str(row.get("ticker", "")),
                str(row.get("empresa", ""))[:20],
                format_pct(row.get("dy")),
                format_brl(row.get("cotacao")),
                format_brl(row.get("preco_teto")),
                f"[{ms_color}]{format_pct(ms)}[/]",
            )
        console.print(table)
        console.print()

    if graham is not None and isinstance(graham, pd.DataFrame) and not graham.empty:
        table = Table(title=f"Filtro Graham — {len(graham)} ações aprovadas", title_style="bold magenta")
        table.add_column("Ticker", style="bold cyan", width=8)
        table.add_column("Empresa", width=20)
        table.add_column("P/L", justify="right", width=7)
        table.add_column("Dív/EBITDA", justify="right", width=10)
        table.add_column("DY", justify="right", width=7)
        table.add_column("Margem Seg.", justify="right", width=10)

        for _, row in graham.iterrows():
            table.add_row(
                str(row.get("ticker", "")),
                str(row.get("empresa", ""))[:20],
                format_num(row.get("pl_projetado")),
                format_num(row.get("div_liq_ebitda")),
                format_pct(row.get("dy")),
                format_pct(row.get("margem_seguranca")),
            )
        console.print(table)
        console.print()

    if magic is not None and isinstance(magic, pd.DataFrame) and not magic.empty:
        table = Table(title=f"Fórmula Mágica — Top {len(magic)}", title_style="bold magenta")
        table.add_column("#", style="dim", justify="right", width=4)
        table.add_column("Ticker", style="bold cyan", width=8)
        table.add_column("Empresa", width=20)
        table.add_column("Setor", width=18)
        table.add_column("Rank EY", justify="right", width=8)
        table.add_column("Rank CAGR", justify="right", width=9)
        table.add_column("Rank Comb.", justify="right", width=10)

        for i, (_, row) in enumerate(magic.iterrows(), start=1):
            table.add_row(
                str(i),
                str(row.get("ticker", "")),
                str(row.get("empresa", ""))[:20],
                str(row.get("setor", ""))[:18],
                str(int(row.get("rank_ey", 0))),
                str(int(row.get("rank_cagr", 0))),
                str(int(row.get("rank_combined", 0))),
            )
        console.print(table)
        console.print()

    if conservative is not None and isinstance(conservative, pd.DataFrame) and not conservative.empty:
        table = Table(title=f"Filtro Conservador — {len(conservative)} ações", title_style="bold magenta")
        table.add_column("Ticker", style="bold cyan", width=8)
        table.add_column("Empresa", width=20)
        table.add_column("P/L", justify="right", width=7)
        table.add_column("DY", justify="right", width=7)
        table.add_column("CAGR 5a", justify="right", width=8)
        table.add_column("Dív/EBITDA", justify="right", width=10)

        for _, row in conservative.iterrows():
            table.add_row(
                str(row.get("ticker", "")),
                str(row.get("empresa", ""))[:20],
                format_num(row.get("pl_projetado")),
                format_pct(row.get("dy")),
                format_pct(row.get("cagr_lucros_5a")),
                format_num(row.get("div_liq_ebitda")),
            )
        console.print(table)
        console.print()


def print_alerts(alerts: list[dict]) -> None:
    if not alerts:
        return

    console.print(Panel("[bold]ALERTAS[/]", border_style="red"))

    severity_icons = {
        "info": "[cyan]ℹ[/]",
        "warning": "[yellow]⚠[/]",
        "danger": "[red]🔴[/]",
        "opportunity": "[green]★[/]",
    }

    for alert in alerts:
        icon = severity_icons.get(alert.get("severity", "info"), "•")
        ticker = alert.get("ticker", "")
        message = alert.get("message", "")
        value = alert.get("value")

        val_str = ""
        if value is not None:
            val_str = f" ({format_num(value)})"

        console.print(f"  {icon} [bold]{ticker}[/]: {message}{val_str}")

    console.print()


def print_sectors(sectors_df: Any) -> None:
    import pandas as pd
    if not isinstance(sectors_df, pd.DataFrame) or sectors_df.empty:
        return

    console.print(Panel("[bold]ANÁLISE SETORIAL[/]", border_style="blue"))

    table = Table(show_lines=False)
    table.add_column("Setor", style="bold", width=24)
    table.add_column("Qtd", justify="right", width=5)

    col_map = {
        "P/L Médio": ("P/L Méd.", 8),
        "DY Médio (%)": ("DY Méd.", 8),
        "CAGR Médio (%)": ("CAGR Méd.", 9),
        "Dív.Líq./EBITDA Médio": ("Dív/EBITDA", 10),
        "Margem Seg. Média (%)": ("Margem", 8),
    }

    for orig, (label, width) in col_map.items():
        if orig in sectors_df.columns:
            table.add_column(label, justify="right", width=width)

    if "melhor_acao" in sectors_df.columns:
        table.add_column("Melhor", style="cyan", width=8)

    for _, row in sectors_df.iterrows():
        values = [
            str(row.get("setor", ""))[:24],
            str(int(row.get("qtd_acoes", 0))),
        ]

        for orig, (label, width) in col_map.items():
            if orig in sectors_df.columns:
                val = row.get(orig)
                if "DY" in orig or "CAGR" in orig or "Margem" in orig:
                    values.append(format_pct(val))
                else:
                    values.append(format_num(val))

        if "melhor_acao" in sectors_df.columns:
            values.append(str(row.get("melhor_acao", "")))

        table.add_row(*values)

    console.print(table)
    console.print()


def print_comparison(comparison: dict) -> None:
    console.print(Panel("[bold]COMPARAÇÃO MÊS A MÊS[/]", border_style="cyan"))

    summary = comparison.get("summary", {})
    console.print(f"  Ações no mês atual: [bold]{summary.get('total_atual', 0)}[/]")
    console.print(f"  Ações no mês anterior: [bold]{summary.get('total_anterior', 0)}[/]")
    console.print(f"  Em comum: [bold]{summary.get('em_comum', 0)}[/]")
    console.print(f"  Variação média de preço: [bold]{format_pct(summary.get('variacao_media_preco'))}[/]")
    console.print()

    movers_up = comparison.get("price_movers_up", [])
    if movers_up:
        table = Table(title="Maiores Altas", title_style="bold green")
        table.add_column("Ticker", style="bold cyan", width=8)
        table.add_column("Empresa", width=20)
        table.add_column("Anterior", justify="right", width=12)
        table.add_column("Atual", justify="right", width=12)
        table.add_column("Variação", justify="right", width=10)

        for item in movers_up:
            pct = item.get("pct_change", 0)
            color = "green" if pct > 0 else "red"
            table.add_row(
                str(item.get("ticker", "")),
                str(item.get("empresa", ""))[:20],
                format_brl(item.get("old_price")),
                format_brl(item.get("new_price")),
                f"[{color}]{format_pct(pct)}[/]",
            )
        console.print(table)
        console.print()

    movers_down = comparison.get("price_movers_down", [])
    if movers_down:
        table = Table(title="Maiores Quedas", title_style="bold red")
        table.add_column("Ticker", style="bold cyan", width=8)
        table.add_column("Empresa", width=20)
        table.add_column("Anterior", justify="right", width=12)
        table.add_column("Atual", justify="right", width=12)
        table.add_column("Variação", justify="right", width=10)

        for item in movers_down:
            pct = item.get("pct_change", 0)
            color = "green" if pct > 0 else "red"
            table.add_row(
                str(item.get("ticker", "")),
                str(item.get("empresa", ""))[:20],
                format_brl(item.get("old_price")),
                format_brl(item.get("new_price")),
                f"[{color}]{format_pct(pct)}[/]",
            )
        console.print(table)
        console.print()

    new_entries = comparison.get("new_entries", [])
    exits = comparison.get("exits", [])

    if new_entries:
        console.print(f"  [green]Novos:[/] {', '.join(new_entries)}")
    if exits:
        console.print(f"  [red]Saíram:[/] {', '.join(exits)}")
    if new_entries or exits:
        console.print()


def print_full_report(
    df: Any,
    rankings: list[dict],
    scores_df: Any,
    filters_results: dict,
    alerts: list[dict],
    stats: dict,
    comparison: dict | None = None,
    top_n: int = 20,
    date_str: str = "",
    sectors_df: Any = None,
) -> None:
    import pandas as pd

    total = len(df) if isinstance(df, pd.DataFrame) else 0

    print_header(total, date_str)
    print_market_temperature(stats)
    print_scores(scores_df, top_n)
    print_rankings(rankings, top_n=10)
    print_filter_results(**filters_results)
    print_alerts(alerts)

    if sectors_df is not None:
        print_sectors(sectors_df)

    if comparison is not None:
        print_comparison(comparison)

    console.print(Panel(
        "[dim]Gerado pelo Apurador de Carteira v1.0.0[/]",
        border_style="dim",
    ))
