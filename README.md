<div align="center">

![Enterprise AI Operations Copilot Banner](https://raw.githubusercontent.com/yayatipatil/Enterprise-AI-Operations-Copilot/main/docs/banner.png)

# 🤖 Enterprise AI Operations Copilot

**A local-first, production-grade AI operations platform built with RAG, LangGraph Agents, Multi-Agent Audit Systems, and RAGAS Evaluation — all powered by Google Gemini.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Agentic_Workflows-6f42c1?style=for-the-badge&logo=langchain&logoColor=white)](https://langchain-ai.github.io/langgraph/)
[![Google Gemini](https://img.shields.io/badge/Google_Gemini-LLM_Backend-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_Store-ff6b35?style=for-the-badge)](https://www.trychroma.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)

</div>

---

## 📖 Overview

The **Enterprise AI Operations Copilot** is a complete, local-first AI platform that transforms how operations teams interact with their data, documents, and infrastructure. It progressively introduces AI milestones — from intelligent document Q&A, to autonomous operational analysis, to a fully coordinated multi-agent audit system — all through a single, beautiful single-page dashboard.

> **Everything runs locally.** Embeddings are computed on-device via `sentence-transformers`. The only external API call is to Google Gemini for language generation.

---

## ✨ Features at a Glance

| | Feature | Description |
|---|---|---|
| 📚 | **RAG Knowledge Assistant** | Upload enterprise docs (PDF, DOCX, TXT, MD) and ask grounded questions with source citations |
| 🤖 | **Agentic Ops Assistant** | LangGraph planner decomposes complex operational tasks and executes a full tool-use loop |
| 🔍 | **Multi-Agent Audit System** | Supervisor-routed specialist team (Retrieval + DataAnalysis + FinOps + Report + MCP) |
| ☁️ | **Cloud FinOps Analysis** | Identifies idle/unused cloud resources and generates cost-optimization recommendations |
| 📊 | **Report Generation** | One-click PDF, Word (.docx), and Excel report exports from any agent workflow |
| 🌐 | **MCP Integration** | Live client website scraping, GitHub ecosystem audits, and document repository browsing |
| 🧪 | **RAGAS Evaluation** | Automated quality measurement: Faithfulness, Answer Relevance, Context Precision & Recall |
| 🛡️ | **Human-in-the-Loop** | Interactive approval gates for high-risk actions (e.g. terminating cloud resources) |

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   Frontend (SPA)                        │
│        HTML5 · Vanilla CSS · Vanilla JavaScript         │
└───────────────────────┬─────────────────────────────────┘
                        │ HTTP / REST
┌───────────────────────▼─────────────────────────────────┐
│              FastAPI Backend (Python 3.10+)             │
│                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  Phase 1     │  │  Phase 2     │  │  Phase 3     │  │
│  │  RAG QA      │  │  OpsAgent    │  │  Multi-Agent │  │
│  │  Pipeline    │  │  (LangGraph) │  │  Supervisor  │  │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  │
│         │                 │                  │           │
│  ┌──────▼─────────────────▼──────────────────▼───────┐  │
│  │              Shared Tool Registry                  │  │
│  │   incident_tool · ticket_tool · analytics_tool    │  │
│  │   knowledge_tool · report_tool · output_tools     │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
│  ┌─────────────────┐    ┌──────────────────────────┐   │
│  │  ChromaDB        │    │  SQLite (SQLAlchemy)      │   │
│  │  (Vector Store)  │    │  Incidents · Tickets      │   │
│  │  sentence-trans. │    │  CloudCosts · Resources   │   │
│  └─────────────────┘    └──────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────┐
│              Google Gemini API (LLM Layer)               │
│         gemini-flash-lite-latest · gemini-2.0-flash      │
└─────────────────────────────────────────────────────────┘
```

---

## 🚀 The Four AI Milestones

### Phase 1 — RAG Knowledge Assistant

Upload enterprise documents (PDF, DOCX, TXT, Markdown) to the system. The pipeline:

1. **Loads** documents using PyMuPDF (PDF) and python-docx (Word)
2. **Chunks** text with a recursive text splitter (configurable `CHUNK_SIZE` / `CHUNK_OVERLAP`)
3. **Embeds** chunks locally using `sentence-transformers/all-MiniLM-L6-v2` (CPU-only)
4. **Indexes** chunks in a persistent **ChromaDB** vector store
5. **Queries** using cosine similarity retrieval, then sends grounded context to **Google Gemini** for answer generation with source citations

> Supports department-aware and document-type-aware metadata tagging (policy, guide, SOP, onboarding, FAQ, architecture, etc.)

---

### Phase 2 — Agentic Operations Assistant (LangGraph)

A fully autonomous, looping agent workflow built as a **LangGraph state machine**:

```
User Request
     │
     ▼
 ┌─────────┐    ┌────────────┐    ┌─────────────┐    ┌───────────┐
 │ Planner │───▶│ SelectTool │───▶│ ExecuteTool │───▶│Synthesize │
 └─────────┘    └────────────┘    └──────┬──────┘    └───────────┘
                      ▲                  │
                      └──────────────────┘
                       (loop until done or max_iterations=6)
```

**Available Tools:**
- `get_incidents` / `get_tickets` / `get_cloud_costs` / `get_cloud_resources` — SQLite data retrieval
- `analyze_incidents` / `analyze_tickets` — Deterministic Pandas aggregations (severity, priority, resolution times)
- `calculate_metrics` / `compare_periods` / `identify_recurring_issues` / `analyze_trends` — Statistical analysis
- `search_knowledge_base` — ChromaDB vector retrieval for policy grounding
- `generate_pdf_report` / `generate_docx_report` / `generate_excel_report` — Report file generation

---

### Phase 3 — Multi-Agent Audit System (Supervisor Pattern)

A **Supervisor-routed** multi-agent architecture where a Chief AI Operations Supervisor dynamically assembles the right specialist team for each audit task:

```
User Audit Request
        │
        ▼
 ┌──────────────────┐
 │  Supervisor      │  ← Analyzes request, selects specialist agents
 │  Planner         │
 └────────┬─────────┘
          │  Dynamic Routing
    ┌─────┼──────┬──────────┬──────────┐
    ▼     ▼      ▼          ▼          ▼
┌───────┐ ┌────┐ ┌────────┐ ┌────────┐ ┌─────┐
│Retriev│ │Data│ │FinOps  │ │Report  │ │MCP  │
│Agent  │ │Anal│ │Agent   │ │Agent   │ │Agent│
└───┬───┘ └──┬─┘ └───┬────┘ └───┬────┘ └──┬──┘
    └────────┴────────┴──────────┴──────────┘
                       │
                       ▼
            ┌──────────────────┐
            │ Supervisor       │
            │ Synthesizer      │  ← Consolidates all outputs
            └──────────────────┘
```

**Specialist Agents:**
| Agent | Role |
|---|---|
| `RetrievalAgent` | Searches ChromaDB for enterprise policies, SOPs, architecture docs |
| `DataAnalysisAgent` | Queries SQLite, runs Pandas analytics on incidents/tickets/cloud data |
| `FinOpsAgent` | Identifies idle/underutilized resources, calculates monthly waste, generates savings recommendations |
| `ReportAgent` | Compiles all findings into PDF/Word/Excel reports |
| `MCPAgent` | Live client website analysis, GitHub ecosystem audits, local document repository browsing |

**Human-in-the-Loop (HITL):** High-risk actions (e.g. terminating non-compliant cloud resources) surface an interactive approval card in the dashboard — the user can Approve or Reject before execution continues.

---

### Phase 4 — RAGAS-Inspired Evaluation Framework

An automated quality evaluation pipeline that benchmarks RAG system performance across four metrics:

| Metric | What It Measures |
|---|---|
| **Faithfulness** | Are answers grounded in retrieved context? (0 = hallucination, 1 = fully grounded) |
| **Answer Relevance** | Does the answer directly address the question? |
| **Context Precision** | Are the retrieved chunks actually useful? |
| **Context Recall** | Does retrieval surface all relevant information? |

Evaluates against a curated test dataset (`backend/evaluation/dataset.json`) and produces baseline vs. optimized comparison reports.

---

## 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| **Frontend** | HTML5, Vanilla CSS, Vanilla JavaScript (SPA) |
| **Backend** | Python 3.10+, FastAPI, Uvicorn |
| **LLM** | Google Gemini API (`google-genai`) — `gemini-flash-lite-latest` |
| **Embeddings** | `sentence-transformers/all-MiniLM-L6-v2` (100% local, CPU) |
| **Vector Store** | ChromaDB (persistent, local — `data/chroma/`) |
| **Relational DB** | SQLite via SQLAlchemy (`data/enterprise.db`) |
| **Agentic Workflows** | LangGraph compiled state machines |
| **Data Analytics** | Pandas (deterministic, no LLM-dependent calculations) |
| **Report Generation** | ReportLab (PDF), python-docx (DOCX), openpyxl (Excel) |
| **Evaluation** | Gemini-assisted RAGAS-inspired quality matrix |
| **MCP Tools** | Custom Model Context Protocol connectors (websites, GitHub, documents) |
| **Testing** | pytest — unit, integration, E2E |

---

## 📂 Project Structure

```
Enterprise Ops Copilot/
├── frontend/
│   ├── index.html              # Single-page application shell
│   ├── css/
│   │   ├── style.css           # Core design system & tokens
│   │   ├── chat.css            # RAG chat interface styles
│   │   └── dashboard.css       # Dashboard & agent panel styles
│   └── js/
│       ├── app.js              # SPA routing & lifecycle
│       ├── api.js              # Backend API client
│       ├── chat.js             # Phase 1 RAG chat UI logic
│       ├── agents.js           # Phase 2/3 agent workflow UI
│       └── dashboard.js        # Metrics & overview dashboard
│
├── backend/
│   ├── main.py                 # FastAPI app setup, middleware, routing
│   ├── config.py               # Settings & environment configuration
│   │
│   ├── api/                    # REST API route handlers
│   │   ├── chat.py             # POST /api/chat/ — RAG Q&A endpoint
│   │   ├── documents.py        # GET/POST /api/documents/ — ingestion
│   │   ├── agents.py           # POST /api/agents/run — Phase 2 ops agent
│   │   ├── reports.py          # GET /api/reports/ — report download listing
│   │   ├── evaluation.py       # POST /api/evaluation/run — RAGAS eval
│   │   └── mcp.py              # MCP workflow endpoints
│   │
│   ├── rag/                    # Phase 1 RAG pipeline
│   │   ├── loaders.py          # PDF, DOCX, TXT, MD document loaders
│   │   ├── ingestion.py        # File → chunks → ChromaDB orchestrator
│   │   ├── chunking.py         # Recursive text splitter
│   │   ├── embeddings.py       # Local sentence-transformers wrapper
│   │   ├── vector_store.py     # ChromaDB client & CRUD operations
│   │   ├── retriever.py        # Cosine similarity search interface
│   │   ├── prompts.py          # Grounded QA prompt templates
│   │   └── pipeline.py         # End-to-end RAG query pipeline
│   │
│   ├── llm/
│   │   ├── base.py             # LLM provider abstract interface
│   │   └── gemini.py           # Google Gemini SDK wrapper
│   │
│   ├── agents/                 # Phase 2 & 3 agent implementations
│   │   ├── state.py            # Shared LangGraph AgentState TypedDict
│   │   ├── planner.py          # Phase 2 task decomposition planner node
│   │   ├── ops_agent.py        # Phase 2 LangGraph workflow (Plan→Tool→Synthesize)
│   │   ├── supervisor.py       # Phase 3 Supervisor planner, router & synthesizer
│   │   ├── retrieval_agent.py  # Specialist: ChromaDB knowledge retrieval
│   │   ├── data_analysis_agent.py # Specialist: SQL + Pandas analytics
│   │   ├── finops_agent.py     # Specialist: Cloud cost audit & optimization
│   │   ├── report_agent.py     # Specialist: Multi-format report generation
│   │   ├── mcp_agent.py        # Specialist: MCP live data connectors
│   │   └── graphs.py           # Phase 3 LangGraph multi-agent graph builder
│   │
│   ├── tools/                  # Registered tool implementations
│   │   ├── registry.py         # Tool registration & execution dispatcher
│   │   ├── knowledge_tool.py   # ChromaDB search tool
│   │   ├── incident_tool.py    # Incident data retrieval tool
│   │   ├── ticket_tool.py      # Support ticket retrieval tool
│   │   ├── analytics_tool.py   # Cloud costs/resources retrieval tool
│   │   ├── analysis_tools.py   # Pandas analytics (incidents, tickets, trends)
│   │   ├── data_tools.py       # General SQLite data query tools
│   │   ├── report_tool.py      # PDF/DOCX/Excel report generation tools
│   │   └── output_tools.py     # Structured output formatting tools
│   │
│   ├── database/
│   │   ├── database.py         # SQLAlchemy engine & session setup
│   │   ├── models.py           # ORM models: Incidents, Tickets, CloudCosts, etc.
│   │   └── seed.py             # Synthetic dataset generator & DB seeder
│   │
│   ├── evaluation/
│   │   ├── dataset.json        # Benchmark Q&A test dataset
│   │   ├── baseline_results.json
│   │   ├── optimized_results.json
│   │   └── ragas_evaluation.py # Faithfulness/Relevance/Precision/Recall runner
│   │
│   ├── mcp/                    # Model Context Protocol connectors
│   │   ├── document_server.py  # Local document repository browser
│   │   ├── website_connector.py # Client website scraper & Excel exporter
│   │   └── github_connector.py  # GitHub org analyzer & multi-client comparator
│   │
│   └── reports/                # Generated report files (PDF/DOCX/XLSX)
│
├── data/
│   ├── chroma/                 # Persistent ChromaDB vector index
│   ├── enterprise.db           # SQLite operational database
│   └── raw/                    # Raw uploaded document storage
│
├── knowledge_base/             # Drop documents here for ingestion
│   └── (HR/, IT/, Compliance/ subdirectories → auto-tagged by department)
│
├── datasets/                   # Synthetic operational datasets (auto-generated)
│   ├── incidents.csv
│   ├── tickets.csv
│   ├── cloud_costs.csv
│   └── cloud_resources.csv
│
├── tests/                      # Test suite
│   ├── test_agents.py
│   ├── test_chunking.py
│   ├── test_db.py
│   ├── test_e2e_integration.py
│   ├── test_loaders.py
│   ├── test_multi_agent.py
│   ├── test_ops_agent.py
│   └── test_phase2_hardening.py
│
├── run.py                      # One-command startup script
├── requirements.txt
├── .env.example                # Environment variable template
└── .env                        # Your local configuration (gitignored)
```

---

## 📡 API Reference

| Category | Endpoint | Method | Description |
|---|---|---|---|
| **System** | `/api/health` | `GET` | Health check — ChromaDB status, Gemini config, indexed chunk count |
| **RAG QA** | `/api/chat/` | `POST` | Grounded knowledge base Q&A with source citations |
| **Documents** | `/api/documents/` | `GET` | List all ingested knowledge base documents |
| **Documents** | `/api/documents/upload` | `POST` | Upload & ingest a new document (PDF, DOCX, TXT, MD) |
| **Agents** | `/api/agents/run` | `POST` | Run Phase 2 OpsAgent workflow (incident/ticket/metric analysis) |
| **Multi-Agent** | `/api/multi-agent/run` | `POST` | Dispatch Phase 3 multi-agent audit under Supervisor |
| **Multi-Agent** | `/api/multi-agent/approve` | `POST` | Submit Human-in-the-Loop approval for a pending high-risk action |
| **Reports** | `/api/reports/` | `GET` | List all generated PDF, DOCX, and Excel reports |
| **Evaluation** | `/api/evaluation/run` | `POST` | Execute automated RAGAS evaluation pipeline |
| **MCP** | `/api/mcp/run` | `POST` | Invoke MCP tools (website analysis, GitHub audit, document browsing) |

Interactive API docs are available at **`http://127.0.0.1:8000/docs`** (Swagger UI) after startup.

---

## ⚡ Quick Start

### Prerequisites

- Python **3.10+**
- A **Google Gemini API key** — get one free at [ai.google.dev](https://ai.google.dev/)

### 1. Clone the Repository

```bash
git clone https://github.com/yayatipatil/Enterprise-AI-Operations-Copilot.git
cd Enterprise-AI-Operations-Copilot
```

### 2. Configure Environment

Copy the example env file and add your Gemini API key:

```bash
cp .env.example .env
```

Edit `.env`:
```env
GEMINI_API_KEY=your_real_gemini_api_key_here
GEMINI_MODEL=gemini-flash-lite-latest

HOST=127.0.0.1
PORT=8000
LOG_LEVEL=info

# RAG Configuration
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
RETRIEVAL_TOP_K=4

# Database Paths
DATABASE_URL=sqlite:///./data/enterprise.db
CHROMA_DB_PATH=./data/chroma
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

> **Note for Python 3.14+:** The system automatically uses a custom pure-Python recursive text splitter to bypass LangChain compatibility issues.

### 4. Launch the Platform

```bash
python run.py
```

This single command will:
1. ✅ Initialize the SQLite database (`data/enterprise.db`)
2. ✅ Generate synthetic operational datasets (incidents, tickets, cloud costs, cloud resources)
3. ✅ Seed the database with realistic operational records
4. ✅ Start the FastAPI server at `http://127.0.0.1:8000`

Open your browser and navigate to **[http://127.0.0.1:8000](http://127.0.0.1:8000)**.

---

## 📋 Usage Guide

### Adding Knowledge Base Documents

Place documents in the `knowledge_base/` directory (organize in subdirectories for automatic department tagging):

```
knowledge_base/
├── HR/                     # Tagged as department="HR"
│   ├── employee_handbook.pdf
│   └── onboarding_checklist.docx
├── IT/                     # Tagged as department="IT"
│   ├── sop_incident_management.pdf
│   └── runbook_network_troubleshooting.md
└── Compliance/             # Tagged as department="Compliance"
    └── data_governance_policy.pdf
```

Then trigger ingestion via the dashboard's **Documents** tab or the API:
```bash
curl -X POST http://127.0.0.1:8000/api/documents/upload \
  -F "file=@knowledge_base/IT/sop_incident_management.pdf"
```

### Example Agent Queries

**Phase 2 — OpsAgent:**
```
"Analyze our open S1 incidents from the last 30 days and identify recurring service failures"
"Compare this month's support ticket volume vs last month and highlight priority escalations"
"Generate a PDF operations summary report for this week"
```

**Phase 3 — Multi-Agent Supervisor:**
```
"Run a full cloud cost audit and identify resources we can terminate to save money"
"Cross-reference our incident SLAs against the IT policy documents and flag violations"
"Audit our GitHub developer ecosystem and compare it with our top competitors"
"Analyze Microsoft's website and export a summary to Excel"
```

---

## 🧪 Testing

Run the full test suite (unit + integration + end-to-end):

```bash
python -m pytest tests/ -v
```

Run specific test modules:
```bash
python -m pytest tests/test_chunking.py -v          # RAG chunking tests
python -m pytest tests/test_agents.py -v             # Phase 2 agent tests
python -m pytest tests/test_multi_agent.py -v        # Phase 3 supervisor tests
python -m pytest tests/test_e2e_integration.py -v    # Full E2E integration
```

---

## 🗄️ Data Models

The SQLite database contains the following core entities:

| Model | Table | Key Fields |
|---|---|---|
| `Incident` | `incidents` | `incident_id`, `severity` (S1/S2/S3), `status`, `service`, `assigned_team` |
| `Ticket` | `tickets` | `ticket_id`, `category`, `priority`, `status`, `assigned_team` |
| `CloudCost` | `cloud_costs` | `date`, `service` (EC2/RDS/S3/Lambda), `region`, `cost` |
| `CloudResource` | `cloud_resources` | `resource_id`, `service`, `resource_type`, `utilization`, `monthly_cost`, `status` |
| `AgentRun` | `agent_runs` | `run_id`, `agent_type`, `status`, `plan`, `logs`, `final_answer` |
| `AuditLog` | `audit_logs` | `action`, `actor`, `details` |
| `Client` | `clients` | `client_name`, `website_url`, `industry`, `status` |
| `ClientGithub` | `client_github` | `client_name`, `github_organization`, `industry` |

---

## 🔧 Configuration Reference

All settings are configurable via `.env`:

| Variable | Default | Description |
|---|---|---|
| `GEMINI_API_KEY` | *(required)* | Your Google Gemini API key |
| `GEMINI_MODEL` | `gemini-flash-lite-latest` | Gemini model version |
| `HOST` | `127.0.0.1` | Server bind address |
| `PORT` | `8000` | Server port |
| `LOG_LEVEL` | `info` | Logging verbosity (`debug`/`info`/`warning`/`error`) |
| `CHUNK_SIZE` | `1000` | RAG text chunk size in characters |
| `CHUNK_OVERLAP` | `200` | Overlap between consecutive chunks |
| `RETRIEVAL_TOP_K` | `4` | Number of top-k chunks retrieved per query |
| `DATABASE_URL` | `sqlite:///./data/enterprise.db` | SQLAlchemy database connection string |
| `CHROMA_DB_PATH` | `./data/chroma` | Persistent ChromaDB storage path |

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Commit your changes: `git commit -m "feat: add your feature description"`
4. Push to the branch: `git push origin feature/your-feature-name`
5. Open a Pull Request

Please ensure all existing tests pass and add new tests for new functionality.

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgements

- [LangGraph](https://langchain-ai.github.io/langgraph/) — For the robust agentic state machine framework
- [Google Gemini](https://ai.google.dev/) — For the powerful language model backbone
- [ChromaDB](https://www.trychroma.com/) — For the lightweight, persistent vector store
- [sentence-transformers](https://www.sbert.net/) — For local, CPU-efficient embeddings
- [RAGAS](https://docs.ragas.io/) — For inspiring the RAG evaluation methodology
- [FastAPI](https://fastapi.tiangolo.com/) — For the elegant, high-performance API framework

---

<div align="center">

**Built with ❤️ by [Yayati Patil](https://github.com/yayatipatil)**

*⭐ Star this repository if you find it useful!*

</div>
