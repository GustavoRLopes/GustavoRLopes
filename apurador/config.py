"""
Apurador de Carteira - Configuracao central.

Define mapeamentos de colunas, perfis de pontuacao, regras de alerta
e classificacoes de campos para analise de carteira de investimentos.
"""

# ---------------------------------------------------------------------------
# Mapeamento de colunas da planilha para nomes canonicos internos
# ---------------------------------------------------------------------------

COLUMN_ALIASES: dict[str, str] = {
    # empresa
    "Empresa": "empresa",
    "empresa": "empresa",
    "Nome": "empresa",
    "nome": "empresa",
    "nome da empresa": "empresa",
    "nome_empresa": "empresa",
    "company": "empresa",
    "razao social": "empresa",
    "razão social": "empresa",

    # ticker
    "Código": "ticker",
    "Codigo": "ticker",
    "codigo": "ticker",
    "código": "ticker",
    "Ticker": "ticker",
    "ticker": "ticker",
    "cod": "ticker",
    "Cod": "ticker",
    "papel": "ticker",
    "Papel": "ticker",
    "ativo": "ticker",
    "codigo do ativo": "ticker",
    "código do ativo": "ticker",
    "symbol": "ticker",

    # setor
    "Atuação": "setor",
    "Atuacao": "setor",
    "atuação": "setor",
    "atuacao": "setor",
    "Setor": "setor",
    "setor": "setor",
    "segmento": "setor",
    "Segmento": "setor",
    "sector": "setor",
    "setor de atuacao": "setor",
    "setor de atuação": "setor",

    # qtd_acoes
    "Quantidade total de ações": "qtd_acoes",
    "Quantidade total de acoes": "qtd_acoes",
    "quantidade total de ações": "qtd_acoes",
    "quantidade total de acoes": "qtd_acoes",
    "Qtd Ações": "qtd_acoes",
    "Qtd Acoes": "qtd_acoes",
    "qtd_acoes": "qtd_acoes",
    "qtd_ações": "qtd_acoes",
    "qtd acoes": "qtd_acoes",
    "qtd ações": "qtd_acoes",
    "quantidade de acoes": "qtd_acoes",
    "quantidade de ações": "qtd_acoes",
    "total_acoes": "qtd_acoes",
    "num acoes": "qtd_acoes",
    "num ações": "qtd_acoes",
    "nº de ações": "qtd_acoes",
    "n de acoes": "qtd_acoes",
    "shares": "qtd_acoes",

    # valor_mercado
    "Valor de mercado": "valor_mercado",
    "valor de mercado": "valor_mercado",
    "Valor Mercado": "valor_mercado",
    "valor_mercado": "valor_mercado",
    "valor mercado": "valor_mercado",
    "market_cap": "valor_mercado",
    "market cap": "valor_mercado",
    "cap. mercado": "valor_mercado",
    "vm": "valor_mercado",
    "mkt_cap": "valor_mercado",

    # lucro_liquido
    "Lucro líquido estimado": "lucro_liquido",
    "Lucro liquido estimado": "lucro_liquido",
    "lucro líquido estimado": "lucro_liquido",
    "lucro liquido estimado": "lucro_liquido",
    "Lucro Líquido": "lucro_liquido",
    "Lucro Liquido": "lucro_liquido",
    "lucro_liquido": "lucro_liquido",
    "lucro liquido": "lucro_liquido",
    "lucro líquido": "lucro_liquido",
    "ll_estimado": "lucro_liquido",
    "ll": "lucro_liquido",
    "net_income": "lucro_liquido",
    "net income": "lucro_liquido",

    # pl_projetado
    "P/L projetado": "pl_projetado",
    "p/l projetado": "pl_projetado",
    "P/L Projetado": "pl_projetado",
    "pl_projetado": "pl_projetado",
    "PL projetado": "pl_projetado",
    "pl projetado": "pl_projetado",
    "p/l proj": "pl_projetado",
    "p/l proj.": "pl_projetado",
    "pe_ratio": "pl_projetado",
    "pe projetado": "pl_projetado",

    # pl_medio_10a
    "P/L médio (últ. 10 anos)": "pl_medio_10a",
    "P/L medio (ult. 10 anos)": "pl_medio_10a",
    "p/l médio (últ. 10 anos)": "pl_medio_10a",
    "p/l medio (ult. 10 anos)": "pl_medio_10a",
    "P/L Médio": "pl_medio_10a",
    "P/L Medio": "pl_medio_10a",
    "pl_medio_10a": "pl_medio_10a",
    "pl_medio": "pl_medio_10a",
    "pl medio 10 anos": "pl_medio_10a",
    "pl médio 10 anos": "pl_medio_10a",
    "p/l medio 10a": "pl_medio_10a",
    "p/l médio 10a": "pl_medio_10a",
    "p/l medio 10 anos": "pl_medio_10a",
    "p/l médio 10 anos": "pl_medio_10a",
    "p/l med 10a": "pl_medio_10a",

    # desvio_pl
    "Desvio do P/L da sua média": "desvio_pl",
    "Desvio do P/L da sua media": "desvio_pl",
    "desvio do p/l da sua média": "desvio_pl",
    "desvio do p/l da sua media": "desvio_pl",
    "Desvio P/L": "desvio_pl",
    "desvio_pl": "desvio_pl",
    "desvio pl": "desvio_pl",
    "desvio p/l": "desvio_pl",
    "desvio do p/l": "desvio_pl",
    "desvio": "desvio_pl",
    "pl_deviation": "desvio_pl",

    # cagr_lucros_5a
    "CAGR lucros (últ. 5 anos)": "cagr_lucros_5a",
    "CAGR lucros (ult. 5 anos)": "cagr_lucros_5a",
    "cagr lucros (últ. 5 anos)": "cagr_lucros_5a",
    "cagr lucros (ult. 5 anos)": "cagr_lucros_5a",
    "CAGR Lucros": "cagr_lucros_5a",
    "cagr_lucros_5a": "cagr_lucros_5a",
    "cagr_lucros": "cagr_lucros_5a",
    "cagr lucros 5 anos": "cagr_lucros_5a",
    "cagr lucros 5a": "cagr_lucros_5a",
    "cagr 5a": "cagr_lucros_5a",
    "cagr 5 anos": "cagr_lucros_5a",
    "cagr lucro 5a": "cagr_lucros_5a",
    "cagr lucro 5 anos": "cagr_lucros_5a",
    "earnings_cagr": "cagr_lucros_5a",

    # div_liq_ebitda
    "Dívida líquida/EBITDA estimado": "div_liq_ebitda",
    "Divida liquida/EBITDA estimado": "div_liq_ebitda",
    "dívida líquida/ebitda estimado": "div_liq_ebitda",
    "divida liquida/ebitda estimado": "div_liq_ebitda",
    "Dívida líquida/EBITDA": "div_liq_ebitda",
    "Divida liquida/EBITDA": "div_liq_ebitda",
    "dívida líquida/ebitda": "div_liq_ebitda",
    "divida liquida/ebitda": "div_liq_ebitda",
    "Dív. Líq./EBITDA": "div_liq_ebitda",
    "Div. Liq./EBITDA": "div_liq_ebitda",
    "div_liq_ebitda": "div_liq_ebitda",
    "dl_ebitda": "div_liq_ebitda",
    "div liq/ebitda": "div_liq_ebitda",
    "div. liq./ebitda": "div_liq_ebitda",
    "divida liquida/ebitda": "div_liq_ebitda",
    "dívida líquida/ebitda": "div_liq_ebitda",
    "dl/ebitda": "div_liq_ebitda",
    "div liq / ebitda": "div_liq_ebitda",
    "net_debt_ebitda": "div_liq_ebitda",
    "net debt/ebitda": "div_liq_ebitda",

    # lpa
    "Lucro por ação estimado": "lpa",
    "Lucro por acao estimado": "lpa",
    "lucro por ação estimado": "lpa",
    "lucro por acao estimado": "lpa",
    "LPA": "lpa",
    "lpa": "lpa",
    "LPA estimado": "lpa",
    "lucro por acao": "lpa",
    "lucro por ação": "lpa",
    "eps": "lpa",

    # payout
    "Payout esperado": "payout",
    "payout esperado": "payout",
    "Payout Esperado": "payout",
    "payout": "payout",
    "Payout": "payout",
    "payout (%)": "payout",
    "payout %": "payout",
    "payout_ratio": "payout",
    "payout ratio": "payout",

    # dpa
    "Dividendo por ação bruto projetado": "dpa",
    "Dividendo por acao bruto projetado": "dpa",
    "dividendo por ação bruto projetado": "dpa",
    "dividendo por acao bruto projetado": "dpa",
    "Dividendo por ação bruto": "dpa",
    "Dividendo por acao bruto": "dpa",
    "dividendo por ação bruto": "dpa",
    "dividendo por acao bruto": "dpa",
    "DPA": "dpa",
    "dpa": "dpa",
    "DPA bruto": "dpa",
    "dividendo por acao": "dpa",
    "dividendo por ação": "dpa",
    "div por acao": "dpa",
    "div por ação": "dpa",
    "div_per_share": "dpa",

    # dy
    "Dividend Yield bruto estimado": "dy",
    "dividend yield bruto estimado": "dy",
    "Dividend Yield": "dy",
    "dividend yield": "dy",
    "DY": "dy",
    "dy": "dy",
    "DY bruto": "dy",
    "dy_bruto": "dy",
    "dy (%)": "dy",
    "dy %": "dy",
    "yield": "dy",
    "div yield": "dy",

    # cotacao
    "Cotação atual": "cotacao",
    "Cotacao atual": "cotacao",
    "cotação atual": "cotacao",
    "cotacao atual": "cotacao",
    "Cotação": "cotacao",
    "Cotacao": "cotacao",
    "cotacao": "cotacao",
    "cotação": "cotacao",
    "Preço": "cotacao",
    "Preco": "cotacao",
    "preco": "cotacao",
    "preço": "cotacao",
    "preco atual": "cotacao",
    "preço atual": "cotacao",
    "price": "cotacao",
    "cot": "cotacao",

    # preco_teto
    "Preço Teto": "preco_teto",
    "Preco Teto": "preco_teto",
    "preço teto": "preco_teto",
    "preco teto": "preco_teto",
    "Preço Teto (Bazin)": "preco_teto",
    "preco_teto": "preco_teto",
    "preço-teto": "preco_teto",
    "preco-teto": "preco_teto",
    "teto": "preco_teto",
    "target price": "preco_teto",
    "ceiling_price": "preco_teto",

    # margem_seguranca
    "Margem de segurança": "margem_seguranca",
    "Margem de seguranca": "margem_seguranca",
    "margem de segurança": "margem_seguranca",
    "margem de seguranca": "margem_seguranca",
    "Margem Segurança": "margem_seguranca",
    "Margem Seguranca": "margem_seguranca",
    "margem_seguranca": "margem_seguranca",
    "margem seguranca": "margem_seguranca",
    "margem segurança": "margem_seguranca",
    "MS": "margem_seguranca",
    "ms": "margem_seguranca",
    "m.s.": "margem_seguranca",
    "margin_of_safety": "margem_seguranca",
}

