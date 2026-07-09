"""Interface de linha de comando do Apurador de Carteira."""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime

from apurador.output.terminal import console

logger = logging.getLogger(__name__)


def _load_and_prepare(file_path: str):
    """Carrega, normaliza e valida o arquivo de dados.

    Importa os modulos de ingestao sob demanda para manter as
    dependencias opcionais ate o momento do uso.
    """
    from apurador.ingest.loader import load_file
    from apurador.ingest.normalizer import normalize_columns, normalize_values
    from apurador.ingest.validators import validate_data

    console.print(f"[dim]Carregando {file_path}...[/]")
    raw = load_file(file_path)
    df = normalize_columns(raw)
    df = normalize_values(df)
    df, warnings = validate_data(df)

    for w in warnings:
        console.print(f"[yellow]Aviso: {w}[/]")

    console.print(f"[green]{len(df)} acoes carregadas com sucesso.[/]")
    return df


def _safe_call(fn, *args, label: str = "", **kwargs):
    """Executa uma funcao capturando erros comuns."""
    try:
        return fn(*args, **kwargs)
    except (KeyError, ValueError, TypeError) as exc:
        if label:
            console.print(f"[yellow]Aviso em {label}: {exc}[/]")
        else:
            console.print(f"[yellow]Aviso: {exc}[/]")
        return None


# ---------------------------------------------------------------------------
# Subcomandos
# ---------------------------------------------------------------------------


def cmd_analisar(args: argparse.Namespace) -> None:
    """Subcomando ``analisar``: analise completa de uma planilha."""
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
    )
    from apurador.comparison.differ import compare_snapshots
    from apurador.output.terminal import print_full_report

    df = _load_and_prepare(args.arquivo)

    # 1. Scoring
    console.print("[dim]Calculando scores...[/]")
    scores_df = compute_scores(df, profile=args.perfil)

    # 2. Rankings
    console.print("[dim]Gerando rankings...[/]")
    rankings = generate_rankings(df, top_n=args.top)

    # 3. Filtros
    console.print("[dim]Aplicando filtros...[/]")
    bazin = _safe_call(apply_bazin_filter, scores_df, label="Filtro Bazin")
    graham = _safe_call(apply_graham_filter, scores_df, label="Filtro Graham")
    magic = _safe_call(
        apply_magic_formula, scores_df, label="Formula Magica"
    )
    conservative = _safe_call(
        apply_conservative_filter, scores_df, label="Filtro Conservador"
    )

    filters_results: dict = {
        "bazin": bazin,
        "graham": graham,
        "formula_magica": magic,
        "conservador": conservative,
    }

    # 4. Alertas
    console.print("[dim]Verificando alertas...[/]")
    alerts = check_alerts(scores_df)

    # 5. Setores e estatisticas
    console.print("[dim]Analisando setores...[/]")
    sectors = _safe_call(analyze_sectors, scores_df, label="Setores")

    console.print("[dim]Calculando estatisticas...[/]")
    stats = compute_statistics(scores_df)

    # Incorporar setores nas stats para exibicao
    if sectors is not None:
        stats["sector_analysis"] = sectors

    # 6. Comparacao com snapshot anterior
    comparison = None
    latest = get_latest_snapshot(args.snapshot_dir)
    if latest is not None:
        console.print("[dim]Comparando com snapshot anterior...[/]")
        comparison = compare_snapshots(scores_df, latest)

    # 7. Salvar snapshot (se solicitado)
    if args.salvar_snapshot:
        date_str = args.data if args.data else datetime.now().strftime("%Y-%m")
        path = save_snapshot(
            scores_df, date_str, args.arquivo, args.snapshot_dir,
        )
        console.print(f"[green]Snapshot salvo em {path}[/]")

    # 8. Imprimir relatorio completo
    print_full_report(
        df=scores_df,
        rankings=rankings,
        scores_df=scores_df,
        filters_results=filters_results,
        alerts=alerts,
        stats=stats,
        comparison=comparison,
    )


def cmd_comparar(args: argparse.Namespace) -> None:
    """Subcomando ``comparar``: compara arquivo atual com snapshot anterior."""
    from apurador.comparison.snapshots import load_snapshot, get_latest_snapshot
    from apurador.comparison.differ import compare_snapshots
    from apurador.output.terminal import _print_header, _print_comparison

    df = _load_and_prepare(args.arquivo)

    if args.anterior:
        previous = load_snapshot(args.anterior)
    else:
        previous = get_latest_snapshot(args.snapshot_dir)
        if previous is None:
            console.print(
                "[red]Nenhum snapshot anterior encontrado. "
                "Use --anterior para especificar um arquivo.[/]"
            )
            sys.exit(1)

    comparison = compare_snapshots(df, previous)

    _print_header(df)
    _print_comparison(comparison)


