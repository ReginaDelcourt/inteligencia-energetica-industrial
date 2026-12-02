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

st.set_page_config(page_title="Inteligência Energética — SIN", page_icon="⚡", layout="wide")

st.markdown(
    """
    <style>
        :root { color-scheme: light !important; }
        html, body, [class*="css"], .stApp {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background-color: #f8fafc !important;
            color: #0f172a !important;
        }
        .block-container { padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1400px; }
        .sec-title { font-size: 1.05rem; font-weight: 700; color: #0f172a !important; margin: 0 0 2px 0; }
        .sec-sub { font-size: 0.8rem; color: #475569 !important; margin: 0 0 10px 0; }
        div[data-testid="stMetric"] {
            background-color: #ffffff !important;
            border: 1px solid #cbd5e1 !important;
            border-radius: 12px;
            padding: 14px 16px;
        }
        div[data-testid="stMetricLabel"] p { font-size: 0.75rem !important; font-weight: 700 !important; color: #475569 !important; text-transform: uppercase; }
        div[data-testid="stMetricValue"] div { font-size: 1.65rem !important; font-weight: 800 !important; color: #0f172a !important; }
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #ffffff !important;
            border-radius: 12px !important;
            border: 1px solid #cbd5e1 !important;
            padding: 10px;
        }
        section[data-testid="stSidebar"] { background-color: #ffffff !important; border-right: 1px solid #e2e8f0; }
        section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] p { color: #0f172a !important; }
        #MainMenu { visibility: hidden; }
        footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

CORES_RISCO = {"Confortável": "#16a34a", "Atenção": "#f59e0b", "Crítico": "#dc2626"}


@st.cache_data(ttl=1800, show_spinner=False)
def obter_base_sin():
    return carregar_dados_ons_ou_fallback(dias=90)


df_bruto, status_fonte, _ = obter_base_sin()
df_all = df_bruto.copy()

# Cabeçalho Visual Limpo
st.markdown(
    f"""
    <div style="background: linear-gradient(135deg, #0f172a 0%, #1e293b 65%, #0369a1 100%); padding: 22px 26px; border-radius: 14px; color: #ffffff; margin-bottom: 18px;">
        <span style="background: rgba(56,189,248,0.22); color: #e0f2fe; border: 1px solid rgba(125,211,252,0.45); font-size: 0.74rem; font-weight: 700; padding: 3px 10px; border-radius: 999px;">● {status_fonte}</span>
        <h1 style="font-size: 1.5rem; font-weight: 800; color: #ffffff; margin: 10px 0 4px 0;">⚡ Inteligência Operacional e Custo Energético Industrial — SIN</h1>
        <p style="font-size: 0.88rem; color: #e2e8f0; margin: 0;">Monitoramento de carga elétrica, reservatórios (EAR), previsão de 7 dias e impacto do PLD na operação industrial.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Sidebar
with st.sidebar:
    st.markdown("### 🎛️ Parâmetros do Sistema")
    if st.button("↻ Sincronizar Dados ONS", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.divider()
    sub_sel = st.selectbox("Subsistema Elétrico", ["Sudeste/Centro-Oeste", "Sul", "Nordeste", "Norte", "Todos (SIN Consolidado)"], index=0)
    janela_map = {"Últimos 7 dias": 7, "Últimos 30 dias": 30, "Últimos 90 dias": 90}
    janela_label = st.selectbox("Janela de Análise", list(janela_map.keys()), index=1)
    dias_sel = janela_map[janela_label]

    st.divider()
    st.markdown("### 📂 Importar CSV (ONS/CCEE)")
    arquivo_csv = st.file_uploader("Carregar planilha CSV", type=["csv"])
    if arquivo_csv is not None:
        try:
            df_up = pd.read_csv(arquivo_csv, sep=None, engine="python", encoding="utf-8-sig")
            df_up.columns = [c.strip().lower() for c in df_up.columns]
            if "data" in df_up.columns and "subsistema" in df_up.columns:
                df_up["data"] = pd.to_datetime(df_up["data"], errors="coerce").dt.date
                df_up["subsistema"] = df_up["subsistema"].astype(str).str.strip().str.upper().map(lambda x: MAPA_NOMES_SUBSISTEMA.get(x, x.title()))
                for col_num in ["carga_mwmed", "ear_pct", "pld_rs_mwh"]:
                    if col_num in df_up.columns:
                        df_up[col_num] = pd.to_numeric(df_up[col_num].astype(str).str.replace(",", "."), errors="coerce")
                        df_all = pd.merge(df_all.drop(columns=[col_num]), df_up[["data", "subsistema", col_num]].drop_duplicates(["data", "subsistema"]), on=["data", "subsistema"], how="left")
                        df_all[col_num] = df_all[col_num].fillna(df_bruto[col_num])
                df_all["risco_hidrologico"] = df_all["ear_pct"].apply(classificar_risco_hidrologico)
                st.success("CSV integrado!")
        except Exception as err:
            st.error(f"Erro ao ler CSV: {err}")

# Filtros e KPIs
datas_unicas = sorted(df_all["data"].unique())
datas_recorte = datas_unicas[-dias_sel:] if len(datas_unicas) >= dias_sel else datas_unicas
df_periodo = df_all[df_all["data"].isin(datas_recorte)].copy()

if sub_sel == "Todos (SIN Consolidado)":
    df_view = df_periodo.groupby("data", as_index=False).agg(
        carga_mwmed=("carga_mwmed", "sum"), ear_pct=("ear_pct", "mean"), pld_rs_mwh=("pld_rs_mwh", "mean"),
        ger_hidrica=("ger_hidrica", "sum"), ger_termica=("ger_termica", "sum"), ger_eolica=("ger_eolica", "sum"), ger_solar=("ger_solar", "sum"),
    ).sort_values("data")
    df_view["subsistema"] = "SIN Consolidado"
    df_view["risco_hidrologico"] = df_view["ear_pct"].apply(classificar_risco_hidrologico)
else:
    df_view = df_periodo[df_periodo["subsistema"] == sub_sel].sort_values("data").copy()

ultima = df_view.tail(1).squeeze()
primeira = df_view.head(1).squeeze()
carga_media = float(df_view["carga_mwmed"].mean())
var_carga = ((float(ultima["carga_mwmed"]) / max(float(primeira["carga_mwmed"]), 1.0)) - 1.0) * 100.0
ear_atual = float(ultima["ear_pct"])
risco_atual = str(ultima["risco_hidrologico"])
tot_ger = float(df_view["ger_hidrica"].sum() + df_view["ger_termica"].sum() + df_view["ger_eolica"].sum() + df_view["ger_solar"].sum())
pct_ren = (float(df_view["ger_hidrica"].sum() + df_view["ger_eolica"].sum() + df_view["ger_solar"].sum()) / max(tot_ger, 1.0)) * 100.0
pld_medio = float(df_view["pld_rs_mwh"].mean())
pld_atual = float(ultima["pld_rs_mwh"])

k1, k2, k3, k4 = st.columns(4)
k1.metric("Carga Média", f"{carga_media:,.0f} MWmed".replace(",", "."), delta=f"{var_carga:+.1f}% na ponta", delta_color="off")
k2.metric("Reservatórios (EAR)", f"{ear_atual:.1f}%", delta=f"Status: {risco_atual}", delta_color="off")
k3.metric("Energia Renovável", f"{pct_ren:.1f}%", delta="Hídrica + Eólica + Solar", delta_color="off")
k4.metric("PLD Médio (Spot)", f"R$ {pld_medio:,.2f}/MWh".replace(",", "X").replace(".", ",").replace("X", "."), delta=f"Atual: R$ {pld_atual:.2f}", delta_color="off")

# Diagnóstico Inteligente
insights = gerar_diagnostico_inteligente(sub_sel, ear_atual, pct_ren, pld_atual, pld_medio, var_carga)
st.write("")
with st.container(border=True):
    st.markdown(f'<p class="sec-title">🧠 Diagnóstico Operacional Automático — {sub_sel}</p>', unsafe_allow_html=True)
    cols_ins = st.columns(len(insights))
    for box, (ico, tit, txt) in zip(cols_ins, insights):
        with box:
            st.markdown(f"**{ico} {tit}**\n\n<span style='font-size:0.82rem;color:#334155;'>{txt}</span>", unsafe_allow_html=True)

# Seção 1: Mapa Nativo Leve + Composição da Matriz
st.write("")
c_map, c_mat = st.columns((1.0, 1.2), gap="medium")
with c_map:
    with st.container(border=True):
        st.markdown('<p class="sec-title">🗺️ Subsistemas do SIN (Carga & Risco)</p>', unsafe_allow_html=True)
        st.markdown('<p class="sec-sub">Tamanho proporcional à carga • Cor indica risco hidrológico</p>', unsafe_allow_html=True)
        df_mapa = df_periodo.groupby(["subsistema", "lat", "lon", "polo_principal"], as_index=False).agg(
            carga_media=("carga_mwmed", "mean"), ear_atual=("ear_pct", "last"), pld_medio=("pld_rs_mwh", "mean")
        )
        df_mapa["Risco"] = df_mapa["ear_atual"].apply(classificar_risco_hidrologico)
        fig_map = px.scatter_geo(
            df_mapa, lat="lat", lon="lon", size="carga_media", color="Risco",
            color_discrete_map=CORES_RISCO, scope="south america", hover_name="subsistema",
            hover_data={"polo_principal": True, "carga_media": ":,.0f", "ear_atual": ":.1f", "lat": False, "lon": False},
            size_max=32,
        )
        fig_map.update_geos(center=dict(lat=-15.5, lon=-50.0), projection_scale=2.3, showcountries=True, countrycolor="#cbd5e1", showland=True, landcolor="#f1f5f9")
        fig_map.update_layout(height=310, margin=dict(l=0, r=0, t=0, b=0), legend=dict(orientation="h", y=0.01, x=0.01))
        st.plotly_chart(fig_map, use_container_width=True)

with c_mat:
    with st.container(border=True):
        st.markdown(f'<p class="sec-title">⚡ Composição da Geração por Fonte — {sub_sel}</p>', unsafe_allow_html=True)
        st.markdown('<p class="sec-sub">Despacho diário (MWmed) entre fontes limpas e térmicas</p>', unsafe_allow_html=True)
        fig_area = go.Figure()
        for col_f, nome_f, cor_f in [("ger_hidrica", "Hídrica", "#1d4ed8"), ("ger_eolica", "Eólica", "#0ea5e9"), ("ger_solar", "Solar", "#f59e0b"), ("ger_termica", "Térmica", "#dc2626")]:
            fig_area.add_trace(go.Scatter(x=df_view["data"], y=df_view[col_f], name=nome_f, mode="lines", stackgroup="one", line=dict(width=0.5, color=cor_f), fillcolor=cor_f))
            fig_area.update_layout(height=310, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=10, t=15, b=10), legend=dict(orientation="h", y=1.02, x=1, xanchor="right"), yaxis=dict(title="MWmed", gridcolor="#f1f5f9"))
st.plotly_chart(fig_area, use_container_width=True)

#Seção 2: EAR x PLD e Previsão 7 Dias#

st.write("")
c_ear, c_fc = st.columns(2, gap="medium")
with c_ear:
    with st.container(border=True):
        st.markdown('💧 Reservatórios (EAR %) × Custo Spot (PLD)', unsafe_allow_html=True)
        st.markdown('Relação inversa entre armazenagem hídrica e preço da energia', unsafe_allow_html=True)
fig_dual = make_subplots(specs=[[{"secondary_y": True}]])
fig_dual.add_trace(go.Scatter(x=df_view["data"], y=df_view["ear_pct"], name="EAR (%)", mode="lines+markers", line=dict(color="#0284c7", width=2.5)), secondary_y=False)
fig_dual.add_trace(go.Scatter(x=df_view["data"], y=df_view["pld_rs_mwh"], name="PLD (R$/MWh)", mode="lines", line=dict(color="#dc2626", width=2.3, dash="dot")), secondary_y=True)
fig_dual.update_layout(height=280, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=10, t=15, b=10), legend=dict(orientation="h", y=1.02, x=1, xanchor="right"))
fig_dual.update_yaxes(title_text="EAR (%)", secondary_y=False, range=(0, 100), gridcolor="#f1f5f9")
fig_dual.update_yaxes(title_text="PLD (R$/MWh)", secondary_y=True, showgrid=False)
st.plotly_chart(fig_dual, use_container_width=True)
with c_fc:
    with st.container(border=True):
        st.markdown(f'🔮 Projeção de Carga (7 Dias) — {sub_sel}', unsafe_allow_html=True)
        st.markdown('Histórico (14d) + tendência projetada com faixa de confiança', unsafe_allow_html=True)
