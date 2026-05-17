# SaaS KPI Dashboard

MVP de SaaS para consolidar dados de varias fontes e gerar indicadores automatizados.

## Stack

- Backend: Python, FastAPI, SQLAlchemy, Pandas
- Banco: PostgreSQL
- Fila e agendamento: Redis + Celery (worker + beat)
- Frontend: HTML/CSS/JS simples
- Infra: Docker Compose

## Estrutura

```text
saas_kpi/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models/
│   ├── services/
│   ├── integrations/
├── frontend/
├── data/
├── docker-compose.yml
└── requirements.txt
```

## Como subir

1. Iniciar containers:

```bash
docker compose up --build
```

2. Acessar:
- API: `http://localhost:8000`
- Docs FastAPI: `http://localhost:8000/docs`
- Frontend: `http://localhost:3000`

## Funcionalidades do MVP

- Dashboard automatico com:
  - vendas do mes
  - faturamento do mes
  - novos clientes
  - taxa de conversao
- Integracoes:
  - CSV
  - Google Sheets (via CSV export)
  - API REST
  - Banco de dados SQL via query
- Alertas:
  - queda de vendas (comparacao ultimos 7 dias vs 7 dias anteriores)
  - meta atingida
- Relatorio semanal:
  - task Celery periodica (segunda-feira, 08:00 UTC)

## Fluxo de teste rapido

1. Criar fonte CSV:

```bash
curl -X POST http://localhost:8000/api/data-sources \
  -H "Content-Type: application/json" \
  -d '{
    "name": "CSV local",
    "source_type": "csv",
    "config": { "file_path": "/app/data/sample_sales.csv" }
  }'
```

2. Sincronizar fonte:

```bash
curl -X POST http://localhost:8000/api/data-sources/1/sync
```

3. Ver dashboard:

```bash
curl http://localhost:8000/api/dashboard/overview
```

4. Avaliar alertas:

```bash
curl -X POST "http://localhost:8000/api/alerts/evaluate?async_mode=false"
```

