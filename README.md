# ⚡ Inteligência Operacional e Custo Energético Industrial — SIN (ONS + CCEE)

Dashboard interativo desenvolvido em **Python** e **Streamlit** para monitoramento operacional do Sistema Interligado Nacional (SIN) e análise de exposição financeira de plantas industriais ao mercado de energia elétrica.

O projeto integra séries diárias de **Carga de Energia (MWmed)**, **Energia Armazenada nos Reservatórios (EAR %)**, **Matriz de Geração por Fonte** (Hídrica, Eólica, Solar e Térmica) e **Preço de Liquidação das Diferenças (PLD — R\$/MWh)**, conectando-se aos buckets públicos de Dados Abertos do **ONS** com contingência automática e suporte a upload de planilhas oficiais (`.csv`).


![alt text](dashboard_inteligencia_operacional.png)
---

## 🎯 Funcionalidades e Valor para Engenharia & Indústria

* **Monitoramento por Subsistema Elétrico:** Análise segmentada para **Sudeste/Centro-Oeste** (polo industrial RJ/SP/MG), **Sul**, **Nordeste**, **Norte** ou **SIN Consolidado**.
* **Matriz Elétrica e Transição Energética:** Acompanhamento diário do despacho entre fontes renováveis e acionamento de usinas térmicas.
* **Correlação Hidrológica × Custo Spot (PLD):** Visualização da relação inversa entre o nível dos reservatórios (`EAR %`) e o encarecimento da energia no mercado de curto prazo.
* **Simulador Financeiro Industrial ("E se?"):** Ferramenta interativa para estimar o OPEX mensal e anual de uma unidade industrial com base na demanda (`MWmed`), percentual de exposição ao mercado spot e metas de eficiência energética, comparando o cenário atual frente a um cenário de escassez hídrica.
* **Ingestão de Dados Oficiais & Exportação:** Suporte a upload de planilhas `.csv` baixadas dos portais do **ONS** e **CCEE**, além de exportação do consolidado regional.

---

## 🛠️ Stack Tecnológica

* **Linguagem:** Python 3.10+
* **Framework Web:** Streamlit
* **Engenharia & Manipulação de Dados:** Pandas, Requests, ZoneInfo
* **Visualização Analítica:** Plotly Express & Graph Objects

---

## 📂 Estrutura do Projeto

```text
├── .streamlit/
│   └── config.toml          # Configuração de tema claro e alto contraste (Desktop & Mobile)
├── app.py                   # Aplicação principal, abas analíticas e simulador industrial
├── dados_sin.py             # Conector com Dados Abertos ONS (AWS S3) e série histórica de fallback
├── requirements.txt         # Dependências do projeto
└── README.md                # Documentação do repositório


O repositório contém as principais funcionalidades como o diagnóstico operacional automático, mapa georreferenciado dos subsistemas, previsão de 7 dias (forecast preditivo), matriz elétrica, simulador financeiro "E se?" e ingestão de dados oficiais.
A stack tecnológica utiliza Python 3.10+, Streamlit, Pandas, Requests, Plotly Express e Graph Objects. A estrutura do projeto organiza os arquivos .streamlit/config.toml, app.py, dados_sin.py, requirements.txt, prd.md e README.md. O guia de execução local detalha o clone do repositório, instalação de dependências via requirements.txt e inicialização do Streamlit, além de listar as fontes de dados públicos do ONS e CCEE.