def cmd_historico(args: argparse.Namespace) -> None:
    """Subcomando ``historico``: lista snapshots e analisa tendencias."""
    from apurador.comparison.snapshots import list_snapshots
    from apurador.comparison.trends import analyze_trends
    from apurador.output.terminal import format_pct

    snaps = list_snapshots(args.snapshot_dir)

    if not snaps:
        console.print("[yellow]Nenhum snapshot encontrado.[/]")
        return

    console.print(f"\n[bold]Snapshots encontrados: {len(snaps)}[/]\n")
    for s in snaps:
        console.print(
            f"  {s['date']}  —  {s['stock_count']} acoes  —  {s['path']}"
        )
    console.print()

    trends = analyze_trends(args.snapshot_dir)

    msg = trends.get("mensagem")
    if msg:
        console.print(f"[yellow]{msg}[/]")
        return

    category_labels = [
        ("margem_seguranca_melhorando", "Margem de seguranca melhorando"),
        ("pl_diminuindo", "P/L diminuindo (ficando mais barato)"),
        ("dy_aumentando", "DY aumentando"),
    ]

    found_any = False
    for category, label in category_labels:
        items = trends.get(category, [])
        if items:
            found_any = True
            console.print(f"\n[bold green]{label}:[/]")
            for item in items:
                ticker = item.get("ticker", "")
                hist = item.get("historico", [])
                values_parts: list[str] = []
                for h in hist:
                    v = h.get("value")
                    if v is not None:
                        values_parts.append(f"{h.get('date', '?')}: {v:.2f}")
                values_str = " -> ".join(values_parts)
                console.print(f"  [cyan]{ticker}[/]: {values_str}")

    if not found_any:
        console.print(
            "[dim]Nenhuma tendencia consistente identificada.[/dim]"
        )


# ---------------------------------------------------------------------------
# Ponto de entrada principal
# ---------------------------------------------------------------------------


def main() -> None:
    """Ponto de entrada CLI do apurador."""
    parser = argparse.ArgumentParser(
        prog="apurador",
        description=(
            "Apurador de Carteira — "
            "Analisador de Portfolio de Investimentos Brasileiro"
        ),
    )
    subparsers = parser.add_subparsers(
        dest="comando", help="Comando a executar",
    )

    # --- analisar ---
    p_analisar = subparsers.add_parser(
        "analisar",
        help="Analisa uma planilha de acoes",
    )
    p_analisar.add_argument(
        "arquivo", help="Caminho do arquivo CSV ou XLSX",
    )
    p_analisar.add_argument(
        "--perfil",
        choices=["value", "growth", "dividend", "balanced"],
        default="balanced",
        help="Perfil de pontuacao (padrao: balanced)",
    )
    p_analisar.add_argument(
        "--top",
        type=int,
        default=20,
        help="Quantidade de acoes nos rankings (padrao: 20)",
    )
    p_analisar.add_argument(
        "--salvar-snapshot",
        action="store_true",
        help="Salvar snapshot para comparacao futura",
    )
    p_analisar.add_argument(
        "--snapshot-dir",
        default="snapshots",
        help="Diretorio dos snapshots (padrao: snapshots/)",
    )
    p_analisar.add_argument(
        "--data",
        default=None,
        help="Data do snapshot no formato YYYY-MM (padrao: mes atual)",
    )
    p_analisar.set_defaults(func=cmd_analisar)

    # --- comparar ---
    p_comparar = subparsers.add_parser(
        "comparar",
        help="Compara planilha atual com snapshot anterior",
    )
    p_comparar.add_argument(
        "arquivo", help="Caminho do arquivo CSV ou XLSX atual",
    )
    p_comparar.add_argument(
        "--anterior",
        default=None,
        help=(
            "Caminho do snapshot anterior (JSON). "
            "Se omitido, usa o mais recente."
        ),
    )
    p_comparar.add_argument(
        "--snapshot-dir",
        default="snapshots",
        help="Diretorio dos snapshots (padrao: snapshots/)",
    )
    p_comparar.set_defaults(func=cmd_comparar)

    # --- historico ---
    p_historico = subparsers.add_parser(
        "historico",
        help="Lista snapshots e analisa tendencias",
    )
    p_historico.add_argument(
        "--snapshot-dir",
        default="snapshots",
        help="Diretorio dos snapshots (padrao: snapshots/)",
    )
    p_historico.set_defaults(func=cmd_historico)

    args = parser.parse_args()

    if args.comando is None:
        parser.print_help()
        sys.exit(0)

    args.func(args)
