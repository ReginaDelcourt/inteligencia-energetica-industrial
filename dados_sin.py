import io
import math
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import pandas as pd
import requests

FUSO_BR = ZoneInfo("America/Sao_Paulo")

REGIOES_INFO = {
    "Sudeste": {
        "sigla": "SE", "lat": -21.80, "lon": -44.20, "polo_principal": "RJ / SP / MG / ES",
        "carga_base": 35800.0, "ear_base": 62.4, "pld_base": 118.50,
        "mix": {"Hidrica": 0.63, "Termica": 0.17, "Eolica": 0.04, "Solar": 0.16},
    },
    "Centro-Oeste": {
        "sigla": "CO", "lat": -15.60, "lon": -52.50, "polo_principal": "GO / MT / MS / DF",
        "carga_base": 6400.0, "ear_base": 64.1, "pld_base": 117.80,
        "mix": {"Hidrica": 0.68, "Termica": 0.11, "Eolica": 0.02, "Solar": 0.19},
    },
    "Sul": {
        "sigla": "S", "lat": -27.50, "lon": -51.20, "polo_principal": "PR / SC / RS",
        "carga_base": 13200.0, "ear_base": 71.8, "pld_base": 112.40,
        "mix": {"Hidrica": 0.68, "Termica": 0.12, "Eolica": 0.11, "Solar": 0.09},
    },
    "Nordeste": {
        "sigla": "NE", "lat": -9.40, "lon": -40.50, "polo_principal": "BA / PE / CE / RN",
        "carga_base": 12800.0, "ear_base": 58.2, "pld_base": 96.80,
        "mix": {"Hidrica": 0.22, "Termica": 0.06, "Eolica": 0.52, "Solar": 0.20},
    },
    "Norte": {
        "sigla": "N", "lat": -4.20, "lon": -53.80, "polo_principal": "PA / AM / TO",
        "carga_base": 7400.0, "ear_base": 66.5, "pld_base": 104.20,
        "mix": {"Hidrica": 0.78, "Termica": 0.14, "Eolica": 0.03, "Solar": 0.05},
    },
}

MAPA_NOMES_SUBSISTEMA = {
    "SE": "Sudeste", "SUDESTE": "Sudeste", "SUDESTE/CENTRO-OESTE": "Sudeste",
    "CO": "Centro-Oeste", "CENTRO-OESTE": "Centro-Oeste",
    "S": "Sul", "SUL": "Sul", "NE": "Nordeste", "NORDESTE": "Nordeste",
    "N": "Norte", "NORTE": "Norte",
}


def classificar_risco_hidrologico(ear_pct: float) -> str:
    if ear_pct < 40.0:
        return "Crítico"
    if ear_pct < 60.0:
        return "Atenção"
    return "Confortável"


def gerar_serie_historica_base(dias: int = 90) -> pd.DataFrame:
    agora = datetime.now(FUSO_BR).replace(hour=0, minute=0, second=0, microsecond=0)
    registros = []
    for idx_reg, (reg, cfg) in enumerate(REGIOES_INFO.items()):
        for i in range(dias):
            dt = agora - timedelta(days=(dias - 1 - i))
            fator_fds = 0.89 if dt.weekday() >= 5 else 1.03
            onda = math.sin((i + idx_reg * 2) / 8.0) * 0.045
            tend_ear = math.cos((i + idx_reg) / 14.0) * 4.8

            carga = round(cfg["carga_base"] * fator_fds * (1.0 + onda), 1)
            ear = round(min(96.0, max(28.0, cfg["ear_base"] + tend_ear)), 1)
            pld = round(cfg["pld_base"] * max(0.75, (65.0 / max(ear, 30.0)) ** 1.35) * (1.0 + math.sin(i / 5.0) * 0.06), 2)

            f_term = min(0.32, max(0.04, cfg["mix"]["Termica"] * (62.0 / max(ear, 30.0))))
            rest = 1.0 - f_term
            s_ren = cfg["mix"]["Hidrica"] + cfg["mix"]["Eolica"] + cfg["mix"]["Solar"]

            ger_termica = round(carga * f_term, 1)
            ger_hidrica = round(carga * rest * (cfg["mix"]["Hidrica"] / s_ren), 1)
            ger_eolica = round(carga * rest * (cfg["mix"]["Eolica"] / s_ren), 1)
            ger_solar = round(max(0.0, carga - ger_termica - ger_hidrica - ger_eolica), 1)

            registros.append({
                "data": dt.date(), "subsistema": reg, "lat": cfg["lat"], "lon": cfg["lon"],
                "polo_principal": cfg["polo_principal"], "carga_mwmed": carga, "ear_pct": ear,
                "pld_rs_mwh": pld, "ger_hidrica": ger_hidrica, "ger_termica": ger_termica,
                "ger_eolica": ger_eolica, "ger_solar": ger_solar,
                "risco_hidrologico": classificar_risco_hidrologico(ear),
            })
    return pd.DataFrame(registros)


