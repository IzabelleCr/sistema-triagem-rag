# Sistema de Apoio à Triagem Clínica — UPA (RAG + Gemini)

Ferramenta de apoio à classificação de risco (Protocolo de Manchester) com **RAG** sobre PDFs de protocolo e **Gemini 2.5 Flash** via Vertex AI.

> Este sistema **não substitui** avaliação médica profissional. Uso acadêmico (TCC).

## Arquitetura (alinhada ao TCC)

| Camada | Tecnologia |
|--------|------------|
| LLM (normalização + classificação) | **Gemini 2.5 Flash** via **Vertex AI** |
| Embeddings + busca vetorial | **Azure OpenAI** `text-embedding-3-large` (3.072 dims) + **FAISS** |
| Interface | **React** (Vite) + **FastAPI** |

## Requisitos

- Python 3.11+
- Conta GCP com **Vertex AI** habilitado + service account JSON
- Recurso **Azure OpenAI** com deployment `text-embedding-3-large`

## Instalação

```powershell
cd d:\TCC\triage_rag
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Configuração

1. Copie o exemplo de ambiente:

```powershell
copy .env.example .env
```

2. Coloque o JSON da service account em `credentials/` (ex.: `credenciais_gemini.json`).

3. Ajuste o `.env`:

| Variável | Descrição |
|----------|-----------|
| `GEMINI_PROJECT` | ID do projeto GCP (ou deixe vazio se o JSON tiver `project_id`) |
| `GEMINI_LOCATION` | Região Vertex (`us-central1`, `global`, etc.) |
| `GOOGLE_APPLICATION_CREDENTIALS` | Caminho do JSON |
| `USE_RAG` | `true` para RAG; `false` para testar só o Gemini |
| `AZURE_OPENAI_API_KEY` | Chave do recurso Azure OpenAI |
| `AZURE_OPENAI_ENDPOINT` | Endpoint do recurso Azure |
| `AZURE_DEPLOYMENT_EMBEDDING` | Nome do deployment (`text-embedding-3-large`) |

4. Coloque PDFs de protocolo em `docs/`.

5. Com `USE_RAG=true`, indexe na interface (**Base de Conhecimento → Indexar**) ou:

```powershell
python -c "from modules import retriever; print(retriever.build_index(force=True))"
```

## Executar (API + frontend)

**Terminal 1 — API (na pasta `triage_rag`):**

```powershell
cd d:\TCC\triage_rag
.\..\venv\Scripts\Activate.ps1   # ou seu venv
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000
```

**Terminal 2 — Frontend:**

```powershell
cd d:\TCC\triage_rag\frontend
npm install
npm run dev
```

Abra **http://localhost:5173**. O Vite faz proxy de `/api` para a API na porta 8000.

Na interface: carregue **casos de amostra**, descreva sintomas, compare COM/SEM RAG e atualize a base de protocolos quando necessário.

> Se você indexou antes com outro modelo de embedding, use **Atualizar base de protocolos** no banner amarelo.

## Testes

Testes locais (sem API):

```powershell
python -m unittest tests.test_config -v
```

Avaliação com Gemini (consome API):

```powershell
python tests/run_casos.py --limite 1
python tests/run_casos.py
python tests/run_casos.py --sem-rag
python tests/run_casos.py --comparar --limite 2
```

Casos em `data/casos/`:

- `casos_amostra.json` — exemplos para a UI e demonstração
- `casos_avaliacao.json` — bateria para métricas de acerto de cor

## Estrutura

```
triage_rag/
├── api/main.py            # API REST (FastAPI)
├── frontend/              # Interface React (Vite)
├── config.py              # Configuração (.env)
├── modules/
│   ├── normalizer.py      # Normalização do relato
│   ├── retriever.py       # RAG (FAISS + embeddings locais)
│   ├── generator.py       # Classificação Manchester
│   ├── safety_validator.py
│   └── pipeline.py        # Orquestração (API + testes)
├── utils/
│   ├── vertex_client.py   # Auth Vertex AI unificada
│   └── logger.py
├── data/casos/            # Casos de teste/amostra
├── docs/                  # PDFs dos protocolos
├── credentials/           # Service account (não commitar)
├── vector_store/          # Índice FAISS (gerado)
└── logs/                  # interactions.jsonl
```

## Fluxo do pipeline

1. **Normalização** — relato coloquial → texto clínico (Gemini)
2. **Recuperação** — chunks relevantes nos PDFs (se `USE_RAG=true`)
3. **Geração** — classificação Manchester em JSON (Gemini)
4. **Validação** — consistência, disclaimers, citações (opcional)

## Licença / uso

Projeto acadêmico. Respeite direitos autorais dos protocolos clínicos utilizados.
