"""
Apurador de Carteira - Modelos de dados.

Dataclasses para representacao de acoes, snapshots de carteira,
resultados de alertas e rankings.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class StockData:
    """Dados fundamentalistas de uma acao individual."""

    # Campos identificadores (obrigatorios)
    ticker: str
    empresa: str

    # Setor de atuacao
    setor: Optional[str] = None

    # Indicadores numericos (todos opcionais)
    qtd_acoes: Optional[float] = None
    valor_mercado: Optional[float] = None
    lucro_liquido: Optional[float] = None
    pl_projetado: Optional[float] = None
    pl_medio_10a: Optional[float] = None
    desvio_pl: Optional[float] = None
    cagr_lucros_5a: Optional[float] = None
    div_liq_ebitda: Optional[float] = None
    lpa: Optional[float] = None
    payout: Optional[float] = None
    dpa: Optional[float] = None
    dy: Optional[float] = None
    cotacao: Optional[float] = None
    preco_teto: Optional[float] = None
    margem_seguranca: Optional[float] = None

    def __repr__(self) -> str:
        return (
            f"StockData(ticker={self.ticker!r}, empresa={self.empresa!r}, "
            f"setor={self.setor!r}, cotacao={self.cotacao})"
        )

    def to_dict(self) -> dict:
        """Converte para dicionario, omitindo campos com valor None."""
        resultado: dict = {}
        for campo in (
            "ticker", "empresa", "setor", "qtd_acoes", "valor_mercado",
            "lucro_liquido", "pl_projetado", "pl_medio_10a", "desvio_pl",
            "cagr_lucros_5a", "div_liq_ebitda", "lpa", "payout", "dpa",
            "dy", "cotacao", "preco_teto", "margem_seguranca",
        ):
            valor = getattr(self, campo)
            if valor is not None:
                resultado[campo] = valor
        return resultado

    def get_indicator(self, campo: str) -> Optional[float]:
        """Retorna o valor de um indicador pelo nome canonico."""
        return getattr(self, campo, None)


@dataclass
class Snapshot:
    """Snapshot mensal da carteira carregado de uma planilha."""

    # Periodo de referencia (formato YYYY-MM)
    date: str

    # Caminho do arquivo de origem
    source_file: str

    # Momento em que o snapshot foi carregado
    loaded_at: datetime = field(default_factory=datetime.now)

    # Mapa de ticker -> dados da acao
    stocks: dict[str, StockData] = field(default_factory=dict)

    @property
    def total_acoes(self) -> int:
        """Quantidade de acoes no snapshot."""
        return len(self.stocks)

    @property
    def setores(self) -> list[str]:
        """Lista de setores presentes no snapshot, sem duplicatas."""
        return sorted({
            s.setor
            for s in self.stocks.values()
            if s.setor is not None
        })

    def get_stock(self, ticker: str) -> Optional[StockData]:
        """Busca uma acao pelo ticker."""
        return self.stocks.get(ticker)

    def listar_tickers(self) -> list[str]:
        """Retorna lista ordenada de tickers."""
        return sorted(self.stocks.keys())

    def __repr__(self) -> str:
        return (
            f"Snapshot(date={self.date!r}, "
            f"source_file={self.source_file!r}, "
            f"total_acoes={self.total_acoes})"
        )


@dataclass
class AlertResult:
    """Resultado de uma verificacao de alerta sobre uma acao."""

    # Identificacao da acao
    ticker: str
    empresa: str

    # Detalhes do alerta
    rule_name: str
    severity: str  # "info", "aviso", "critico"
    message: str
    value: float

    def __repr__(self) -> str:
        return (
            f"AlertResult(ticker={self.ticker!r}, "
            f"regra={self.rule_name!r}, "
            f"severidade={self.severity!r})"
        )

    def to_dict(self) -> dict:
        """Converte para dicionario."""
        return {
            "ticker": self.ticker,
            "empresa": self.empresa,
            "regra": self.rule_name,
            "severidade": self.severity,
            "mensagem": self.message,
            "valor": self.value,
        }


@dataclass
class RankingResult:
    """Resultado de um ranking de acoes por um campo especifico."""

    # Campo utilizado para ordenacao
    field: str

    # Direcao da ordenacao: -1 = menor e melhor, +1 = maior e melhor
    direction: int

    # Lista ordenada de acoes com posicao no ranking
    stocks: list[dict] = field(default_factory=list)
    # Cada dict contem: rank (int), ticker (str), empresa (str),
    #                   setor (str | None), value (float)

    @property
    def total(self) -> int:
        """Quantidade de acoes no ranking."""
        return len(self.stocks)

    @property
    def direcao_label(self) -> str:
        """Rotulo da direcao em portugues."""
        if self.direction == -1:
            return "menor e melhor"
        return "maior e melhor"

    def top(self, n: int = 10) -> list[dict]:
        """Retorna as N primeiras posicoes do ranking."""
        return self.stocks[:n]

    def __repr__(self) -> str:
        return (
            f"RankingResult(field={self.field!r}, "
            f"direcao={self.direcao_label!r}, "
            f"total={self.total})"
        )

    def to_dict(self) -> dict:
        """Converte para dicionario."""
        return {
            "campo": self.field,
            "direcao": self.direcao_label,
            "total": self.total,
            "acoes": self.stocks,
        }
