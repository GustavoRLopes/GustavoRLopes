"""Interface de linha de comando do Apurador de Carteira."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime

from apurador.ingest.loader import load_file
from apurador.ingest.normalizer import normalize_columns, normalize_values
from apurador.ingest.validators import validate_data
from apurador.analysis.rankings import generate_rankings
from apurador.analysis.scoring import compute_scores
from apurador.analysis.filters import (
    apply_bazin_filter,
    apply_graham_filter,
    apply_conservative_filter,
    apply_magic_formula,
)
from apurador.analysis.sectors import analyze_sectors
from apurador.analysis.alerts import check_alerts
from apurador.analysis.statistics import compute_statistics
from apurador.comparison.snapshots import (
    save_snapshot,
    get_latest_snapshot,
    list_snapshots,
)
from apurador.comparison.differ import compare_snapshots
from apurador.comparison.trends import analyze_trends
from apurador.output.terminal import (
    print_full_report,
    print_comparison,
    print_header,
    console,
)


def _load_and_prepare(file_path: str):
    console.print(f"[dim]Carregando {file_path}...[/]")
    raw = load_file(file_path)
    df = normalize_columns(raw)
    df = normalize_values(df)
    df, warnings = validate_data(df)

    for w in warnings:
        console.print(f"[yellow]⚠ {w}[/]")

    console.print(f"[green]✓ {len(df)} ações carregadas com sucesso[/]")
    return df


def _safe_filter(fn, df, label):
    try:
        result = fn(df)
        return result
    except (KeyError, ValueError) as e:
        console.print(f"[yellow]⚠ {label}: {e}[/]")
        return None


def cmd_analisar(args: argparse.Namespace) -> None:
    df = _load_and_prepare(args.arquivo)

    console.print("[dim]Calculando scores...[/]")
    scores_df = compute_scores(df, profile=args.perfil)

    console.print("[dim]Gerando rankings...[/]")
    rankings = generate_rankings(df, top_n=args.top)

    console.print("[dim]Aplicando filtros...[/]")
    bazin = _safe_filter(apply_bazin_filter, scores_df, "Bazin")
    graham = _safe_filter(apply_graham_filter, scores_df, "Graham")
    magic = _safe_filter(apply_magic_formula, scores_df, "Fórmula Mágica")
    conservative = _safe_filter(apply_conservative_filter, scores_df, "Conservador")

    console.print("[dim]Verificando alertas...[/]")
    alerts = check_alerts(scores_df)

    console.print("[dim]Analisando setores...[/]")
    sectors = _safe_filter(analyze_sectors, scores_df, "Setores")

    console.print("[dim]Calculando estatísticas...[/]")
    stats = compute_statistics(scores_df)

    comparison = None
    if args.salvar_snapshot or True:
        latest = get_latest_snapshot(args.snapshot_dir)
        if latest is not None:
            console.print("[dim]Comparando com snapshot anterior...[/]")
            comparison = compare_snapshots(scores_df, latest)

    if args.salvar_snapshot:
        date_str = args.data or datetime.now().strftime("%Y-%m")
        path = save_snapshot(scores_df, date_str, args.arquivo, args.snapshot_dir)
        console.print(f"[green]✓ Snapshot salvo em {path}[/]")

    date_str = args.data or datetime.now().strftime("%Y-%m")

    filters_results = {
        "bazin": bazin,
        "graham": graham,
        "magic": magic,
        "conservative": conservative,
    }

    print_full_report(
        df=scores_df,
        rankings=rankings,
        scores_df=scores_df,
        filters_results=filters_results,
        alerts=alerts,
        stats=stats,
        comparison=comparison,
        top_n=args.top,
        date_str=date_str,
        sectors_df=sectors,
    )


def cmd_comparar(args: argparse.Namespace) -> None:
    df = _load_and_prepare(args.arquivo)

    if args.anterior:
        from apurador.comparison.snapshots import load_snapshot
        previous = load_snapshot(args.anterior)
    else:
        previous = get_latest_snapshot(args.snapshot_dir)
        if previous is None:
            console.print("[red]Nenhum snapshot anterior encontrado.[/]")
            sys.exit(1)

    comparison = compare_snapshots(df, previous)

    prev_date = previous.get("metadata", {}).get("date", "?")
    date_str = args.data or datetime.now().strftime("%Y-%m")

    print_header(len(df), f"{prev_date} → {date_str}")
    print_comparison(comparison)


def cmd_historico(args: argparse.Namespace) -> None:
    snaps = list_snapshots(args.snapshot_dir)

    if not snaps:
        console.print("[yellow]Nenhum snapshot encontrado.[/]")
        return

    console.print(f"\n[bold]Snapshots encontrados: {len(snaps)}[/]\n")
    for s in snaps:
        console.print(f"  {s['date']}  —  {s['stock_count']} ações  —  {s['path']}")

    console.print()

    trends = analyze_trends(args.snapshot_dir)

    msg = trends.get("mensagem")
    if msg:
        console.print(f"[yellow]{msg}[/]")
        return

    for category, label in [
        ("margem_seguranca_melhorando", "Margem de segurança melhorando"),
        ("pl_diminuindo", "P/L diminuindo (ficando mais barato)"),
        ("dy_aumentando", "DY aumentando"),
    ]:
        items = trends.get(category, [])
        if items:
            console.print(f"\n[bold green]{label}:[/]")
            for item in items:
                ticker = item.get("ticker", "")
                hist = item.get("historico", [])
                values_str = " → ".join(
                    str(h.get("value", "?")) for h in hist if h.get("value") is not None
                )
                console.print(f"  [cyan]{ticker}[/]: {values_str}")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="apurador",
        description="Apurador de Carteira — Analisador de Portfólio de Investimentos",
    )
    subparsers = parser.add_subparsers(dest="comando", help="Comando a executar")

    # --- analisar ---
    p_analisar = subparsers.add_parser(
        "analisar", help="Analisa uma planilha de ações"
    )
    p_analisar.add_argument("arquivo", help="Caminho do arquivo CSV ou XLSX")
    p_analisar.add_argument(
        "--perfil",
        choices=["value", "growth", "dividend", "balanced"],
        default="balanced",
        help="Perfil de pontuação (padrão: balanced)",
    )
    p_analisar.add_argument(
        "--top", type=int, default=20, help="Quantidade de ações nos rankings (padrão: 20)"
    )
    p_analisar.add_argument(
        "--salvar-snapshot",
        action="store_true",
        help="Salvar snapshot para comparação futura",
    )
    p_analisar.add_argument(
        "--data",
        default=None,
        help="Data de referência no formato YYYY-MM (padrão: mês atual)",
    )
    p_analisar.add_argument(
        "--snapshot-dir",
        default="snapshots",
        help="Diretório dos snapshots (padrão: snapshots/)",
    )
    p_analisar.set_defaults(func=cmd_analisar)

    # --- comparar ---
    p_comparar = subparsers.add_parser(
        "comparar", help="Compara planilha atual com snapshot anterior"
    )
    p_comparar.add_argument("arquivo", help="Caminho do arquivo CSV ou XLSX atual")
    p_comparar.add_argument(
        "--anterior",
        default=None,
        help="Caminho do snapshot anterior (JSON). Se omitido, usa o mais recente.",
    )
    p_comparar.add_argument(
        "--data",
        default=None,
        help="Data de referência no formato YYYY-MM",
    )
    p_comparar.add_argument(
        "--snapshot-dir",
        default="snapshots",
        help="Diretório dos snapshots (padrão: snapshots/)",
    )
    p_comparar.set_defaults(func=cmd_comparar)

    # --- historico ---
    p_historico = subparsers.add_parser(
        "historico", help="Lista snapshots e analisa tendências"
    )
    p_historico.add_argument(
        "--snapshot-dir",
        default="snapshots",
        help="Diretório dos snapshots (padrão: snapshots/)",
    )
    p_historico.set_defaults(func=cmd_historico)

    args = parser.parse_args()

    if args.comando is None:
        parser.print_help()
        sys.exit(0)

    args.func(args)
