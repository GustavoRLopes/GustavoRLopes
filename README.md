# Apurador de Carteira

Analisador de portfólio de investimentos para o mercado brasileiro de ações.

Processa planilhas com indicadores fundamentalistas (~80 ações), gera rankings, aplica filtros clássicos de investimento (Graham, Bazin, Fórmula Mágica) e compara evolução mês a mês.

## Instalação

```bash
pip install -r requirements.txt
```

## Uso

### Analisar planilha

```bash
python -m apurador analisar planilha.csv --perfil balanced --top 20
```

Perfis disponíveis: `value`, `growth`, `dividend`, `balanced`

### Salvar snapshot mensal

```bash
python -m apurador analisar planilha.csv --salvar-snapshot --data 2026-06
```

### Comparar com mês anterior

```bash
python -m apurador comparar planilha_atual.csv --anterior snapshots/2026-05.json
```

### Ver histórico e tendências

```bash
python -m apurador historico
```

## O que o sistema analisa

- **Score composto**: pontuação multi-fator (0-100) combinando P/L, DY, CAGR, dívida, margem de segurança
- **Rankings**: top ações por cada indicador (menor P/L, maior DY, maior CAGR, etc.)
- **Filtro Bazin**: ações com DY >= 6% e desconto vs preço teto
- **Filtro Graham**: P/L <= 15, baixa dívida, margem de segurança
- **Fórmula Mágica**: ranking combinado de Earnings Yield + CAGR (exclui financeiras)
- **Filtro Conservador**: P/L < 10, CAGR positivo, dívida < 2x, DY > 4%
- **Alertas**: P/L negativo, dívida elevada, DY excepcional, oportunidades Bazin
- **Análise setorial**: médias por setor e melhor ação de cada
- **Comparação mensal**: maiores altas/quedas, mudanças de valuation, entradas/saídas

## Formato da planilha

Aceita CSV (`;` ou `,`) e XLSX. Colunas esperadas:

| Coluna | Descrição |
|--------|-----------|
| Empresa | Nome da empresa |
| Código | Ticker (ex: WEGE3) |
| Atuação | Setor |
| P/L projetado | Preço/Lucro projetado |
| Dividend Yield bruto estimado | DY % |
| CAGR lucros (últ. 5 anos) | Crescimento lucros 5a % |
| Dívida líquida/EBITDA estimado | Alavancagem |
| Cotação atual | Preço atual R$ |
| Preço Teto | Preço teto Bazin R$ |
| Margem de segurança | Desconto vs teto % |
| Lucro por ação estimado | LPA R$ |
| Payout esperado | Payout % |
| Dividendo por ação bruto | DPA R$ |