# ---------------------------------------------------------------------------
# Perfis de pontuacao
# Cada perfil mapeia campo -> (direcao, peso)
#   direcao: -1 = menor e melhor, +1 = maior e melhor
#   peso: importancia relativa do campo no perfil
# ---------------------------------------------------------------------------

SCORE_PROFILES: dict[str, dict[str, tuple[int, float]]] = {
    "value": {
        "pl_projetado":     (-1, 3.0),
        "desvio_pl":        (-1, 2.0),
        "margem_seguranca": ( 1, 3.0),
        "dy":               ( 1, 2.0),
        "div_liq_ebitda":   (-1, 2.0),
        "lpa":              ( 1, 1.5),
        "cagr_lucros_5a":   ( 1, 1.0),
        "payout":           ( 1, 1.0),
    },
    "growth": {
        "cagr_lucros_5a":   ( 1, 3.5),
        "lpa":              ( 1, 2.5),
        "pl_projetado":     (-1, 1.5),
        "desvio_pl":        (-1, 1.0),
        "div_liq_ebitda":   (-1, 2.0),
        "margem_seguranca": ( 1, 1.0),
        "dy":               ( 1, 0.5),
        "payout":           (-1, 1.0),
    },
    "dividend": {
        "dy":               ( 1, 3.5),
        "dpa":              ( 1, 2.5),
        "payout":           ( 1, 2.0),
        "margem_seguranca": ( 1, 2.0),
        "div_liq_ebitda":   (-1, 2.0),
        "pl_projetado":     (-1, 1.0),
        "cagr_lucros_5a":   ( 1, 1.0),
        "lpa":              ( 1, 1.0),
    },
    "balanced": {
        "pl_projetado":     (-1, 2.0),
        "desvio_pl":        (-1, 1.5),
        "margem_seguranca": ( 1, 2.0),
        "dy":               ( 1, 2.0),
        "cagr_lucros_5a":   ( 1, 2.0),
        "div_liq_ebitda":   (-1, 2.0),
        "lpa":              ( 1, 1.5),
        "payout":           ( 1, 1.0),
        "dpa":              ( 1, 1.0),
    },
}

