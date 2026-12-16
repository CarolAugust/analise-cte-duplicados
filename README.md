# Análise de notas fiscais em CT-es

Painel em Python para investigar quando uma nota fiscal aparece em mais de um Conhecimento de Transporte Eletrônico (CT-e). O usuário seleciona o período de emissão, consulta os resultados e exporta os registros para conferência.

**Python · Streamlit · pandas · PostgreSQL · SQLAlchemy · Plotly**

## Duas formas de comparar os documentos

| Análise | Critério | Exportação |
| --- | --- | --- |
| Agrupamento por remetente | Compara os conjuntos de notas dos CT-es de um mesmo remetente, independentemente da ordem das notas. | `agrupamento_cte_duplicados.csv` |
| Validação por nota | Investiga números de nota associados a diferentes CT-es. | `validacao_avancada_notas_multi_ctes.csv` |

Por exemplo, se dois CT-es do mesmo remetente contêm as notas 101 e 102 em ordens diferentes, o agrupamento reconhece o mesmo conjunto. Se um terceiro contém 102 e 103, a comparação por nota permite investigar a repetição da 102.

Os resultados indicam casos para revisão. A confirmação de uma duplicidade depende do contexto fiscal de cada operação.

## Execução em ambiente autorizado

O [aplicativo](app.py) consulta uma base PostgreSQL com a estrutura esperada pela consulta SQL. As dependências estão em [requirements.txt](requirements.txt).

1. Em um ambiente virtual Python, execute `python -m pip install -r requirements.txt`.
2. Configure `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` e `DB_NAME` nos segredos do Streamlit. Use uma conta de leitura e mantenha as credenciais fora do repositório.
3. Execute `python -m streamlit run app.py` e escolha o intervalo de datas na barra lateral.

Para demonstrações públicas, use dados fictícios e mantenha os arquivos fiscais reais fora do GitHub.
