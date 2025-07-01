import pandas as pd
import streamlit as st
from sqlalchemy import create_engine
from datetime import datetime, timedelta
import plotly.express as px

# Configurações iniciais da página Streamlit
st.set_page_config(page_title="Análise CT-e Duplicados", layout="wide")

# Título principal da aplicação
st.title("🚛 Análise de Notas Duplicadas por CT-e")
st.markdown("---") # Linha divisória

# --- Função para adicionar emojis ao campo CANCELADO ---
def agrupar_cancelado_com_emoji(valores):
    partes = set(valores)
    if partes == {'Sim'}:
        return '🟢 Sim'
    elif partes == {'Não'}:
        return '🔴 Não'
    else:
        return '🟠 Parcialmente'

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

# Função origem mantida igual
# ...

# Em df_cte agrupamento: mantenha como está
# Em resultado:
        resultado = (
            df_cte.groupby(['CNPJ_REMETENTE', 'NOTAS_KEY'])
            .agg({
                'NUM_CONHECIMENTO': lambda x: ', '.join(sorted(set(x))),
                'NOTA_FISCAL': lambda x: ', '.join(sorted(set([n for sublist in x for n in sublist]))),
                'DATA_EMISSAO': lambda x: ', '.join(sorted(set(x))),
                'ORIGEM': lambda x: ', '.join(sorted(set(x))),
                'FATURADO': lambda x: ', '.join(sorted(set(x))),
                'CANCELADO': agrupar_cancelado_com_emoji,
                'OBSERVACAO': lambda x: ', '.join(sorted(set(x))),
                'OBS_CANCELAMENTO': lambda x: ', '.join(sorted(set(x))),
                'CHAVE_ACESSO_NFE': lambda x: ', '.join(sorted(set(x)))
            })
            .reset_index()
            .rename(columns={
                'NUM_CONHECIMENTO': 'CTES',
                'NOTA_FISCAL': 'NOTAS',
                'ORIGEM': 'ORIGEM'
            })
        )

# Em advanced_validation_grouped:
        advanced_validation_grouped = df_advanced_unique_ctes.groupby('NOTA_FISCAL').agg(
            CNPJ_REMETENTE=('CNPJ_REMETENTE', lambda x: ', '.join(sorted(set(x)))),
            REMETENTE=('REMETENTE', lambda x: ', '.join(sorted(set(x)))),
            CTES=('NUM_CONHECIMENTO', lambda x: ', '.join(sorted(set(x)))),
            DATA_EMISSAO=('DATA_EMISSAO', lambda x: ', '.join(sorted(set(x)))),
            ORIGEM=('ORIGEM', lambda x: ', '.join(sorted(set(x)))),
            FATURADO=('FATURADO', lambda x: ', '.join(sorted(set(x)))),
            CANCELADO=('CANCELADO', agrupar_cancelado_com_emoji),
            OBSERVACAO=('OBSERVACAO', lambda x: ', '.join(sorted(set(x)))),
            OBS_CANCELAMENTO=('OBS_CANCELAMENTO', lambda x: ', '.join(sorted(set(x)))),
            CHAVE_ACESSO_NFE=('CHAVE_ACESSO_NFE', lambda x: ', '.join(sorted(set(x)))),
            QTD_CTES=('NUM_CONHECIMENTO', 'nunique')
        ).reset_index()