# ---------------------------------------------------------------------------
# Regras de alerta
# Condicoes: "gt" (maior que), "lt" (menor que), "between" (entre)
# Severidade: "info", "aviso", "critico"
# ---------------------------------------------------------------------------

ALERT_RULES: list[dict] = [
    {
        "name": "P/L projetado elevado",
        "field": "pl_projetado",
        "condition": "gt",
        "value": 20.0,
        "severity": "aviso",
    },
    {
        "name": "P/L projetado muito elevado",
        "field": "pl_projetado",
        "condition": "gt",
        "value": 35.0,
        "severity": "critico",
    },
    {
        "name": "P/L projetado negativo (prejuizo)",
        "field": "pl_projetado",
        "condition": "lt",
        "value": 0.0,
        "severity": "critico",
    },
    {
        "name": "Divida liquida/EBITDA elevada",
        "field": "div_liq_ebitda",
        "condition": "gt",
        "value": 3.0,
        "severity": "aviso",
    },
    {
        "name": "Divida liquida/EBITDA critica",
        "field": "div_liq_ebitda",
        "condition": "gt",
        "value": 5.0,
        "severity": "critico",
    },
    {
        "name": "Margem de seguranca negativa",
        "field": "margem_seguranca",
        "condition": "lt",
        "value": 0.0,
        "severity": "aviso",
    },
    {
        "name": "Margem de seguranca muito negativa",
        "field": "margem_seguranca",
        "condition": "lt",
        "value": -30.0,
        "severity": "critico",
    },
    {
        "name": "Dividend Yield atrativo",
        "field": "dy",
        "condition": "gt",
        "value": 6.0,
        "severity": "info",
    },
    {
        "name": "Payout insustentavel",
        "field": "payout",
        "condition": "gt",
        "value": 100.0,
        "severity": "critico",
    },
    {
        "name": "Payout elevado",
        "field": "payout",
        "condition": "gt",
        "value": 80.0,
        "severity": "aviso",
    },
    {
        "name": "CAGR lucros negativo",
        "field": "cagr_lucros_5a",
        "condition": "lt",
        "value": 0.0,
        "severity": "aviso",
    },
    {
        "name": "Desvio do P/L acima da media historica",
        "field": "desvio_pl",
        "condition": "gt",
        "value": 50.0,
        "severity": "aviso",
    },
    {
        "name": "P/L na faixa historica normal",
        "field": "desvio_pl",
        "condition": "between",
        "value": (-20.0, 20.0),
        "severity": "info",
    },
]