def carregar_dados_ons_ou_fallback(dias: int = 90):
    agora_br = datetime.now(FUSO_BR)
    df_base = gerar_serie_historica_base(dias=dias)
    url = f"https://amazonaws.com_{agora_br.year}.csv"
    try:
        r = requests.get(url, headers={"User-Agent": "MonitorSIN/1.0"}, timeout=(2, 3))
        if r.status_code == 200 and len(r.text) > 200:
            df_c = pd.read_csv(io.StringIO(r.text), sep=";")
            df_c.columns = [c.strip().lower() for c in df_c.columns]
            c_dt = next((c for c in df_c.columns if "din_instante" in c or "data" in c), None)
            c_sub = next((c for c in df_c.columns if "nom_subsistema" in c or "id_subsistema" in c), None)
            c_val = next((c for c in df_c.columns if "val_cargaenergiamwmed" in c or "carga" in c), None)
            if c_dt and c_sub and c_val:
                df_c["data"] = pd.to_datetime(df_c[c_dt], errors="coerce").dt.date
                df_c["subsistema"] = df_c[c_sub].astype(str).str.strip().str.upper().map(MAPA_NOMES_SUBSISTEMA)
                df_c["carga_real"] = pd.to_numeric(df_c[c_val].astype(str).str.replace(",", "."), errors="coerce")
                df_c = df_c.dropna(subset=["data", "subsistema", "carga_real"])
                if not df_c.empty:
                    df_m = pd.merge(df_base, df_c[["data", "subsistema", "carga_real"]].drop_duplicates(["data", "subsistema"]), on=["data", "subsistema"], how="left")
                    mask = df_m["carga_real"].notna()
                    if mask.any():
                        fator = df_m.loc[mask, "carga_real"] / df_m.loc[mask, "carga_mwmed"].replace(0, 1)
                        df_m.loc[mask, "carga_mwmed"] = df_m.loc[mask, "carga_real"].round(1)
                        for g in ["ger_hidrica", "ger_termica", "ger_eolica", "ger_solar"]:
                            df_m.loc[mask, g] = (df_m.loc[mask, g] * fator).round(1)
                        return df_m.drop(columns=["carga_real"]), f"Dados Abertos ONS • {agora_br.strftime('%d/%m %H:%M')} (Brasília)", True
    except Exception:
        pass
    return df_base, f"Base Operacional SIN • {agora_br.strftime('%d/%m %H:%M')} (Brasília)", False


def gerar_previsao_7_dias(df_serie: pd.DataFrame) -> pd.DataFrame:
    df_ord = df_serie.sort_values("data").tail(14).reset_index(drop=True)
    if len(df_ord) < 3:
        return pd.DataFrame()
    n = len(df_ord)
    x_vals = list(range(n))
    x_mean = sum(x_vals) / n

    def reg_lin(y_s):
        y_v = [float(v) for v in y_s]
        y_m = sum(y_v) / n
        slp = sum((x - x_mean) * (y - y_m) for x, y in zip(x_vals, y_v)) / (sum((x - x_mean) ** 2 for x in x_vals) or 1.0)
        inter = y_m - slp * x_mean
        std = math.sqrt(sum((y - (inter + slp * x)) ** 2 for x, y in zip(x_vals, y_v)) / max(1, n - 2))
        return inter, slp, std

    ic, sc, stdc = reg_lin(df_ord["carga_mwmed"])
    ip, sp, stdp = reg_lin(df_ord["pld_rs_mwh"])
    ult_dt = pd.to_datetime(df_ord["data"].tail(1).squeeze()).date()
    rows = []
    for step in range(1, 8):
        dt_f = ult_dt + timedelta(days=step)
        f_fds = 0.91 if dt_f.weekday() >= 5 else 1.02
        c_p = max(1000.0, (ic + sc * (n - 1 + step)) * f_fds)
        m_c = max(c_p * 0.025, stdc * (1.0 + step * 0.12))
        p_p = max(61.07, ip + sp * (n - 1 + step))
        m_p = max(p_p * 0.04, stdp * (1.0 + step * 0.15))
        rows.append({
            "data": dt_f, "carga_prev": round(c_p, 1), "carga_min": round(max(0.0, c_p - m_c), 1),
            "carga_max": round(c_p + m_c, 1), "pld_prev": round(p_p, 2),
            "pld_min": round(max(61.07, p_p - m_p), 2), "pld_max": round(p_p + m_p, 2),
        })
    return pd.DataFrame(rows)


def gerar_diagnostico_inteligente(regiao: str, ear: float, ren: float, pld: float, pld_m: float, var_c: float) -> list:
    ins = []
    if ear < 40.0:
        ins.append(("🔴", "Risco Hidrológico Crítico", f"Reservatórios na região {regiao} em {ear:.1f}%, exigindo despacho térmico elevado. Recomenda-se travar contratos no ACL."))
    elif ear < 60.0:
        ins.append(("🟠", "Atenção Hidrológica Moderada", f"Armazenamento ({ear:.1f}%) na faixa de cautela. Monitore gatilhos semanais de PLD para contratos expostos ao spot."))
    else:
        ins.append(("🟢", "Segurança Hídrica Confortável", f"Reservatórios em {ear:.1f}% garantem folga hídrica e menor necessidade de despacho térmico complementar."))

    if pld > pld_m * 1.08:
        ins.append(("📈", "Pressão de Alta no PLD", f"PLD atual (R$ {pld:.2f}/MWh) está {((pld / max(pld_m, 1)) - 1) * 100:.1f}% acima da média. Avalie modulação de carga na ponta."))
    else:
        ins.append(("💡", "Janela Operacional Favorável", f"PLD atual (R$ {pld:.2f}/MWh) opera alinhado ou abaixo da média recente, favorecendo processos eletrointensivos."))

    if ren >= 82.0:
        ins.append(("🌱", "Alta Penetração Renovável", f"{ren:.1f}% da geração veio de fontes limpas — indicador estratégico para relatórios ESG e certificação I-REC."))
    else:
        ins.append(("⚡", "Dinâmica de Demanda Regional", f"Variação de {var_c:+.1f}% na carga elétrica na ponta do período analisado na região {regiao}."))
    return ins
