import pandas as pd
import streamlit as st
from sqlalchemy import create_engine
from datetime import datetime, timedelta
import plotly.express as px

# Configurações iniciais da página Streamlit
st.set_page_config(page_title="Análise CT-e Duplicados", layout="wide")

# Título principal da aplicação
st.title("🚛 Análise de Notas Duplicadas por CT-e")
st.markdown("---")

# --- Função para adicionar emojis ao campo CANCELADO ---
def agrupar_cancelado_com_emoji(valores):
    partes = set(valores)
    if partes == {'Sim'}:
        return '🟢 Sim'
    elif partes == {'Não'}:
        return '🔴 Não'
    else:
        return '🔶 Parcialmente'

# --- Seção de Filtros de Data na Barra Lateral ---
st.sidebar.header("🗓️ Filtros de Data")
data_selecionada = st.sidebar.date_input(
    "Selecione o intervalo de datas",
    [datetime.now() - timedelta(days=30), datetime.now()],
    format="DD/MM/YYYY"
)

if isinstance(data_selecionada, tuple) and len(data_selecionada) == 2:
    data_inicio, data_fim = data_selecionada
else:
    data_inicio = data_fim = data_selecionada

# --- Função para Carregar Dados do Banco de Dados ---
def carregar_dados(data_inicio_str, data_fim_str):
    try:
        db_user = st.secrets["DB_USER"]
        db_password = st.secrets["DB_PASSWORD"]
        db_host = st.secrets["DB_HOST"]
        db_port = st.secrets["DB_PORT"]
        db_name = st.secrets["DB_NAME"]

        engine_url = f"postgresql+psycopg2://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        engine = create_engine(engine_url)

        query = f"""
        SELECT
            c."DATA_EMISSAO",
            c."SERIE",
            c."DOCUMENTO_ID",
            c."CONHECIMENTO_ID",
            c."NUM_CONHECIMENTO",
            cnf."NUMERO" AS "NOTA_FISCAL",
            cnf."CHAVE_ACESSO_NFE",
            c."REM_CNPJ_CPF" AS "CNPJ_REMETENTE",
            c."REM_RAZAO_SOCIAL" AS "REMETENTE",
            c."DEST_CNPJ_CPF",
            c."DEST_RAZAO_SOCIAL" AS "DESTINATARIO",
            c."FATURADO",
            c."CANCELADO",
            c."OBSERVACAO",
            c."OBS_CANCELAMENTO",
            ct."DESCRICAO" AS "TIPO_CONHECIMENTO"
        FROM fiscal."conhecimento" c
        INNER JOIN fiscal."conhecimento_nota_fiscal" cnf ON c."CONHECIMENTO_ID" = cnf."CONHECIMENTO_ID"
        INNER JOIN fiscal."conhecimento_tipo" ct ON c."CONHECIMENTO_TIPO_ID" = ct."CONHECIMENTO_TIPO_ID"
        WHERE c."DATA_EMISSAO" BETWEEN '{data_inicio_str}' AND '{data_fim_str}'
          AND ct."CONHECIMENTO_TIPO_ID" = 1
        """
        return pd.read_sql(query, engine)
    except Exception as e:
        st.error(f"Erro ao conectar ou carregar dados do banco de dados: {e}")
        st.stop()

# --- Botão para Carregar os Dados ---
if st.sidebar.button("🚀 Carregar Dados"):
    try:
        data_inicio_str = data_inicio.strftime('%Y-%m-%d')
        data_fim_str = data_fim.strftime('%Y-%m-%d')

        with st.spinner("🔄 Carregando dados..."):
            df = carregar_dados(data_inicio_str, data_fim_str)

        if df is not None:
            df['NOTA_FISCAL'] = df['NOTA_FISCAL'].astype(str).str.zfill(9)
            df['CNPJ_REMETENTE'] = df['CNPJ_REMETENTE'].astype(str).str.zfill(14)
            df['SERIE'] = df['SERIE'].astype(str).str.zfill(3)
            df['ORIGEM'] = df['SERIE'].apply(lambda s: {'001': 'KMM', '003': 'SSW', '030': 'MULTI'}.get(s, 'DESCONHECIDO')).str.upper()
            df['NUM_CONHECIMENTO'] = df['NUM_CONHECIMENTO'].astype(str)
            df['DATA_EMISSAO'] = pd.to_datetime(df['DATA_EMISSAO']).dt.strftime('%d/%m/%Y')

            df['FATURADO'] = df['FATURADO'].apply(lambda x: 'Sim' if x else 'Não')
            df['CANCELADO'] = df['CANCELADO'].apply(lambda x: 'Sim' if pd.notnull(x) else 'Não')
            df['OBSERVACAO'] = df['OBSERVACAO'].fillna('')
            df['OBS_CANCELAMENTO'] = df['OBS_CANCELAMENTO'].fillna('')
            df['CHAVE_ACESSO_NFE'] = df['CHAVE_ACESSO_NFE'].fillna('')

            st.session_state['df'] = df
            st.sidebar.success("✅ Dados carregados com sucesso!")
    except Exception as e:
        st.sidebar.error(f"❌ Erro na execução: {e}")