# ---------------------------------------------------------------------------
# Quantidade padrao de acoes exibidas em rankings
# ---------------------------------------------------------------------------

DEFAULT_TOP_N: int = 20

# ---------------------------------------------------------------------------
# Classificacao de campos por tipo de formatacao
# ---------------------------------------------------------------------------

PERCENTAGE_FIELDS: list[str] = [
    "dy",
    "payout",
    "desvio_pl",
    "cagr_lucros_5a",
    "margem_seguranca",
]

CURRENCY_FIELDS: list[str] = [
    "valor_mercado",
    "lucro_liquido",
    "cotacao",
    "preco_teto",
    "dpa",
    "lpa",
]

# ---------------------------------------------------------------------------
# Classificacao de campos por direcao de preferencia
# ---------------------------------------------------------------------------

LOWER_IS_BETTER: list[str] = [
    "pl_projetado",
    "div_liq_ebitda",
]

HIGHER_IS_BETTER: list[str] = [
    "dy",
    "cagr_lucros_5a",
    "lpa",
    "margem_seguranca",
    "dpa",
    "payout",
]

# ---------------------------------------------------------------------------
# Rotulos em portugues para exibicao
# ---------------------------------------------------------------------------

FIELD_LABELS: dict[str, str] = {
    "empresa":          "Empresa",
    "ticker":           "Codigo",
    "setor":            "Setor",
    "qtd_acoes":        "Qtd. Acoes",
    "valor_mercado":    "Valor de Mercado",
    "lucro_liquido":    "Lucro Liquido Est.",
    "pl_projetado":     "P/L Projetado",
    "pl_medio_10a":     "P/L Medio (10a)",
    "desvio_pl":        "Desvio P/L (%)",
    "cagr_lucros_5a":   "CAGR Lucros 5a (%)",
    "div_liq_ebitda":   "Div.Liq./EBITDA",
    "lpa":              "LPA Est.",
    "payout":           "Payout (%)",
    "dpa":              "DPA Bruto",
    "dy":               "DY Bruto (%)",
    "cotacao":          "Cotacao",
    "preco_teto":       "Preco Teto",
    "margem_seguranca": "Margem Seg. (%)",
}

SECTOR_LABELS: list[str] = [
    "Bancos",
    "Energia",
    "Papel e Celulose",
    "Tecnologia",
    "Seguros",
    "Calcados",
    "Servicos Financeiros",
    "Agronegocio",
    "Mineracao",
    "Industrial",
    "Telecomunicacoes",
    "Automoveis e Motocicletas",
    "Oleo gas e biocomb.",
    "Shoppings",
]
