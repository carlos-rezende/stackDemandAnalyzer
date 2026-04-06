# Stack Career Analyzer (Production-quality MVP)

Aplicação local-first para:

- analisar stacks demandadas por recrutadores;
- extrair dados de perfil via URL do LinkedIn, PDF ou texto manual;
- comparar skills do usuário com demanda de mercado;
- ranquear stacks e tendências;
- sugerir skills faltantes;
- calcular score inteligente de carreira;
- gerar currículo ATS em PDF.
- detectar nível de carreira (Junior/Mid/Senior) e perfil técnico.

## Tech stack

- **Backend:** Python + FastAPI
- **Frontend:** Streamlit
- **Database:** SQLite
- **Data processing:** Pandas
- **Templates:** Jinja2
- **PDF:** xhtml2pdf
- **Scraping:** requests + BeautifulSoup

## Estrutura do projeto

```text
Stack Career Analyzer/
├── data/
│   ├── job_stacks.json
│   └── career_analyzer.db
├── frontend/
│   └── app.py
├── src/
│   ├── linkedin_loader.py
│   ├── profile_parser.py
│   ├── stack_analyzer.py
│   ├── ranking_engine.py
│   ├── resume_generator.py
│   ├── database.py
│   └── main.py
├── templates/
│   └── resume_ats.html
├── requirements.txt
└── README.md
```

## Como executar localmente

### 1) Instalar dependências

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 1.1) Rodar testes automatizados

```powershell
.\.venv\Scripts\python -m pytest -q tests
```

### 2) Subir API (FastAPI)

```powershell
uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```

### 3) Subir frontend (Streamlit)

```powershell
streamlit run frontend/app.py
```

## Endpoints da API

- `GET /health`
- `GET /api/ranking` (inclui ranking de mercado + insights de perfis reais)
- `GET /api/history/scores` (evolução temporal do score)
- `GET /api/export/{history_id}` (export JSON de uma análise específica)
- `POST /api/analyze`
- `POST /api/compare-job` (comparar perfil com vaga específica)
- `POST /api/resume`

### Form-data esperado para `/api/analyze`

- `linkedin_url` (opcional, prioridade 1)
- `pdf_file` (opcional, prioridade 2)
- `manual_text` (opcional, prioridade 3)
- `job_description` (opcional, adiciona comparação específica no retorno)

### Form-data esperado para `/api/compare-job`

- `linkedin_url` (opcional, prioridade 1)
- `pdf_file` (opcional, prioridade 2)
- `manual_text` (opcional, prioridade 3)
- `job_description` (obrigatório)

### Form-data esperado para `/api/resume`

- mesmos campos de input do `/api/analyze`
- `job_description` (opcional, ativa tailoring do currículo para vaga)
- opcionais para cabeçalho do currículo:
  - `full_name`
  - `headline`
  - `email`
  - `location`

## Banco de dados

A API inicializa automaticamente:

- `demanded_stacks` (dataset de tecnologias demandadas)
- `analysis_history` (histórico de análises)

O dataset `data/job_stacks.json` é carregado no startup.

## Inteligência de score e perfil

O score final combina:

- score base ponderado por peso de mercado;
- cobertura de categorias;
- penalidade por lacunas críticas.

Também retorna:

- `career_level`: Junior / Mid / Senior
- `profile_type`: Frontend / Backend / Fullstack / DevOps / Data-AI / Generalist
- `cluster_score`: cobertura por blocos de stack
- `combo_recommendations`: recomendações por combinação de skills

## Funcionalidades de produto já disponíveis

- comparação perfil x vaga específica (job fit score + gaps críticos);
- explainability de job match (impacto por skill faltante e score projetado);
- exportação JSON da análise (API e botão no frontend);
- histórico de score com gráfico de evolução;
- ranking de mercado vs ranking real de perfis analisados;
- tendência semanal real de skills emergentes;
- recomendação de carreira com roadmap por trilha (Backend/Frontend/DevOps/Data).

## Observações

- Tudo roda localmente.
- Sem serviços pagos.
- Código modular para evolução futura (novas regras de score, ETL, dashboards, novos templates ATS).
