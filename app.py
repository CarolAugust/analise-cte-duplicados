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

# --- Seção de Filtros de Data na Barra Lateral ---
st.sidebar.header("🗓️ Filtros de Data")
data_selecionada = st.sidebar.date_input(
    "Selecione o intervalo de datas",
    # Define o intervalo padrão: últimos 30 dias até a data atual
    [datetime.now() - timedelta(days=30), datetime.now()],
    format="DD/MM/YYYY" # Formato de exibição da data
)

# Garante que data_inicio e data_fim sejam definidos corretamente,
# seja um intervalo ou uma única data.
if isinstance(data_selecionada, tuple) and len(data_selecionada) == 2:
    data_inicio, data_fim = data_selecionada
else:
    data_inicio = data_fim = data_selecionada

# --- Função para Carregar Dados do Banco de Dados ---
# ATENÇÃO: MODIFICAÇÃO AQUI PARA USAR st.secrets
def carregar_dados(data_inicio_str, data_fim_str):
    try:
        # Acessa as credenciais do banco de dados através dos secrets do Streamlit
        # Estas chaves (DB_USER, DB_PASSWORD, etc.) DEVERÃO ser configuradas no Streamlit Cloud
        db_user = st.secrets["DB_USER"]
        db_password = st.secrets["DB_PASSWORD"]
        db_host = st.secrets["DB_HOST"]
        db_port = st.secrets["DB_PORT"]
        db_name = st.secrets["DB_NAME"]

        # Constrói a string de conexão usando as variáveis dos secrets
        engine_url = f"postgresql+psycopg2://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        engine = create_engine(engine_url)

        # Query SQL para buscar os dados dos conhecimentos (CT-e) e notas fiscais associadas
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
          AND ct."CONHECIMENTO_TIPO_ID" = 1 -- Filtra apenas CT-es (tipo 1)
        """
        return pd.read_sql(query, engine)
    except Exception as e:
        st.error(f"Erro ao conectar ou carregar dados do banco de dados: {e}")
        st.stop() # Interrompe a execução para evitar erros posteriores

# --- Função para Identificar a Origem do CT-e pela Série ---
def identificar_origem(serie):
    return {'001': 'KMM', '003': 'SSW', '030': 'MULTI'}.get(serie, 'DESCONHECIDO')

# --- Botão para Carregar os Dados ---
if st.sidebar.button("🚀 Carregar Dados"):
    try:
        data_inicio_str = data_inicio.strftime('%Y-%m-%d')
        data_fim_str = data_fim.strftime('%Y-%m-%d')

        with st.spinner("🔄 Carregando dados..."):
            df = carregar_dados(data_inicio_str, data_fim_str)

        if df is not None: # Verifica se o carregamento do banco foi bem-sucedido
            # --- Tratamento e Padronização dos Dados Carregados ---
            df['NOTA_FISCAL'] = df['NOTA_FISCAL'].astype(str).str.zfill(9)
            df['CNPJ_REMETENTE'] = df['CNPJ_REMETENTE'].astype(str).str.zfill(14)
            df['SERIE'] = df['SERIE'].astype(str).str.zfill(3)
            df['ORIGEM'] = df['SERIE'].apply(identificar_origem).str.upper()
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

# --- Seção Principal da Aplicação (exibida após o carregamento dos dados) ---
if 'df' in st.session_state:
    df = st.session_state['df']

    aba = st.sidebar.radio("Selecione a Análise:", [
        "📊 Análise de Duplicidade",
        "📈 Dashboard",
        "🧩 Validação Avançada"
    ])

    if aba == "📊 Análise de Duplicidade":
        st.subheader("📊 Agrupamento de CT-es emitidos com mesma nota fiscal")

        df_cte = (
            df.groupby(['CNPJ_REMETENTE', 'NUM_CONHECIMENTO'])
            .agg({
                'NOTA_FISCAL': lambda x: sorted(set(x)),
                'DATA_EMISSAO': lambda x: ', '.join(sorted(set(x))),
                'ORIGEM': lambda x: ', '.join(sorted(set(x))),
                'FATURADO': lambda x: ', '.join(sorted(set(x))),
                'CANCELADO': lambda x: 'Sim' if 'Sim' in x.values else 'Não',
                'OBSERVACAO': lambda x: ', '.join(sorted(set(x))),
                'OBS_CANCELAMENTO': lambda x: ', '.join(sorted(set(x))),
                'CHAVE_ACESSO_NFE': lambda x: ', '.join(sorted(set(x)))
            })
            .reset_index()
        )

        df_cte['NOTAS_KEY'] = df_cte['NOTA_FISCAL'].apply(lambda x: '|'.join(sorted(x)))

        resultado = (
            df_cte.groupby(['CNPJ_REMETENTE', 'NOTAS_KEY'])
            .agg({
                'NUM_CONHECIMENTO': lambda x: ', '.join(sorted(set(x))),
                'NOTA_FISCAL': lambda x: ', '.join(sorted(set([n for sublist in x for n in sublist]))),
                'DATA_EMISSAO': lambda x: ', '.join(sorted(set(x))),
                'ORIGEM': lambda x: ', '.join(sorted(set(x))),
                'FATURADO': lambda x: ', '.join(sorted(set(x))),
                'CANCELADO': lambda x: ', '.join(sorted(set(x))),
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

        resultado['QTD_CTES'] = resultado['CTES'].apply(lambda x: len(x.split(', ')))
        resultado_final = resultado[resultado['QTD_CTES'] > 1]

        st.session_state['resultado_final_duplicidade'] = resultado_final

        col1, col2, col3 = st.columns(3)
        col1.metric("Total de CT-es", df['NUM_CONHECIMENTO'].nunique())
        col2.metric("CT-es com Duplicidade", resultado_final['CTES'].nunique())
        col3.metric("Total de Grupos Duplicados", resultado_final.shape[0])

        st.dataframe(resultado_final.drop(columns=['NOTAS_KEY']), use_container_width=True)

        st.download_button(
            "⬇️ Baixar agrupamento.csv",
            resultado_final.drop(columns=['NOTAS_KEY']).to_csv(index=False).encode("utf-8-sig"),
            "agrupamento_cte_duplicados.csv",
            "text/csv"
        )

    elif aba == "📈 Dashboard":
        st.subheader("📈 Dashboard - Visão Geral")
        col1, col2 = st.columns(2)

        with col1:
            graf_origem = df['ORIGEM'].value_counts().reset_index()
            graf_origem.columns = ['ORIGEM', 'QTD']
            fig1 = px.pie(graf_origem, values='QTD', names='ORIGEM', title='Distribuição por Origem')
            st.plotly_chart(fig1, use_container_width=True)

        with col2:
            graf_data = df.groupby('DATA_EMISSAO').size().reset_index(name='QTD')
            fig2 = px.line(graf_data, x='DATA_EMISSAO', y='QTD', title='Evolução de CT-es por Data')
            st.plotly_chart(fig2, use_container_width=True)

        st.markdown("---")
        st.subheader("🏆 Top 10 Remetentes com mais CT-es")
        top_remetentes = df['REMETENTE'].value_counts().reset_index().head(10)
        top_remetentes.columns = ['REMETENTE', 'QTD']

        max_remetente_length = 25
        top_remetentes['REMETENTE_SHORT'] = top_remetentes['REMETENTE'].apply(
            lambda x: x if len(x) <= max_remetente_length else x[:max_remetente_length-3] + '...'
        )

        fig3 = px.bar(
            top_remetentes,
            x='REMETENTE_SHORT',
            y='QTD',
            title='Top 10 Remetentes',
            hover_name='REMETENTE'
        )
        st.plotly_chart(fig3, use_container_width=True)

    elif aba == "🧩 Validação Avançada":
        st.subheader("🧩 Validação Avançada de Notas em Múltiplos CT-es")

        df_notes_cte_count = df.groupby('NOTA_FISCAL')['NUM_CONHECIMENTO'].nunique().reset_index(name='Unique_CTEs_Count')
        problematic_notes_global = df_notes_cte_count[df_notes_cte_count['Unique_CTEs_Count'] > 1]['NOTA_FISCAL'].tolist()

        df_problematic_notes_data = df[df['NOTA_FISCAL'].isin(problematic_notes_global)].copy()

        excluded_ctes = set()
        if 'resultado_final_duplicidade' in st.session_state:
            resultado_final_duplicidade = st.session_state['resultado_final_duplicidade']
            for ctes_str in resultado_final_duplicidade['CTES']:
                excluded_ctes.update(ctes_str.split(', '))
        
        df_advanced_unique_ctes = df_problematic_notes_data[
            ~df_problematic_notes_data['NUM_CONHECIMENTO'].isin(excluded_ctes)
        ]

        advanced_validation_grouped = df_advanced_unique_ctes.groupby('NOTA_FISCAL').agg(
            CNPJ_REMETENTE=('CNPJ_REMETENTE', lambda x: ', '.join(sorted(set(x)))),
            REMETENTE=('REMETENTE', lambda x: ', '.join(sorted(set(x)))),
            CTES=('NUM_CONHECIMENTO', lambda x: ', '.join(sorted(set(x)))),
            DATA_EMISSAO=('DATA_EMISSAO', lambda x: ', '.join(sorted(set(x)))),
            ORIGEM=('ORIGEM', lambda x: ', '.join(sorted(set(x)))),
            FATURADO=('FATURADO', lambda x: ', '.join(sorted(set(x)))),
            CANCELADO=('CANCELADO', lambda x: ', '.join(sorted(set(x)))),
            OBSERVACAO=('OBSERVACAO', lambda x: ', '.join(sorted(set(x)))),
            OBS_CANCELAMENTO=('OBS_CANCELAMENTO', lambda x: ', '.join(sorted(set(x)))),
            CHAVE_ACESSO_NFE=('CHAVE_ACESSO_NFE', lambda x: ', '.join(sorted(set(x)))),
            QTD_CTES=('NUM_CONHECIMENTO', 'nunique')
        ).reset_index()

        advanced_validation_final = advanced_validation_grouped[advanced_validation_grouped['QTD_CTES'] > 1]
        advanced_validation_final = advanced_validation_final.rename(columns={'NOTA_FISCAL': 'NOTA_FISCAL_PROBLEMATICA'})

        st.metric(
            "Notas Fiscais vinculadas a múltiplos CT-es (não duplicatas perfeitas):",
            advanced_validation_final.shape[0]
        )
        st.dataframe(advanced_validation_final, use_container_width=True)

        st.download_button(
            "⬇️ Baixar validação_avancada_notas.csv",
            advanced_validation_final.to_csv(index=False).encode("utf-8-sig"),
            "validacao_avancada_notas_multi_ctes.csv",
            "text/csv"
        )
