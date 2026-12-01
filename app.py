from datetime import datetime
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from dados_sin import (
    FUSO_BR,
    MAPA_NOMES_SUBSISTEMA,
    carregar_dados_ons_ou_fallback,
    classificar_risco_hidrologico,
    gerar_diagnostico_inteligente,
    gerar_previsao_7_dias,
)

st.set_page_config(
    page_title="Inteligência Energética & Operação Industrial — SIN",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        @import url('https://googleapis.com');

        :root {
            color-scheme: light !important;
        }

        html, body, [class*="css"], .stApp {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: #f8fafc !important;
            color: #0f172a !important;
        }

        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2.5rem;
            max-width: 1440px;
        }

        .section-title {
            font-size: 1.05rem;
            font-weight: 700;
            color: #0f172a !important;
            margin: 0 0 4px 0;
        }
        .section-subtitle {
            font-size: 0.8rem;
            color: #475569 !important;
            margin: 0 0 12px 0;
        }
        .sidebar-title {
            font-size: 1.05rem;
            font-weight: 700;
            color: #0f172a !important;
            margin: 0 0 12px 0;
        }

        div[data-testid="stMetric"] {
            background-color: #ffffff !important;
            border: 1px solid #cbd5e1 !important;
            border-radius: 14px;
            padding: 16px 18px;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05);
        }
        div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] p {
            font-size: 0.76rem !important;
            font-weight: 700 !important;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #475569 !important;
        }
        div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] div {
            font-size: 1.75rem !important;
            font-weight: 800 !important;
            color: #0f172a !important;
        }
        div[data-testid="stMetricDelta"], div[data-testid="stMetricDelta"] div {
            color: #334155 !important;
            font-weight: 500 !important;
        }

        div[data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #ffffff !important;
            border-radius: 14px !important;
            border: 1px solid #cbd5e1 !important;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
            padding: 10px;
        }

        /* Estilo visual do menu de navegação horizontal */
        div[data-testid="stRadio"] > div[role="radiogroup"] {
            background-color: #ffffff;
            padding: 8px 12px;
            border-radius: 12px;
            border: 1px solid #cbd5e1;
            gap: 12px;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        }
        div[data-testid="stRadio"] label p {
            font-weight: 600 !important;
            color: #0f172a !important;
            font-size: 0.9rem !important;
        }

        section[data-testid="stSidebar"] {
            background-color: #ffffff !important;
            border-right: 1px solid #e2e8f0;
        }
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] span {
            color: #0f172a !important;
        }

        .stButton > button {
            background-color: #ffffff !important;
            color: #0f172a !important;
            border-radius: 10px;
            font-weight: 600;
            border: 1px solid #cbd5e1 !important;
        }

        @media (max-width: 768px) {
            div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] div {
                font-size: 1.45rem !important;
            }
        }

        #MainMenu { visibility: hidden; }
        footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=1800, show_spinner=False)
def obter_base_sin():
    return carregar_dados_ons_ou_fallback(dias=90)


df_bruto, status_fonte, online = obter_base_sin()
df_all = df_bruto.copy()

