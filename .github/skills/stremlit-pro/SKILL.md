---
name: streamlit-pro
description: Padrões visuais e arquiteturais para dashboards profissionais em Python e Streamlit.
---

# Regras de Desenvolvimento Streamlit

1. **Tema e Contraste:** Sempre configure `.streamlit/config.toml` com `base = "light"` e aplique CSS com `color-scheme: light !important` para evitar falhas de leitura em dispositivos móveis com Dark Mode.
2. **Fuso Horário:** Utilize `ZoneInfo("America/Sao_Paulo")` em todos os registros de data e hora.
3. **Visualização:** Prefira `plotly.express` e `plotly.graph_objects` com fundo transparente (`rgba(0,0,0,0)`), `px.scatter_map` com `carto-positron` para mapas e containers com `border=True`.
4. **Resiliência:** Toda integração com API ou CSV externo deve usar `@st.cache_data` e possuir contingência (fallback) local para nunca quebrar a interface.
