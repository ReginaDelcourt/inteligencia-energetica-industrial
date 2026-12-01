
PRD — Monitor de Inteligência Energética e Operação Industrial (SIN / ONS + CCEE)


1. Objetivo de Negócio

Monitorar a dinâmica operacional do Sistema Interligado Nacional (SIN) — com destaque para o subsistema Sudeste/Centro-Oeste (onde está o polo industrial do Rio de Janeiro) — cruzando Carga de Energia (MWmed), Geração por Fonte (Hídrica, Térmica, Eólica, Solar), Energia Armazenada nos Reservatórios (EAR %) e Custo Marginal de Operação / PLD (R$/MWh) para apoiar decisões de eficiência energética e gestão de risco tarifário na indústria.

2. Fontes de Dados Reais (Abertas e Gratuitas)

• Portal de Dados Abertos do ONS (dados.ons.org.br):
	• Carga de Energia Diária por Subsistema (CSV público atualizado diariamente via AWS S3 do ONS: https://amazonaws.com).
	• Geração por Usina / Fonte e Energia Armazenada (EAR) por Subsistema (https://amazonaws.com).
• Portal de Dados Abertos da CCEE (dadosabertos.ccee.org.br):
	• PLD Horário / Semanal por Submercado (Preços de Liquidação das Diferenças em R$/MWh).
• Arquitetura Híbrida Inteligente: O sistema tenta baixar os CSVs oficiais do ano corrente diretamente dos buckets públicos do ONS/CCEE (com @st.cache_data(ttl=3600)), e possui um gerador histórico realista de contingência (últimos 90 dias) + botão de Upload de CSV Oficial para garantir que o painel nunca quebre.

3. Estrutura de Arquivos do Novo Repositório

Ocultar código
Baixar SVG do diagrama
ASCII
├── .streamlit/
│   └── config.toml          # Tema claro forçado (legível em desktop e mobile)
├── app.py                   # Dashboard principal, gráficos Plotly e simulador industrial
├── dados_sin.py             # Conector com Dados Abertos ONS/CCEE + série histórica de fallback
├── requirements.txt         # streamlit, pandas, requests, plotly
└── README.md                # Documentação executiva do projeto

4. Funcionalidades e Componentes do Dashboard

1. Cabeçalho Executivo (Hero Banner):
	• Título: "Inteligência Operacional e Custo Energético Industrial — SIN / Brasil".
	• Badge de status da sincronização (ONS / CCEE ao vivo ou Base Histórica) + horário oficial de Brasília.
2. Filtros Interativos (Barra Lateral):
	• Subsistema Elétrico: Sudeste/Centro-Oeste (padrão, foco RJ/SP/MG), Sul, Nordeste, Norte ou Todos (SIN).
	• Janela de Análise: Últimos 7 dias, Últimos 30 dias, Últimos 90 dias.
	• Upload de CSV Oficial (ONS / CCEE) para carregar planilhas baixadas diretamente dos portais.
3. Cards de KPI (4 colunas):
	• Carga Média no Período (MWmed): Demanda elétrica do subsistema + variação percentual vs. período anterior.
	• Nível dos Reservatórios (EAR %): Percentual atual de armazenamento hídrico + status de risco hidrológico (Confortável > 60%, Atenção 40–60%, Crítico < 40%).
	• Participação Renovável (%): Fatia de geração limpa (Hídrica + Eólica + Solar) frente ao despacho térmico.
	• PLD Médio / Custo Marginal (R$/MWh): Indicador de preço de energia no mercado de curto prazo.
4. Abas Analíticas (Organização Limpa para Recrutadores e Gestores):
	• Aba 1 — Operação do Sistema & Matriz Elétrica:
		• Gráfico 1 (Área Empilhada — Plotly): Evolução diária da geração por fonte (Hídrica, Eólica, Solar, Térmica) no subsistema selecionado.
		• Gráfico 2 (Linha Dupla — Plotly): Relação inversa entre Nível dos Reservatórios (EAR %) e Custo da Energia / PLD (R$/MWh) — mostrando visualmente como a queda nos reservatórios aciona térmicas e encarece a energia industrial.
	• Aba 2 — Simulador de Impacto Financeiro Industrial ("E se?"):
		• Controles interativos para o usuário definir o perfil de uma planta industrial (ex.: Consumo Médio em MWmed de 1 a 100 MWmed, Fator de Carga % e Exposição ao Mercado Livre / Spot %).
		• Cálculo em tempo real do Custo Mensal Estimado (R$), Custo Anual Projetado (R$) e Impacto de Risco caso o PLD suba para o patamar de escassez hídrica — com gráfico de barras comparando cenário base vs. cenário de estresse hídrico e exportação de relatório em .csv.
	• Aba 3 — Dados Consolidados & Exportação:
		• Tabela detalhada por subsistema com Carga Média, EAR (%), Geração Térmica, PLD Médio e Nível de Alerta Operacional + botão de download .csv.


O público-alvo abrange gestores de utilidades, engenheiros de confiabilidade e analistas de mercado.
Os requisitos funcionais detalhados no PRD incluem:
• RF01: Integração com dados abertos do ONS com cache, fallback de 90 dias e upload de arquivos .csv.
• RF02: Exibição de 4 KPIs e Motor de Diagnóstico Inteligente com alertas e recomendações ESG/I-REC.
• RF03: Visualização geoespacial (mapa dos subsistemas), composição da matriz elétrica, correlação EAR × PLD e curva de carga diária na Aba 1.
• RF04: Previsão de curto prazo de 7 dias para Carga Elétrica e PLD com intervalo de confiança e banda de volatilidade na Aba 2.
• RF05: Simulador financeiro industrial "E se?" para cálculo comparativo de OPEX na Aba 3.
• RF06: Tabela consolidada por subsistema e exportação em .csv (UTF-8) na Aba 4.
Os requisitos não funcionais garantem responsividade, legibilidade com tema claro forçado e execução baseada 100% em fontes públicas abertas.

