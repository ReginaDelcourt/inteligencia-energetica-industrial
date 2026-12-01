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
        @import url('https://googleapis.com');
        :root { color-scheme: light !important; }
        html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; background-color: #f8fafc !important; color: #0f172a !important; }
        .block-container { padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1440px; }
        .section-title { font-size: 1.05rem; font-weight: 700; color: #0f172a !important; margin: 0 0 4px 0; }
        .section-subtitle { font-size: 0.8rem; color: #475569 !important; margin: 0 0 12px 0; }
        .sidebar-title { font-size: 1.05rem; font-weight: 700; color: #0f172a !important; margin: 0 0 12px 0; }
        div[data-testid="stMetric"] { background-color: #ffffff !important; border: 1px solid #cbd5e1 !important; border-radius: 14px; padding: 16px 18px; }
        div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] p { font-size: 0.76rem !important; font-weight: 700 !important; text-transform: uppercase; color: #475569 !important; }
        div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] div { font-size: 1.75rem !important; font-weight: 800 !important; color: #0f172a !important; }
        div[data-testid="stMetricDelta"], div[data-testid="stMetricDelta"] div { color: #334155 !important; }
        div[data-testid="stVerticalBlockBorderWrapper"] { background-color: #ffffff !important; border-radius: 14px !important; border: 1px solid #cbd5e1 !important; padding: 10px; }
        div[data-testid="stRadio"] > div[role="radiogroup"] { background-color: #ffffff; padding: 8px 12px; border-radius: 12px; border: 1px solid #cbd5e1; gap: 12px; }
        div[data-testid="stRadio"] label p { font-weight: 600 !important; color: #0f172a !important; }
        section[data-testid="stSidebar"] { background-color: #ffffff !important; border-right: 1px solid #e2e8f0; }
        section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] span { color: #0f172a !important; }
        .stButton > button { background-color: #ffffff !important; color: #0f172a !important; border-radius: 10px; font-weight: 600; border: 1px solid #cbd5e1 !important; }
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


def render_operacao(df_periodo: pd.DataFrame, df_view: pd.DataFrame, sub_sel: str):
    col_mapa, col_matriz = st.columns((1.0, 1.15), gap="medium")
    with col_mapa:
        with st.container(border=True):
            st.markdown('<h3 class="section-title">🗺️ Mapa Georreferenciado dos Subsistemas (SIN)</h3>', unsafe_allow_html=True)
            st.markdown('<p class="section-subtitle">Tamanho proporcional à carga média • Cor indica risco hidrológico (EAR)</p>', unsafe_allow_html=True)
            df_mapa = df_periodo.groupby(["subsistema", "lat", "lon", "polo_principal"], as_index=False).agg(
                carga_media=("carga_mwmed", "mean"), ear_atual=("ear_pct", "last"), pld_medio=("pld_rs_mwh", "mean")
            )
            df_mapa["Risco Hidrológico"] = df_mapa["ear_atual"].apply(classificar_risco_hidrologico)
            fig_map = px.scatter_map(
                df_mapa, lat="lat", lon="lon", size="carga_media", color="Risco Hidrológico",
                color_discrete_map=CORES_RISCO, category_orders={"Risco Hidrológico": ["Crítico", "Atenção", "Confortável"]},
                size_max=34, zoom=3.1, center={"lat": -15.5, "lon": -49.5}, hover_name="subsistema",
                hover_data={"polo_principal": True, "carga_media": ":,.0f", "ear_atual": ":.1f", "pld_medio": ":.2f", "lat": False, "lon": False},
            )
            fig_map.update_layout(map_style="carto-positron", height=340, margin=dict(l=0, r=0, t=0, b=0), legend=dict(orientation="h", y=0.02, x=0.02, bgcolor="rgba(255,255,255,0.92)"))
            st.plotly_chart(fig_map, use_container_width=True)

    with col_matriz:
        with st.container(border=True):
            st.markdown(f'<h3 class="section-title">⚡ Composição Diária da Geração por Fonte — {sub_sel}</h3>', unsafe_allow_html=True)
            st.markdown('<p class="section-subtitle">Despacho diário (MWmed) entre fontes renováveis e geração térmica</p>', unsafe_allow_html=True)
            fig_area = go.Figure()
            for col_f, nome_f, cor_f in [("ger_hidrica", "Hídrica", "#1d4ed8"), ("ger_eolica", "Eólica", "#0ea5e9"), ("ger_solar", "Solar", "#f59e0b"), ("ger_termica", "Térmica", "#dc2626")]:
                fig_area.add_trace(go.Scatter(x=df_view["data"], y=df_view[col_f], name=nome_f, mode="lines", stackgroup="one", line=dict(width=0.5, color=cor_f), fillcolor=cor_f))
            fig_area.update_layout(height=340, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=10, t=20, b=10), legend=dict(orientation="h", y=1.02, x=1, xanchor="right"), yaxis=dict(title="MWmed", gridcolor="#f1f5f9"), hovermode="x unified")
            st.plotly_chart(fig_area, use_container_width=True)

    col_dual, col_carga = st.columns((1.0, 1.0), gap="medium")
    with col_dual:
        with st.container(border=True):
            st.markdown('<h3 class="section-title">💧 Reservatórios (EAR %) × Custo da Energia (PLD)</h3>', unsafe_allow_html=True)
            fig_dual = make_subplots(specs=[[{"secondary_y": True}]])
            fig_dual.add_trace(go.Scatter(x=df_view["data"], y=df_view["ear_pct"], name="EAR (%)", mode="lines+markers", line=dict(color="#0284c7", width=2.6)), secondary_y=False)
            fig_dual.add_trace(go.Scatter(x=df_view["data"], y=df_view["pld_rs_mwh"], name="PLD (R$/MWh)", mode="lines", line=dict(color="#dc2626", width=2.4, dash="dot")), secondary_y=True)
            fig_dual.update_layout(height=280, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=10, t=20, b=10), legend=dict(orientation="h", y=1.02, x=1, xanchor="right"), hovermode="x unified")
            fig_dual.update_yaxes(title_text="EAR (%)", secondary_y=False, range=(0, 100), gridcolor="#f1f5f9")
            fig_dual.update_yaxes(title_text="PLD (R$/MWh)", secondary_y=True, showgrid=False)
            st.plotly_chart(fig_dual, use_container_width=True)

    with col_carga:
        with st.container(border=True):
            st.markdown(f'<h3 class="section-title">📈 Curva de Carga Elétrica Diária — {sub_sel}</h3>', unsafe_allow_html=True)
            fig_carga = px.bar(df_view, x="data", y="carga_mwmed", color="risco_hidrologico", color_discrete_map=CORES_RISCO)
            fig_carga.update_layout(height=280, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=10, t=20, b=10), yaxis=dict(gridcolor="#f1f5f9"))
            st.plotly_chart(fig_carga, use_container_width=True)

def render_previsao(df_view: pd.DataFrame, sub_sel: str):
    df_forecast = gerar_previsao_7_dias(df_view)
    df_hist = df_view.tail(14).copy()
    col_f1, col_f2 = st.columns(2, gap="medium")

    with col_f1:
        with st.container(border=True):
            st.markdown(f'<h3 class="section-title">🔮 Projeção de Carga Elétrica (7 Dias) — {sub_sel}</h3>', unsafe_allow_html=True)
            fig_fc = go.Figure()
            fig_fc.add_trace(go.Scatter(x=df_hist["data"], y=df_hist["carga_mwmed"], name="Observado (MWmed)", mode="lines+markers", line=dict(color="#0f172a", width=2.5)))
            if not df_forecast.empty:
                fig_fc.add_trace(go.Scatter(x=df_forecast["data"], y=df_forecast["carga_max"], mode="lines", line=dict(width=0), showlegend=False))
                fig_fc.add_trace(go.Scatter(x=df_forecast["data"], y=df_forecast["carga_min"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(37, 99, 235, 0.16)", name="Intervalo Confiança"))
                fig_fc.add_trace(go.Scatter(x=df_forecast["data"], y=df_forecast["carga_prev"], name="Previsão 7d", mode="lines+markers", line=dict(color="#2563eb", width=2.8, dash="dash")))
            fig_fc.update_layout(height=320, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=10, t=20, b=10), legend=dict(orientation="h", y=1.02, x=1, xanchor="right"), yaxis=dict(title="MWmed", gridcolor="#f1f5f9"))
            st.plotly_chart(fig_fc, use_container_width=True)

    with col_f2:
        with st.container(border=True):
            st.markdown(f'<h3 class="section-title">💹 Projeção de Custo Spot / PLD (7 Dias) — {sub_sel}</h3>', unsafe_allow_html=True)
            fig_pld = go.Figure()
            fig_pld.add_trace(go.Scatter(x=df_hist["data"], y=df_hist["pld_rs_mwh"], name="PLD Observado", mode="lines+markers", line=dict(color="#0f172a", width=2.5)))
            if not df_forecast.empty:
                fig_pld.add_trace(go.Scatter(x=df_forecast["data"], y=df_forecast["pld_max"], mode="lines", line=dict(width=0), showlegend=False))
                fig_pld.add_trace(go.Scatter(x=df_forecast["data"], y=df_forecast["pld_min"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(220, 38, 38, 0.14)", name="Volatilidade"))
                fig_pld.add_trace(go.Scatter(x=df_forecast["data"], y=df_forecast["pld_prev"], name="PLD Projetado 7d", mode="lines+markers", line=dict(color="#dc2626", width=2.8, dash="dash")))
            fig_pld.update_layout(height=320, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=10, t=20, b=10), legend=dict(orientation="h", y=1.02, x=1, xanchor="right"), yaxis=dict(title="R$/MWh", gridcolor="#f1f5f9"))
            st.plotly_chart(fig_pld, use_container_width=True)

    if not df_forecast.empty:
        with st.container(border=True):
            st.markdown('<h3 class="section-title">📅 Tabela Detalhada de Previsão (7 Dias)</h3>', unsafe_allow_html=True)
            df_fc_tab = df_forecast.copy()
            df_fc_tab.columns = ["Data", "Carga Prev. (MWmed)", "Carga Mín.", "Carga Máx.", "PLD Prev. (R$/MWh)", "PLD Mín.", "PLD Máx."]
            st.dataframe(df_fc_tab, use_container_width=True, hide_index=True)


def render_simulador(pld_atual: float):
    with st.container(border=True):
        st.markdown('<h3 class="section-title">🏭 Simulador de Exposição Tarifária e Eficiência Industrial</h3>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        consumo_mw = c1.slider("Demanda Média (MWmed)", 1.0, 100.0, 15.0, 0.5)
        pct_spot = c2.slider("Exposição ao Mercado Spot (%)", 10, 100, 40, 5)
        ganho_ef = c3.slider("Meta de Eficiência Energética (%)", 0, 25, 8, 1)

        mwh_mes = consumo_mw * 730.0
        f_spot = pct_spot / 100.0
        custo_atual = mwh_mes * (((1.0 - f_spot) * 165.0) + (f_spot * pld_atual))
        custo_estresse = mwh_mes * (((1.0 - f_spot) * 165.0) + (f_spot * max(pld_atual * 1.85, 295.0)))
        economia_anual = (custo_atual * (ganho_ef / 100.0)) * 12.0

        s1, s2, s3 = st.columns(3)
        s1.metric("Custo Mensal Atual", f"R$ {custo_atual:,.0f}".replace(",", "."), delta=f"{mwh_mes:,.0f} MWh/mês".replace(",", "."), delta_color="off")
        s2.metric("Custo em Escassez Hídrica", f"R$ {custo_estresse:,.0f}".replace(",", "."), delta=f"+R$ {(custo_estresse - custo_atual):,.0f}/mês".replace(",", "."), delta_color="off")
        s3.metric(f"Economia Anual ({ganho_ef}% Eficiência)", f"R$ {economia_anual:,.0f}/ano".replace(",", "."), delta="Redução no OPEX", delta_color="off")

        df_cen = pd.DataFrame({"Cenário": ["1. Com Eficiência", "2. Cenário Base", "3. Estresse Hídrico"], "Custo_RS": [custo_atual * (1.0 - ganho_ef / 100.0), custo_atual, custo_estresse]})
        fig_sim = px.bar(df_cen, x="Cenário", y="Custo_RS", text_auto=".3s", color="Cenário", color_discrete_sequence=["#16a34a", "#1d4ed8", "#dc2626"])
        fig_sim.update_layout(height=280, showlegend=False, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_sim, use_container_width=True)


def render_consolidado(df_periodo: pd.DataFrame, janela_label: str):
    with st.container(border=True):
        col_hdr, col_dl = st.columns((3.5, 1.0))
        with col_hdr:
            st.markdown('<h3 class="section-title">📋 Consolidado Operacional por Subsistema (SIN)</h3>', unsafe_allow_html=True)
            st.markdown(f'<p class="section-subtitle">Janela: {janela_label}</p>', unsafe_allow_html=True)
        df_res = df_periodo.groupby(["subsistema", "polo_principal"], as_index=False).agg(
            carga_media=("carga_mwmed", "mean"), ear_atual=("ear_pct", "last"), pld_medio=("pld_rs_mwh", "mean"),
            ger_hidrica=("ger_hidrica", "mean"), ger_termica=("ger_termica", "mean"), ger_eolica=("ger_eolica", "mean"), ger_solar=("ger_solar", "mean"),
        ).sort_values("carga_media", ascending=False)
        df_res["Status"] = df_res["ear_atual"].apply(classificar_risco_hidrologico)
        df_res.columns = ["Subsistema", "Polos", "Carga Média (MWmed)", "EAR (%)", "PLD Médio (R$/MWh)", "Hídrica", "Térmica", "Eólica", "Solar", "Status"]
        with col_dl:
            st.download_button("⬇ Exportar CSV", data=df_res.to_csv(index=False, sep=";").encode("utf-8-sig"), file_name=f"sin_{datetime.now(FUSO_BR).strftime('%Y-%m-%d')}.csv", mime="text/csv", use_container_width=True)
        st.dataframe(df_res, use_container_width=True, hide_index=True)


df_bruto, status_fonte, online = obter_base_sin()
df_all = df_bruto.copy()

st.markdown(
    f'<div style="background: linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #0369a1 100%); padding: 24px 28px; border-radius: 16px; color: #ffffff; margin-bottom: 20px;">'
    f'<div style="display: inline-block; background: rgba(56, 189, 248, 0.22); color: #e0f2fe; border: 1px solid rgba(125, 211, 252, 0.45); font-size: 0.74rem; font-weight: 700; padding: 4px 12px; border-radius: 999px; margin-bottom: 8px;">● {status_fonte}</div>'
    f'<h1 style="font-size: 1.6rem; font-weight: 800; color: #ffffff; margin: 0;">⚡ Inteligência Operacional e Custo Energético Industrial — SIN</h1>'
    f'<p style="font-size: 0.9rem; color: #e2e8f0; margin-top: 6px; margin-bottom: 0;">Monitoramento de carga elétrica, reservatórios (EAR), previsão de 7 dias e impacto do PLD na operação industrial.</p></div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown('<p class="sidebar-title">🎛️ Parâmetros do Sistema</p>', unsafe_allow_html=True)
    if st.button("↻ Sincronizar Dados ONS", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.divider()
    sub_sel = st.selectbox("Subsistema Elétrico", ["Sudeste/Centro-Oeste", "Sul", "Nordeste", "Norte", "Todos (SIN Consolidado)"], index=0)
    janela_map = {"Últimos 7 dias": 7, "Últimos 30 dias": 30, "Últimos 90 dias": 90}
    janela_label = st.selectbox("Janela de Análise", list(janela_map.keys()), index=1)
    dias_sel = janela_map[janela_label]
    st.divider()
    st.markdown('<p class="sidebar-title">📂 Importar CSV Oficial (ONS/CCEE)</p>', unsafe_allow_html=True)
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
                st.success("✅ Dados do CSV integrados!")
        except Exception as err:
            st.error(f"Erro ao ler CSV: {err}")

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
    ultima_linha = df_view.tail(1).squeeze()
    primeira_linha = df_view.head(1).squeeze()
    carga_media = float(df_view["carga_mwmed"].mean())
    var_carga_pct = ((float(ultima_linha["carga_mwmed"]) / max(float(primeira_linha["carga_mwmed"]), 1.0)) - 1.0) * 100.0
    ear_atual = float(ultima_linha["ear_pct"])
    risco_atual = str(ultima_linha["risco_hidrologico"])
    total_gerado = float(df_view["ger_hidrica"].sum() + df_view["ger_termica"].sum() + df_view["ger_eolica"].sum() + df_view["ger_solar"].sum())
    total_renovavel = float(df_view["ger_hidrica"].sum() + df_view["ger_eolica"].sum() + df_view["ger_solar"].sum())
    pct_renovavel = (total_renovavel / max(total_gerado, 1.0)) * 100.0
    pld_medio = float(df_view["pld_rs_mwh"].mean())
    pld_atual = float(ultima_linha["pld_rs_mwh"])
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Carga Média no Período", f"{carga_media:,.0f} MWmed".replace(",", "."), delta=f"{var_carga_pct:+.1f}% na ponta", delta_color="off")
    k2.metric("Reservatórios (EAR Atual)", f"{ear_atual:.1f}%", delta=f"Status: {risco_atual}", delta_color="off")
    k3.metric("Participação Renovável", f"{pct_renovavel:.1f}%", delta="Hídrica + Eólica + Solar", delta_color="off")
    k4.metric("PLD Médio (Custo Spot)", f"R$ {pld_medio:,.2f}/MWh".replace(",", "X").replace(".", ",").replace("X", "."), delta=f"Atual: R$ {pld_atual:.2f}/MWh", delta_color="off")
    insights = gerar_diagnostico_inteligente(sub_sel, ear_atual, pct_renovavel, pld_atual, pld_medio, var_carga_pct)
    st.write("")
    with st.container(border=True):
        st.markdown(f'🧠 Diagnóstico Operacional Automático — {sub_sel}', unsafe_allow_html=True)
    cols_ins = st.columns(len(insights))
    for col_box, (icone, titulo_ins, texto_ins) in zip(cols_ins, insights):
        with col_box:
            st.markdown(
        f''
        f'{icone} {titulo_ins}'
        f'{texto_ins}',
        unsafe_allow_html=True,
        )
        st.write("")
        secao_ativa = st.radio(
        "Selecione a visão analítica:",
        options=["📊 Operação & Mapa do SIN", "🔮 Previsão 7 Dias (Forecast)", "🏭 Simulador de Custo Industrial", "📋 Consolidado Regional & CSV"],
        horizontal=True,
        label_visibility="collapsed",
    )
    st.write("")
    if secao_ativa == "📊 Operação & Mapa do SIN":
        render_operacao(df_periodo, df_view, sub_sel)
    elif secao_ativa == "🔮 Previsão 7 Dias (Forecast)":
        render_previsao(df_view, sub_sel)
    elif secao_ativa == "🏭 Simulador de Custo Industrial":
        render_simulador(pld_atual)
    elif secao_ativa == "📋 Consolidado Regional & CSV":
        render_consolidado(df_periodo, janela_label)