df_forecast = gerar_previsao_7_dias(df_view)
df_hist = df_view.tail(14).copy()
fig_fc = go.Figure()
fig_fc.add_trace(go.Scatter(x=df_hist["data"], y=df_hist["carga_mwmed"], name="Observado", mode="lines+markers", line=dict(color="#0f172a", width=2.3)))
if not df_forecast.empty:
    fig_fc.add_trace(go.Scatter(x=df_forecast["data"], y=df_forecast["carga_max"], mode="lines", line=dict(width=0), showlegend=False))
    fig_fc.add_trace(go.Scatter(x=df_forecast["data"], y=df_forecast["carga_min"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(37,99,235,0.16)", name="Confiança"))
    fig_fc.add_trace(go.Scatter(x=df_forecast["data"], y=df_forecast["carga_prev"], name="Previsão 7d", mode="lines+markers", line=dict(color="#2563eb", width=2.5, dash="dash")))
    fig_fc.update_layout(height=280, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=10, t=15, b=10), legend=dict(orientation="h", y=1.02, x=1, xanchor="right"), yaxis=dict(title="MWmed", gridcolor="#f1f5f9"))
st.plotly_chart(fig_fc, use_container_width=True)

#Seção 3: Simulador Industrial#

st.write("")
with st.container(border=True):
    st.markdown('🏭 Simulador de Custo e Eficiência Energética Industrial', unsafe_allow_html=True)
s_c1, s_c2, s_c3 = st.columns(3)
consumo_mw = s_c1.slider("Demanda Média da Planta (MWmed)", 1.0, 100.0, 15.0, 0.5)
pct_spot = s_c2.slider("Exposição ao Mercado Spot (%)", 10, 100, 40, 5)
ganho_ef = s_c3.slider("Meta de Eficiência Energética (%)", 0, 25, 8, 1)
mwh_mes = consumo_mw * 730.0
f_spot = pct_spot / 100.0
custo_atual = mwh_mes * (((1.0 - f_spot) * 165.0) + (f_spot * pld_atual))
custo_estresse = mwh_mes * (((1.0 - f_spot) * 165.0) + (f_spot * max(pld_atual * 1.85, 295.0)))
economia_anual = (custo_atual * (ganho_ef / 100.0)) * 12.0
m1, m2, m3 = st.columns(3)
m1.metric("Custo Mensal Atual", f"R$ {custo_atual:,.0f}".replace(",", "."), delta=f"{mwh_mes:,.0f} MWh/mês".replace(",", "."), delta_color="off")
m2.metric("Custo em Escassez Hídrica", f"R$ {custo_estresse:,.0f}".replace(",", "."), delta=f"+R$ {(custo_estresse - custo_atual):,.0f}/mês".replace(",", "."), delta_color="off")
m3.metric(f"Economia Anual ({ganho_ef}% Eficiência)", f"R$ {economia_anual:,.0f}/ano".replace(",", "."), delta="Redução no OPEX", delta_color="off")

#Seção 4: Tabela Consolidada + Download#

st.write("")
with st.container(border=True):
    t_hdr, t_btn = st.columns((3.5, 1.0))
with t_hdr:
    st.markdown(f'📋 Consolidado Operacional por Subsistema ({janela_label})', unsafe_allow_html=True)
df_res = df_periodo.groupby(["subsistema", "polo_principal"], as_index=False).agg(
carga_media=("carga_mwmed", "mean"), ear_atual=("ear_pct", "last"), pld_medio=("pld_rs_mwh", "mean"),
ger_hidrica=("ger_hidrica", "mean"), ger_termica=("ger_termica", "mean"), ger_eolica=("ger_eolica", "mean"), ger_solar=("ger_solar", "mean"),
).sort_values("carga_media", ascending=False)
df_res["Status"] = df_res["ear_atual"].apply(classificar_risco_hidrologico)
df_res.columns = ["Subsistema", "Polos", "Carga Média (MWmed)", "EAR (%)", "PLD Médio (R$/MWh)", "Hídrica", "Térmica", "Eólica", "Solar", "Status"]
with t_btn:
    st.download_button("⬇ Exportar CSV", data=df_res.to_csv(index=False, sep=";").encode("utf-8-sig"), file_name=f"sin_{datetime.now(FUSO_BR).strftime('%Y-%m-%d')}.csv", mime="text/csv", use_container_width=True)
    st.dataframe(df_res, use_container_width=True, hide_index=True)