# Fin Agent Copilot

Assistente de análise de recebíveis que combina ingestão validada, métricas financeiras determinísticas e uma interface de perguntas em linguagem natural. Feito com Python, SQL, SQLAlchemy, Streamlit e OpenAI API opcional.

> Os dados incluídos são fictícios e servem somente para demonstração. O projeto não substitui controles contábeis nem recomendações profissionais.

## Problema de negócio

Equipes financeiras precisam responder rapidamente quanto há em aberto, qual parcela está vencida e onde se concentra a exposição. Fazer esses cruzamentos manualmente em planilhas é repetitivo e dificulta priorizar a análise.

O projeto mantém os cálculos de valores e percentuais fora do LLM: Python calcula as métricas e o copiloto recebe um contexto estruturado com data de referência e limitações.

## Arquitetura

```text
CSV -> validação e carga (Python) -> PostgreSQL ou SQLite
                                      |
                         métricas determinísticas (Decimal)
                                      |
                        copiloto opcional (OpenAI + contexto)
                                      |
                                Streamlit
```

### Métricas e convenções

- **Saldo em aberto:** valor do título menos pagamentos recebidos, nunca abaixo de zero.
- **Vencido:** saldo em aberto com vencimento anterior à data de referência; títulos que vencem na própria data não são considerados vencidos.
- **Taxa de atraso:** saldo vencido dividido pelo saldo total em aberto. É uma taxa por valor, não por quantidade de títulos.
- **Aging:** faixas de 1–30, 31–60, 61–90 e mais de 90 dias, calculadas sobre o saldo ainda não pago.
- Valores monetários são carregados e calculados com `Decimal`.

## Estrutura

```text
.
├── app/streamlit_app.py
├── data/raw/sample_receivables.csv
├── data/processed/
├── sql/
│   ├── 01_schema_dimensional.sql
│   └── 02_kpi_queries.sql
├── src/
│   ├── agent/
│   ├── analytics/
│   ├── ingestion/
│   ├── config.py
│   └── database.py
├── tests/
├── .env.example
├── docker-compose.yml
└── requirements.txt
```

## Como executar

Requer Python 3.10+.

1. Crie e ative o ambiente virtual:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Instale as dependências e crie sua configuração local:

   ```powershell
   pip install -r requirements.txt
   Copy-Item .env.example .env
   ```

3. (Opcional) Edite `.env` para informar `OPENAI_API_KEY`. Sem a chave, o app continua funcional em modo demonstração, respondendo com o resumo determinístico da carteira. A chave nunca deve ser adicionada ao repositório.

4. Inicie o app:

   ```powershell
   streamlit run app/streamlit_app.py
   ```

Na primeira execução, o banco SQLite local é criado em `data/fin_agent.db` e preenchido com o CSV de exemplo.

### PostgreSQL (opcional)

Suba o banco:

```powershell
docker compose up -d db
```

No `.env`, use:

```dotenv
DATABASE_URL=postgresql+psycopg://fin_agent:fin_agent@localhost:5432/fin_agent
```

O schema é criado pela aplicação na inicialização. O arquivo `sql/01_schema_dimensional.sql` documenta o schema e `sql/02_kpi_queries.sql` traz consultas analíticas de referência.

### Carga manual

```powershell
python -m src.ingestion.load_receivables
```

A carga valida datas, valores, status e pagamentos. Ela insere ou atualiza os títulos do CSV sem apagar registros existentes.

## Testes

```powershell
pytest
```

## Perguntas para demonstração

- Qual é o saldo total em aberto e quanto está vencido?
- Quais clientes concentram o maior saldo vencido?
- Como está distribuído o aging da carteira?

## Próximos passos

- Histórico auditável de perguntas e respostas, com controle de acesso.
- Ingestão de fontes reais e monitoramento da qualidade dos dados.
- Exportação de relatórios e testes de integração contra PostgreSQL.