# Cabeçalho Visual Blindado
st.markdown(
    f"""
    <div style="background: linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #0369a1 100%); padding: 24px 28px; border-radius: 16px; color: #ffffff; margin-bottom: 20px; box-shadow: 0 10px 25px -5px rgba(15, 23, 42, 0.18);">
        <div style="display: inline-block; background: rgba(56, 189, 248, 0.22); color: #e0f2fe; border: 1px solid rgba(125, 211, 252, 0.45); font-size: 0.74rem; font-weight: 700; letter-spacing: 0.04em; padding: 4px 12px; border-radius: 999px; margin-bottom: 8px;">
            ● {status_fonte}
        </div>
        <h1 style="font-size: 1.6rem; font-weight: 800; color: #ffffff; letter-spacing: -0.02em; margin: 0; line-height: 1.25;">
            ⚡ Inteligência Operacional e Custo Energético Industrial — SIN
        </h1>
        <p style="font-size: 0.9rem; color: #e2e8f0; margin-top: 6px; margin-bottom: 0;">
            Monitoramento de carga elétrica, reservatórios hídricos (EAR), previsão de 7 dias e impacto do PLD na operação industrial.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Barra Lateral
with st.sidebar:
    st.markdown('<p class="sidebar-title">🎛️ Parâmetros do Sistema</p>', unsafe_allow_html=True)
    if st.button("↻ Sincronizar Dados ONS", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.divider()

    subsistemas_opcoes = [
        "Sudeste/Centro-Oeste",
        "Sul",
        "Nordeste",
        "Norte",
        "Todos (SIN Consolidado)",
    ]
    sub_sel = st.selectbox("Subsistema Elétrico", subsistemas_opcoes, index=0)

    janela_map = {"Últimos 7 dias": 7, "Últimos 30 dias": 30, "Últimos 90 dias": 90}
    janela_label = st.selectbox("Janela de Análise", list(janela_map.keys()), index=1)
    dias_sel = janela_map[janela_label]

    st.divider()
    st.markdown('<p class="sidebar-title">📂 Importar CSV Oficial (ONS/CCEE)</p>', unsafe_allow_html=True)
    arquivo_csv = st.file_uploader(
        "Carregar planilha CSV",
        type=["csv"],
        help="Envie CSV com colunas 'data', 'subsistema', 'carga_mwmed', 'ear_pct' ou 'pld_rs_mwh'.",
    )

    if arquivo_csv is not None:
        try:
            try:
                df_up = pd.read_csv(arquivo_csv, sep=None, engine="python", encoding="utf-8-sig")
            except UnicodeDecodeError:
                arquivo_csv.seek(0)
                df_up = pd.read_csv(arquivo_csv, sep=None, engine="python", encoding="latin-1")

            df_up.columns = [c.strip().lower() for c in df_up.columns]
            if "data" in df_up.columns and "subsistema" in df_up.columns:
                df_up["data"] = pd.to_datetime(df_up["data"], errors="coerce").dt.date
                df_up["subsistema"] = (
                    df_up["subsistema"]
                    .astype(str)
                    .str.strip()
                    .str.upper()
                    .map(lambda x: MAPA_NOMES_SUBSISTEMA.get(x, x.title()))
                )
                for col_num in ["carga_mwmed", "ear_pct", "pld_rs_mwh", "ger_hidrica", "ger_termica", "ger_eolica", "ger_solar"]:
                    if col_num in df_up.columns:
                        df_up[col_num] = pd.to_numeric(
                            df_up[col_num].astype(str).str.replace(",", "."), errors="coerce"
                        )
                df_up = df_up.dropna(subset=["data", "subsistema"])
                if not df_up.empty:
                    for col_atual in ["carga_mwmed", "ear_pct", "pld_rs_mwh"]:
                        if col_atual in df_up.columns:
                            df_all = pd.merge(
                                df_all.drop(columns=[col_atual]),
                                df_up[["data", "subsistema", col_atual]].drop_duplicates(["data", "subsistema"]),
                                on=["data", "subsistema"],
                                how="left",
                            )
                            df_all[col_atual] = df_all[col_atual].fillna(df_bruto[col_atual])
                    df_all["risco_hidrologico"] = df_all["ear_pct"].apply(classificar_risco_hidrologico)
                    st.success("✅ Dados do CSV integrados!")
            else:
                st.error("O CSV precisa conter as colunas 'data' e 'subsistema'.")
        except Exception as err:
            st.error(f"Erro ao processar CSV: {err}")

    st.divider()
    st.markdown(
        """
        <div style="font-size: 0.78rem; color: #475569; line-height: 1.55;">
            <strong>Indicador de Risco Hidrológico (EAR):</strong><br>
            🟢 <b>Confortável:</b> EAR ≥ 60%<br>
            🟠 <b>Atenção:</b> EAR entre 40% e 59,9%<br>
            🔴 <b>Crítico:</b> EAR &lt; 40% (acionamento térmico elevado)
        </div>
        """,
        unsafe_allow_html=True,
    )

# Filtragem Temporal e por Subsistema
datas_unicas = sorted(df_all["data"].unique())
datas_recorte = datas_unicas[-dias_sel:] if len(datas_unicas) >= dias_sel else datas_unicas
df_periodo = df_all[df_all["data"].isin(datas_recorte)].copy()

if sub_sel == "Todos (SIN Consolidado)":
    df_view = (
        df_periodo.groupby("data", as_index=False)
        .agg(
            carga_mwmed=("carga_mwmed", "sum"),
            ear_pct=("ear_pct", "mean"),
            pld_rs_mwh=("pld_rs_mwh", "mean"),
            ger_hidrica=("ger_hidrica", "sum"),
            ger_termica=("ger_termica", "sum"),
            ger_eolica=("ger_eolica", "sum"),
            ger_solar=("ger_solar", "sum"),
        )
.sort_values("data")
)
    df_view["subsistema"] = "SIN Consolidado"
    df_view["risco_hidrologico"] = df_view["ear_pct"].apply(classificar_risco_hidrologico)
else:
    df_view = df_periodo[df_periodo["subsistema"] == sub_sel].sort_values("data").copy()

#Cálculos dos KPIs#

ultima_linha = df_view.tail(1).squeeze()
primeira_linha = df_view.head(1).squeeze()
carga_media = float(df_view["carga_mwmed"].mean())
var_carga_pct = ((float(ultima_linha["carga_mwmed"]) / max(float(primeira_linha["carga_mwmed"]), 1.0)) - 1.0) * 100.0
ear_atual = float(ultima_linha["ear_pct"])
risco_atual = str(ultima_linha["risco_hidrologico"])
total_gerado = float(
df_view["ger_hidrica"].sum()
+ df_view["ger_termica"].sum()
+ df_view["ger_eolica"].sum()
+ df_view["ger_solar"].sum()
)
total_renovavel = float(
df_view["ger_hidrica"].sum() + df_view["ger_eolica"].sum() + df_view["ger_solar"].sum()
)
pct_renovavel = (total_renovavel / max(total_gerado, 1.0)) * 100.0
pld_medio = float(df_view["pld_rs_mwh"].mean())
pld_atual = float(ultima_linha["pld_rs_mwh"])

#Cards de KPI (4 colunas)#

k1, k2, k3, k4 = st.columns(4)
k1.metric(
label="Carga Média no Período",
value=f"{carga_media:,.0f} MWmed".replace(",", "."),
delta=f"{var_carga_pct:+.1f}% na ponta do período",
delta_color="off",
)
k2.metric(
label="Reservatórios (EAR Atual)",
value=f"{ear_atual:.1f}%",
delta=f"Status: {risco_atual}",
delta_color="off",
)
k3.metric(
label="Participação Renovável",
value=f"{pct_renovavel:.1f}%",
delta="Hídrica + Eólica + Solar",
delta_color="off",
)
k4.metric(
label="PLD Médio (Custo Spot)",
value=f"R$ {pld_medio:,.2f}/MWh".replace(",", "X").replace(".", ",").replace("X", "."),
delta=f"Atual: R$ {pld_atual:.2f}/MWh",
delta_color="off",
)

#Diagnóstico Automático Inteligente#

insights = gerar_diagnostico_inteligente(
subsistema=sub_sel,
ear_atual=ear_atual,
pct_renovavel=pct_renovavel,
pld_atual=pld_atual,
pld_medio=pld_medio,
var_carga_pct=var_carga_pct,
)
st.write("")
with st.container(border=True):
    st.markdown(
f'🧠 Diagnóstico Operacional Automático — {sub_sel}',
unsafe_allow_html=True,
)
cols_ins = st.columns(len(insights))
for col_box, (icone, titulo_ins, texto_ins) in zip(cols_ins, insights):
    with col_box:
        st.markdown(
f"""


{icone} {titulo_ins}


{texto_ins}


""",
unsafe_allow_html=True,
)
st.write("")

#Menu de Navegação Exclusivo (Renderiza apenas a visão escolhida)#

OPCOES_SECAO = [
"📊 Operação & Mapa do SIN",
"🔮 Previsão 7 Dias (Forecast)",
"🏭 Simulador de Custo Industrial",
"📋 Consolidado Regional & CSV",
]
secao_ativa = st.radio(
"Selecione a visão analítica:",
options=OPCOES_SECAO,
horizontal=True,
label_visibility="collapsed",
)
st.write("")
CORES_RISCO = {
"Confortável": "#16a34a",
"Atenção": "#f59e0b",
"Crítico": "#dc2626",
}

#VISÃO 1: OPERAÇÃO & MAPA DO SIN#

if secao_ativa == "📊 Operação & Mapa do SIN":
    col_mapa, col_matriz = st.columns((1.0, 1.15), gap="medium")
with col_mapa:
    with st.container(border=True):
        st.markdown(
'🗺️ Mapa Georreferenciado dos Subsistemas (SIN)',
unsafe_allow_html=True,
)
st.markdown(
'Tamanho proporcional à carga média (MWmed) • Cor indica risco hidrológico (EAR)',
unsafe_allow_html=True,
)
df_mapa = (
df_periodo.groupby(["subsistema", "lat", "lon", "polo_principal"], as_index=False)
.agg(
carga_media=("carga_mwmed", "mean"),
ear_atual=("ear_pct", "last"),
pld_medio=("pld_rs_mwh", "mean"),
)
)
df_mapa["Risco Hidrológico"] = df_mapa["ear_atual"].apply(classificar_risco_hidrologico)
fig_map = px.scatter_map(
df_mapa,
lat="lat",
lon="lon",
size="carga_media",
color="Risco Hidrológico",
color_discrete_map=CORES_RISCO,
category_orders={"Risco Hidrológico": ["Crítico", "Atenção", "Confortável"]},
size_max=34,
zoom=3.1,
center={"lat": -15.5, "lon": -49.5},
hover_name="subsistema",
hover_data={
"polo_principal": True,
"carga_media": ":,.0f",
"ear_atual": ":.1f",
"pld_medio": ":.2f",
"lat": False,
"lon": False,
},
labels={
"polo_principal": "Polos Industriais",
"carga_media": "Carga Média (MWmed)",
"ear_atual": "EAR Atual (%)",
"pld_medio": "PLD Médio (R$/MWh)",
},
)
fig_map.update_layout(
map_style="carto-positron",
height=340,
margin=dict(l=0, r=0, t=0, b=0),
legend=dict(
orientation="h",
yanchor="bottom",
y=0.02,
xanchor="left",
x=0.02,
bgcolor="rgba(255,255,255,0.92)",
bordercolor="#cbd5e1",
borderwidth=1,
),
)
st.plotly_chart(fig_map, use_container_width=True)
with col_matriz:
    with st.container(border=True):
        st.markdown(
f'⚡ Composição Diária da Geração por Fonte — {sub_sel}',
unsafe_allow_html=True,
)
st.markdown(
'Despacho diário (MWmed) entre fontes renováveis e geração térmica',
unsafe_allow_html=True,
)
fig_area = go.Figure()
fontes_cfg = [
("ger_hidrica", "Hídrica", "#1d4ed8"),
("ger_eolica", "Eólica", "#0ea5e9"),
("ger_solar", "Solar", "#f59e0b"),
("ger_termica", "Térmica", "#dc2626"),
]
for col_f, nome_f, cor_f in fontes_cfg:
    fig_area.add_trace(
go.Scatter(
x=df_view["data"],
y=df_view[col_f],
name=nome_f,
mode="lines",
stackgroup="one",
line=dict(width=0.5, color=cor_f),
fillcolor=cor_f,
)
)
fig_area.update_layout(
height=340,
plot_bgcolor="rgba(0,0,0,0)",
paper_bgcolor="rgba(0,0,0,0)",
margin=dict(l=10, r=10, t=20, b=10),
legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
yaxis=dict(title="MWmed", gridcolor="#f1f5f9"),
hovermode="x unified",
)
st.plotly_chart(fig_area, use_container_width=True)
col_dual, col_carga = st.columns((1.0, 1.0), gap="medium")
with col_dual:
    with st.container(border=True):
        st.markdown(
'💧 Reservatórios (EAR %) × Custo da Energia (PLD)',
unsafe_allow_html=True,
)
st.markdown(
'Relação inversa entre armazenagem hídrica e preço spot',
unsafe_allow_html=True,
)
fig_dual = make_subplots(specs=[[{"secondary_y": True}]])
fig_dual.add_trace(
go.Scatter(
x=df_view["data"],
y=df_view["ear_pct"],
name="EAR Reservatórios (%)",
mode="lines+markers",
line=dict(color="#0284c7", width=2.6),
marker=dict(size=4),
),
secondary_y=False,
)
fig_dual.add_trace(
go.Scatter(
x=df_view["data"],
y=df_view["pld_rs_mwh"],
name="PLD (R$/MWh)",
mode="lines",
line=dict(color="#dc2626", width=2.4, dash="dot"),
),
secondary_y=True,
)
fig_dual.update_layout(
height=280,
plot_bgcolor="rgba(0,0,0,0)",
paper_bgcolor="rgba(0,0,0,0)",
margin=dict(l=10, r=10, t=20, b=10),
legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
hovermode="x unified",
)
fig_dual.update_yaxes(title_text="EAR (%)", secondary_y=False, range=(0, 100), gridcolor="#f1f5f9")
fig_dual.update_yaxes(title_text="PLD (R$/MWh)", secondary_y=True, showgrid=False)
st.plotly_chart(fig_dual, use_container_width=True)
with col_carga:
    with st.container(border=True):
        st.markdown(
f'📈 Curva de Carga Elétrica Diária — {sub_sel}',
unsafe_allow_html=True,
)
st.markdown(
'Demanda diária (MWmed) colorida por status de risco hidrológico',
unsafe_allow_html=True,
)
fig_carga = px.bar(
df_view,
x="data",
y="carga_mwmed",
color="risco_hidrologico",
color_discrete_map=CORES_RISCO,
labels={"data": "Data", "carga_mwmed": "Carga (MWmed)", "risco_hidrologico": "Risco"},
)
fig_carga.update_layout(
height=280,
plot_bgcolor="rgba(0,0,0,0)",
paper_bgcolor="rgba(0,0,0,0)",
margin=dict(l=10, r=10, t=20, b=10),
yaxis=dict(gridcolor="#f1f5f9"),
)
st.plotly_chart(fig_carga, use_container_width=True)

#VISÃO 2: PREVISÃO 7 DIAS (FORECAST)#

if secao_ativa == "🔮 Previsão 7 Dias (Forecast)":
    df_forecast = gerar_previsao_7_dias(df_view)
df_hist_recente = df_view.tail(14).copy()
col_f1, col_f2 = st.columns(2, gap="medium")
with col_f1:
    with st.container(border=True):
        st.markdown(
f'🔮 Projeção de Carga Elétrica (7 Dias) — {sub_sel}',
unsafe_allow_html=True,
)
st.markdown(
'Histórico recente (14d) + tendência projetada com faixa de confiança',
unsafe_allow_html=True,
)
fig_fc_carga = go.Figure()
fig_fc_carga.add_trace(
go.Scatter(
x=df_hist_recente["data"],
y=df_hist_recente["carga_mwmed"],
name="Observado (MWmed)",
mode="lines+markers",
line=dict(color="#0f172a", width=2.5),
)
)
if not df_forecast.empty:
    fig_fc_carga.add_trace(
go.Scatter(
x=df_forecast["data"],
y=df_forecast["carga_max"],
mode="lines",
line=dict(width=0),
showlegend=False,
hoverinfo="skip",
)
)
fig_fc_carga.add_trace(
go.Scatter(
x=df_forecast["data"],
y=df_forecast["carga_min"],
mode="lines",
line=dict(width=0),
fill="tonexty",
fillcolor="rgba(37, 99, 235, 0.16)",
name="Intervalo de Confiança",
)
)
fig_fc_carga.add_trace(
go.Scatter(
x=df_forecast["data"],
y=df_forecast["carga_prev"],
name="Previsão 7d (MWmed)",
mode="lines+markers",
line=dict(color="#2563eb", width=2.8, dash="dash"),
)
)
fig_fc_carga.update_layout(
height=320,
plot_bgcolor="rgba(0,0,0,0)",
paper_bgcolor="rgba(0,0,0,0)",
margin=dict(l=10, r=10, t=20, b=10),
legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
yaxis=dict(title="MWmed", gridcolor="#f1f5f9"),
hovermode="x unified",
)
st.plotly_chart(fig_fc_carga, use_container_width=True)
with col_f2:
    with st.container(border=True):
        st.markdown(
f'💹 Projeção de Custo Spot / PLD (7 Dias) — {sub_sel}',
unsafe_allow_html=True,
)
st.markdown(
'Tendência de preço (R$/MWh) e banda de volatilidade para programação industrial',
unsafe_allow_html=True,
)
fig_fc_pld = go.Figure()
fig_fc_pld.add_trace(
go.Scatter(
x=df_hist_recente["data"],
y=df_hist_recente["pld_rs_mwh"],
name="PLD Observado (R$/MWh)",
mode="lines+markers",
line=dict(color="#0f172a", width=2.5),
)
)
if not df_forecast.empty:
    fig_fc_pld.add_trace(
go.Scatter(
x=df_forecast["data"],
y=df_forecast["pld_max"],
mode="lines",
line=dict(width=0),
showlegend=False,
hoverinfo="skip",
)
)
fig_fc_pld.add_trace(
go.Scatter(
x=df_forecast["data"],
y=df_forecast["pld_min"],
mode="lines",
line=dict(width=0),
fill="tonexty",
fillcolor="rgba(220, 38, 38, 0.14)",
name="Banda de Volatilidade",
)
)
fig_fc_pld.add_trace(
go.Scatter(
x=df_forecast["data"],
y=df_forecast["pld_prev"],
name="PLD Projetado 7d",
mode="lines+markers",
line=dict(color="#dc2626", width=2.8, dash="dash"),
)
)
fig_fc_pld.update_layout(
height=320,
plot_bgcolor="rgba(0,0,0,0)",
paper_bgcolor="rgba(0,0,0,0)",
margin=dict(l=10, r=10, t=20, b=10),
legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
yaxis=dict(title="R$/MWh", gridcolor="#f1f5f9"),
hovermode="x unified",
)
st.plotly_chart(fig_fc_pld, use_container_width=True)
if not df_forecast.empty:
    with st.container(border=True):
        st.markdown(
'📅 Tabela Detalhada de Previsão (Próximos 7 Dias)',
unsafe_allow_html=True,
)
df_fc_tab = df_forecast.copy()
df_fc_tab.columns = [
"Data Prevista",
"Carga Projetada (MWmed)",
"Carga Mínima (IC)",
"Carga Máxima (IC)",
"PLD Projetado (R$/MWh)",
"PLD Mínimo (IC)",
"PLD Máximo (IC)",
]
st.dataframe(
df_fc_tab.style.format(
{
"Carga Projetada (MWmed)": "{:,.1f}",
"Carga Mínima (IC)": "{:,.1f}",
"Carga Máxima (IC)": "{:,.1f}",
"PLD Projetado (R$/MWh)": "R$ {:.2f}",
"PLD Mínimo (IC)": "R$ {:.2f}",
"PLD Máximo (IC)": "R$ {:.2f}",
}
),
use_container_width=True,
hide_index=True,
)

#VISÃO 3: SIMULADOR DE CUSTO INDUSTRIAL#

if secao_ativa == "🏭 Simulador de Custo Industrial":
    with st.container(border=True):
        st.markdown(
'🏭 Simulador de Exposição Tarifária e Eficiência Energética Industrial',
unsafe_allow_html=True,
)
st.markdown(
'Estime o impacto financeiro mensal e anual para uma planta industrial conforme o regime hidrológico',
unsafe_allow_html=True,
)
c_sim1, c_sim2, c_sim3 = st.columns(3)
consumo_mw = c_sim1.slider("Demanda Média da Planta (MWmed)", min_value=1.0, max_value=100.0, value=15.0, step=0.5)
pct_spot = c_sim2.slider("Exposição ao Mercado Livre / Spot (%)", min_value=10, max_value=100, value=40, step=5)
ganho_eficiencia = c_sim3.slider("Meta de Eficiência Energética (%)", min_value=0, max_value=25, value=8, step=1)
horas_mes = 730.0
mwh_mes = consumo_mw * horas_mes
preco_contrato_fixo = 165.0
fracao_spot = pct_spot / 100.0
fracao_fixa = 1.0 - fracao_spot
tarifa_media_atual = (fracao_fixa * preco_contrato_fixo) + (fracao_spot * pld_atual)
custo_mensal_atual = mwh_mes * tarifa_media_atual
pld_estresse = max(pld_atual * 1.85, 295.0)
tarifa_estresse = (fracao_fixa * preco_contrato_fixo) + (fracao_spot * pld_estresse)
custo_mensal_estresse = mwh_mes * tarifa_estresse
economia_eficiencia_anual = (custo_mensal_atual * (ganho_eficiencia / 100.0)) * 12.0
s1, s2, s3 = st.columns(3)
s1.metric(
"Custo Mensal Estimado (Cenário Atual)",
f"R$ {custo_mensal_atual:,.0f}".replace(",", "."),
delta=f"{mwh_mes:,.0f} MWh/mês".replace(",", "."),
delta_color="off",
)
s2.metric(
"Custo Mensal em Escassez Hídrica",
f"R$ {custo_mensal_estresse:,.0f}".replace(",", "."),
delta=f"+R$ {(custo_mensal_estresse - custo_mensal_atual):,.0f}/mês de risco".replace(",", "."),
delta_color="off",
)
s3.metric(
f"Economia Anual (Meta {ganho_eficiencia}% Eficiência)",
f"R$ {economia_eficiencia_anual:,.0f}/ano".replace(",", "."),
delta="Redução direta no OPEX energético",
delta_color="off",
)
df_cenarios = pd.DataFrame(
{
"Cenário": [
"1. Cenário Atual (Com Eficiência)",
"2. Cenário Atual (Base)",
"3. Estresse Hidrológico (PLD Alto)",
],
"Custo_Mensal_RS": [
custo_mensal_atual * (1.0 - ganho_eficiencia / 100.0),
custo_mensal_atual,
custo_mensal_estresse,
],
}
)
fig_sim = px.bar(
df_cenarios,
x="Cenário",
y="Custo_Mensal_RS",
text_auto=".3s",
color="Cenário",
color_discrete_sequence=["#16a34a", "#1d4ed8", "#dc2626"],
labels={"Custo_Mensal_RS": "Custo Mensal Estimado (R$)"},
)
fig_sim.update_layout(
height=290,
showlegend=False,
plot_bgcolor="rgba(0,0,0,0)",
paper_bgcolor="rgba(0,0,0,0)",
margin=dict(l=10, r=10, t=20, b=10),
yaxis=dict(gridcolor="#f1f5f9"),
)
st.plotly_chart(fig_sim, use_container_width=True)

#VISÃO 4: CONSOLIDADO REGIONAL & CSV#

if secao_ativa == "📋 Consolidado Regional & CSV":
    with st.container(border=True):
        col_hdr, col_dl = st.columns((3.5, 1.0))
    with col_hdr:
        st.markdown(
'📋 Consolidado Operacional por Subsistema (SIN)',
unsafe_allow_html=True,
)
st.markdown(
f'Médias operacionais e última leitura na janela selecionada ({janela_label})',
unsafe_allow_html=True,
)
df_resumo = (
df_periodo.groupby(["subsistema", "polo_principal"], as_index=False)
.agg(
carga_media=("carga_mwmed", "mean"),
ear_atual=("ear_pct", "last"),
pld_medio=("pld_rs_mwh", "mean"),
ger_hidrica_media=("ger_hidrica", "mean"),
ger_termica_media=("ger_termica", "mean"),
ger_eolica_media=("ger_eolica", "mean"),
ger_solar_media=("ger_solar", "mean"),
)
.sort_values("carga_media", ascending=False)
)
df_resumo["Status Hidrológico"] = df_resumo["ear_atual"].apply(classificar_risco_hidrologico)
df_resumo_exibir = df_resumo.copy()
df_resumo_exibir.columns = [
"Subsistema",
"Polos Industriais",
"Carga Média (MWmed)",
"EAR Atual (%)",
"PLD Médio (R$/MWh)",
"Hídrica (MWmed)",
"Térmica (MWmed)",
"Eólica (MWmed)",
"Solar (MWmed)",
"Status Hidrológico",
]
with col_dl:
    csv_data = df_resumo_exibir.to_csv(index=False, sep=";").encode("utf-8-sig")
st.download_button(
label="⬇ Exportar CSV",
data=csv_data,
file_name=f"inteligencia_energetica_sin_{datetime.now(FUSO_BR).strftime('%Y-%m-%d')}.csv",
mime="text/csv",
use_container_width=True,
)
def estilo_risco(val):
    if val == "Crítico":
        return "background-color: #fef2f2; color: #dc2626; font-weight: bold;"
    if val == "Atenção":
        return "background-color: #fffbeb; color: #d97706; font-weight: bold;"
        return "background-color: #f0fdf4; color: #16a34a; font-weight: bold;"
st.dataframe(
df_resumo_exibir.style.map(estilo_risco, subset=["Status Hidrológico"]).format(
{
"Carga Média (MWmed)": "{:,.1f}",
"EAR Atual (%)": "{:.1f}%",
"PLD Médio (R$/MWh)": "R$ {:.2f}",
"Hídrica (MWmed)": "{:,.1f}",
"Térmica (MWmed)": "{:,.1f}",
"Eólica (MWmed)": "{:,.1f}",
"Solar (MWmed)": "{:,.1f}",
}
),
use_container_width=True,
hide_index=True,
)