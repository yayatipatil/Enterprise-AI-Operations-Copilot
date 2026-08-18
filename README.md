<div align="center">

# 🤖 Enterprise AI Operations Copilot

**A local-first, production-grade AI operations platform built with RAG, LangGraph Agentic Workflows, Multi-Agent Audit Systems, Model Context Protocol (MCP), and CloudConvert-powered Report Conversion — powered by Google Gemini.**



</div>

---

## 📖 Executive Summary & Vision

The **Enterprise AI Operations Copilot** is a local-first, enterprise-grade AI platform designed to transform how IT operations, DevOps, compliance, FinOps, and leadership teams interact with operational metrics, organizational policy documents, and developer ecosystems.

It progressively combines **five core AI milestones** into a single, unified Single Page Application (SPA) dashboard:

1. 📚 **Phase 1 — RAG Knowledge Assistant**: Grounded Q&A over enterprise policies with strict document citations.
2. 🤖 **Phase 2 — Agentic Operations Assistant**: Autonomous multi-step tool-use state machines powered by LangGraph.
3. 🕸️ **Phase 3 — Multi-Agent Audit System**: Supervisor-orchestrated specialist team with Human-in-the-Loop (HITL) approval gates.
4. 🔌 **Phase 4 — Model Context Protocol (MCP) Ecosystem**: Live connectors for Document Repositories, Client Websites, GitHub Developer Ecosystems, and CloudConvert-powered Report Conversion.
5. ⚖️ **Phase 5 — RAGAS-Inspired System Evaluation**: Automated benchmarking framework measuring Faithfulness, Relevance, Context Precision, and Context Recall.

> **Local-First & Data Privacy Assurance:** All vector indexing (ChromaDB), document parsing, database operations (SQLite), and statistical calculations (Pandas) run 100% locally on-device. External requests are limited exclusively to Google Gemini for LLM generation and optionally CloudConvert for high-fidelity report format conversions.

---

## ✨ Features & Capabilities Inventory

| Category | Feature | Implementation Details |
|---|---|---|
| 📚 **RAG & Docs** | **Multi-Format Ingestion** | Parses PDF (`pymupdf`), Word (`python-docx`), Text (`.txt`), and Markdown (`.md`) files |
| 🏷️ **Metadata** | **Auto Department Tagging** | Infers `HR`, `IT`, `Compliance`, `Operations` departments and document types (`SOP`, `Policy`, `Guide`, `Onboarding`, `FAQ`) |
| 🧠 **Embeddings** | **Local CPU Vector Store** | Computes embeddings via `sentence-transformers/all-MiniLM-L6-v2` and persists to ChromaDB |
| 💬 **Grounded QA** | **Citation Engine** | Generates answers strictly grounded in retrieved context with bracket citations `[filename, Page X]` |
| 🤖 **LangGraph** | **StateGraph Single-Agent** | Looping execution graph: `Planner` → `SelectTool` → `ExecuteTool` → `Evaluate` → `Synthesize` |
| 🛠️ **Tool Registry** | **Safe Tool Dispatcher** | Centralized tool registry with input filtering, exception catching, and dynamic argument resolution |
| 📊 **Analytics** | **Deterministic Pandas** | Zero-hallucination statistical metrics on incidents, tickets, cloud costs, and resource utilization |
| 🕸️ **Multi-Agent** | **Supervisor Orchestrator** | Chief AI Operations Supervisor dynamically selecting and routing to specialist nodes |
| ☁️ **FinOps** | **Cloud Cost Audit** | Identifies idle EC2/RDS/S3/Lambda resources, calculates monthly cost waste, and recommends savings |
| 🔌 **MCP Server** | **Document Repository Browser** | Document listing, full-text reading, and version comparison engine (added/removed/modified sections) |
| 🌐 **MCP Client** | **Website Scraper & Exporter** | Scrapes enterprise client offerings, summarizes company overviews, and exports to Excel (`openpyxl`) |
| 🐙 **MCP GitHub** | **Developer Ecosystem Auditor** | Audits public repos, tech stacks, open-source maturity ratings, and side-by-side company comparisons |
| 🔄 **MCP Conversion** | **CloudConvert Report Converter** | Converts generated PDF reports to DOCX, TXT, XLSX, CSV, or HTML via MCP stdio protocol with automatic local fallback |
| 📄 **Reports** | **Multi-Format Export** | One-click PDF (`ReportLab`), Word (`python-docx`), and Excel (`openpyxl`) report file creation |
| 🛡️ **Governance** | **Human-in-the-Loop (HITL)** | Interactive approval cards for high-risk actions with persistent SQLite `agent_runs` & `audit_logs` |
| ⚖️ **Evaluation** | **RAGAS Quality Matrix** | Benchmark suite evaluating Faithfulness, Answer Relevance, Context Precision, and Context Recall |

---

## 🏗️ System Architecture & Data Flow

```mermaid
graph TD
    UI["Frontend SPA"] -->|REST API HTTP| FastAPI["FastAPI Gateway"]

    subgraph CoreEngines["Core Processing Engines"]
        FastAPI -->|/api/chat| RAG["RAG Pipeline"]
        FastAPI -->|/api/agents| OpsAgent["LangGraph Ops Agent"]
        FastAPI -->|/api/multi-agent| Supervisor["Multi-Agent Supervisor"]
        FastAPI -->|/api/mcp| MCPAgent["MCP Coordinator"]
        FastAPI -->|/api/reports| Reports["Reports & Conversion"]
        FastAPI -->|/api/evaluation| Evaluation["RAGAS Benchmarking"]
    end

    subgraph SpecialistAgents["Specialist Agents"]
        Supervisor --> RetrievalAgent["Retrieval Agent"]
        Supervisor --> DataAnalysisAgent["Data Analysis Agent"]
        Supervisor --> FinOpsAgent["FinOps Agent"]
        Supervisor --> ReportAgent["Report Agent"]
        Supervisor --> MCPAgent
    end

    subgraph DataLayer["Execution and Data Layer"]
        OpsAgent --> ToolRegistry["Tool Registry"]
        RetrievalAgent --> ToolRegistry
        DataAnalysisAgent --> ToolRegistry
        FinOpsAgent --> ToolRegistry
        ReportAgent --> ToolRegistry

        ToolRegistry --> SQLite[("SQLite Database")]
        ToolRegistry --> ChromaDB[("ChromaDB Vector Store")]
        ToolRegistry --> Pandas["Pandas Analytics Engine"]
        ToolRegistry --> ReportGenerators["ReportLab / openpyxl / docx"]

        MCPAgent --> DocServer["Document MCP Server"]
        MCPAgent --> WebConnector["Website MCP Connector"]
        MCPAgent --> GitHubConnector["GitHub MCP Connector"]

        Reports -->|MCP stdio| ReportMCPClient["Report MCP Client"]
        ReportMCPClient -->|stdio transport| ReportMCPServer["Report Conversion MCP Server"]
        ReportMCPServer --> CloudConvert["CloudConvert API (+ Local Fallback)"]
    end

    subgraph LLMLayer["Intelligence Backend"]
        RAG --> Gemini["Google Gemini API"]
        OpsAgent --> Gemini
        Supervisor --> Gemini
        MCPAgent --> Gemini
        DocServer --> Gemini
    end
```

---

## 🛠️ Complete Tool Registry Inventory

The system includes a centralized **Tool Registry** that exposes registered tools for single-agent and multi-agent workflows:

| Category | Tool Name | Description | Key Inputs |
|---|---|---|---|
| **Data** | `get_incidents` | Retrieves incident records from SQLite database | `days`, `severity`, `status` |
| **Data** | `get_tickets` | Retrieves support ticket records from SQLite database | `days`, `priority`, `category` |
| **Data** | `get_cloud_costs` | Retrieves cloud service spending records | `service`, `region`, `days` |
| **Data** | `get_cloud_resources` | Retrieves cloud infrastructure resource inventory | `service`, `status`, `resource_type` |
| **Data** | `query_database` | Generic SQL execution for custom operational queries | `query_string` |
| **Analysis** | `analyze_incidents` | Computes statistical metrics on incident records | `incidents` list |
| **Analysis** | `analyze_tickets` | Computes resolution times & priority distributions | `tickets` list |
| **Analysis** | `calculate_metrics` | Calculates total count, averages, & severity breakdown | `records` list |
| **Analysis** | `compare_periods` | Compares current vs previous timeframe operational metrics | `current_data`, `previous_data` |
| **Analysis** | `identify_recurring_issues` | Clusters recurring failure patterns & root causes | `records` list |
| **Analysis** | `analyze_trends` | Detects volume spikes and metric progression over time | `records` list |
| **Knowledge** | `search_knowledge_base` | Queries ChromaDB vector store for policy context | `query`, `department`, `doc_type` |
| **Knowledge** | `search_documents` | Full semantic search over all document passages | `query` |
| **Knowledge** | `search_by_department` | Department-scoped policy retrieval | `query`, `department` |
| **Knowledge** | `search_by_document_type` | Document-type-scoped retrieval (SOP, Policy, Guide) | `query`, `document_type` |
| **Knowledge** | `get_document_context` | Retrieves text chunks for specific file | `file_name` |
| **Output** | `generate_pdf_report` | Compiles operational report into PDF document | `stats`, `incidents`, `policies` |
| **Output** | `generate_docx_report` | Compiles operational report into Word document | `stats`, `incidents`, `policies` |
| **Output** | `generate_excel_report` | Exports operational metrics to structured Excel workbook | `stats`, `incidents`, `tickets` |
| **Output** | `save_report` | Writes report file to persistent storage directory | `content`, `format_type` |
| **Output** | `format_table_output` | Converts dict/list records to formatted Markdown table | `data` |
| **Output** | `format_json_output` | Formats data as clean JSON block | `data` |
| **Output** | `format_markdown_output` | Wraps text content into styled Markdown | `content` |
| **Output** | `format_csv_output` | Generates CSV string from tabular records | `data` |
| **Output** | `format_summary_card` | Formats executive metrics summary block | `title`, `metrics` |

---

## 🔌 Model Context Protocol (MCP) Ecosystem

The platform implements **four** Model Context Protocol (MCP) connectors spanning `backend/mcp/`:

### 1. Document MCP Server (`document_server.py`)
- **`list_documents(query)`**: Discovers matching enterprise files in the local knowledge base repository.
- **`read_document(query_or_filename)`**: Extracts full document text and metadata (department, type, modification date, page count).
- **`compare_documents(doc1_identifier, doc2_identifier)`**: Performs clause-by-clause AI-powered comparison between policy versions (e.g. Leave Policy 2024 vs 2025), returning an executive summary, added sections, removed provisions, and modified guidelines. Falls back to line-level text diff if Gemini is unavailable.

### 2. Website MCP Connector (`website_connector.py`)
- **`fetch_client_website(client_name)`**: Fetches company overview, core services, key offerings, and industry classification for registered clients (Microsoft, IBM, TCS, Infosys, Wipro, Accenture, Capgemini, Cognizant).
- **`export_client_data_to_excel(client_name)`**: Generates a stylized `.xlsx` report file using `openpyxl`, saving it to `backend/reports/` for direct UI download.

### 3. GitHub MCP Connector (`github_connector.py`)
- **`analyze_client_github(client_name)`**: Audits a client's GitHub organization — public repos, stars, followers, top languages, open-source maturity score, and active innovation areas.
- **`compare_clients_github(client_names)`**: Performs side-by-side comparative analysis across multiple enterprise GitHub organizations, highlighting cloud leaders, AI/ML leaders, open-source champions, and key differentiators.

### 4. Report Conversion MCP Server + CloudConvert (`servers/report_conversion/`)

This is a **dedicated MCP subprocess server** communicating over the **stdio transport** using the official Python MCP SDK. It exposes a single tool:

- **`convert_report_format(report_path, target_format)`**: Converts any generated PDF report into `DOCX`, `TXT`, `XLSX`, `CSV`, or `HTML`.

**Conversion Strategy (two-tier):**

| Mode | Trigger | Engine |
|---|---|---|
| **CloudConvert API** | `CLOUDCONVERT_API_KEY` set & valid | Official CloudConvert SDK: creates a Job → uploads PDF → waits → downloads output |
| **Local Fallback** | No key / placeholder / SDK failure | PyMuPDF + python-docx + openpyxl + pandas for full local conversion |

**Security:** The server enforces path containment — all `report_path` values must resolve within `backend/reports/` to prevent directory traversal attacks.

**MCP Client → Server flow:**
```
FastAPI /api/reports/{filename}/convert
    └─► ReportMCPClient (stdio_client)
            └─► ReportConversionMCPServer (subprocess)
                    └─► CloudConvertService
                            ├── CloudConvert API (if key configured)
                            └── Local fallback (PyMuPDF / docx / openpyxl)
```

---

## 🗄️ Database Architecture & Entities

The relational database layer (`backend/database/`) uses SQLite via SQLAlchemy ORM models:

| Entity Model | Table Name | Key Schema Attributes |
|---|---|---|
| `Incident` | `incidents` | `id`, `incident_id`, `title`, `severity` (S1/S2/S3), `status`, `service`, `assigned_team`, `created_at`, `resolved_at` |
| `SupportTicket` | `tickets` | `id`, `ticket_id`, `subject`, `category`, `priority`, `status`, `assigned_team`, `resolution_time_hours` |
| `CloudCost` | `cloud_costs` | `id`, `date`, `service` (EC2/RDS/S3/Lambda), `region`, `cost`, `environment` (Prod/Dev/Staging) |
| `CloudResource` | `cloud_resources` | `id`, `resource_id`, `service`, `resource_type`, `utilization_percent`, `monthly_cost`, `status` (Active/Idle/Unused) |
| `AgentRun` | `agent_runs` | `id`, `run_id`, `user_request`, `agent_type`, `status`, `plan` (JSON), `logs` (JSON), `results` (JSON), `report_path`, `final_answer`, `created_at`, `completed_at` |
| `AuditLog` | `audit_logs` | `id`, `timestamp`, `action`, `actor`, `details` (JSON) |
| `Client` | `clients` | `id`, `client_name`, `website_url`, `industry`, `status` |
| `ClientGithub` | `client_github` | `id`, `client_name`, `github_organization`, `company_website`, `industry`, `status` |

---

## ⚖️ RAGAS Evaluation Framework

Located in `backend/evaluation/`, the system benchmarks retrieval and response quality against a curated dataset (`dataset.json`):

```
┌─────────────────────────────────────────────────────────┐
│              RAGAS Benchmarking Matrix                  │
├───────────────────┬─────────────────────────────────────┤
│ Metric            │ Calculation Objective               │
├───────────────────┼─────────────────────────────────────┤
│ Faithfulness      │ Detects hallucinations vs context   │
│ Answer Relevance  │ Measures query intent alignment     │
│ Context Precision │ Evaluates noise ratio in top-k      │
│ Context Recall    │ Verifies ground truth coverage      │
└───────────────────┴─────────────────────────────────────┘
```

Outputs comparative JSON results (`baseline_results.json` vs `optimized_results.json`) displayed visually in the **System Evaluation** panel.

---

## 📂 Exhaustive File & Directory Map

```
Enterprise Ops Copilot/
├── run.py                      # One-command server startup & database initialization script
├── requirements.txt            # Python dependencies (FastAPI, LangGraph, ChromaDB, Gemini, openpyxl, etc.)
├── .env.example                # Configuration template (includes CLOUDCONVERT_API_KEY)
├── .env                        # Local environment credentials (gitignored)
│
├── frontend/                   # Single Page Application (SPA)
│   ├── index.html              # Main HTML5 shell & component structures
│   ├── css/
│   │   ├── style.css           # Global design system, colors, tokens, glassmorphism
│   │   ├── chat.css            # RAG chat bubbles & source drawer styles
│   │   └── dashboard.css       # Agent execution timeline & metrics layout
│   └── js/
│       ├── app.js              # View switcher, toasts & health checker polling
│       ├── api.js              # Centralized fetch client for backend endpoints
│       ├── chat.js             # RAG Knowledge Assistant UI logic & suggested queries
│       ├── agents.js           # Ops Agent & Supervisor Multi-Agent UI execution controllers
│       ├── dashboard.js        # Overview dashboard metrics renderer
│       ├── github.js           # GitHub Developer Ecosystem UI controller
│       └── mcp.js              # MCP document browser & website connector UI controller
│
├── backend/                    # FastAPI Backend Codebase
│   ├── main.py                 # FastAPI application, CORS, lifespan hook, middleware, static mounts
│   ├── config.py               # Settings manager (paths, API keys, chunk params, CLOUDCONVERT_API_KEY)
│   │
│   ├── api/                    # REST API Endpoint Routers
│   │   ├── chat.py             # POST /api/chat — RAG Q&A handler
│   │   ├── documents.py        # GET /api/documents, POST /api/documents/ingest
│   │   ├── agents.py           # POST /api/agents/execute, /api/multi-agent/execute, /api/agents/approve
│   │   ├── mcp.py              # POST /api/mcp/execute, /client-website, /export-client-excel, /github/*
│   │   ├── reports.py          # GET /api/reports, POST /api/reports/{filename}/convert (MCP-powered)
│   │   └── evaluation.py       # POST /api/evaluation/run — Benchmarking execution
│   │
│   ├── rag/                    # Retrieval-Augmented Generation Engine
│   │   ├── loaders.py          # Document loader implementations (PDF, DOCX, TXT, MD)
│   │   ├── ingestion.py        # Knowledge base document ingestion orchestrator
│   │   ├── chunking.py         # Recursive character text splitter algorithm
│   │   ├── embeddings.py       # Sentence-transformers embedding wrapper
│   │   ├── vector_store.py     # ChromaDB vector store client & CRUD operations
│   │   ├── retriever.py        # Cosine similarity vector search retriever
│   │   ├── prompts.py          # Grounded Q&A prompt templates
│   │   └── pipeline.py         # End-to-end RAG pipeline coordinator
│   │
│   ├── llm/                    # Language Model Provider Abstraction
│   │   ├── base.py             # Abstract LLM provider base class
│   │   └── gemini.py           # Google Gemini API provider (google-genai)
│   │
│   ├── agents/                 # LangGraph Agentic Workflows
│   │   ├── state.py            # AgentState TypedDict dictionary
│   │   ├── planner.py          # Operations task decomposition planner node
│   │   ├── ops_agent.py        # LangGraph Ops Agent StateGraph implementation
│   │   ├── supervisor.py       # Multi-Agent Supervisor planner, router & synthesizer
│   │   ├── retrieval_agent.py  # Specialist agent: Knowledge base search
│   │   ├── data_analysis_agent.py # Specialist agent: SQL & Pandas metrics
│   │   ├── finops_agent.py     # Specialist agent: Cloud cost audit & optimization
│   │   ├── report_agent.py     # Specialist agent: Multi-format report compiler
│   │   ├── mcp_agent.py        # Specialist agent: MCP workflow controller
│   │   └── graphs.py           # LangGraph graph compilation & builder
│   │
│   ├── tools/                  # Centralized Operations Tool Registry
│   │   ├── registry.py         # Central tool registry, parameter inspector & exception catcher
│   │   ├── incident_tool.py    # SQLite incident retrieval tool
│   │   ├── ticket_tool.py      # Support ticket retrieval tool
│   │   ├── analytics_tool.py   # Cloud cost & resource data tools
│   │   ├── analysis_tools.py   # Deterministic Pandas statistical tools
│   │   ├── data_tools.py       # Generic database query tool
│   │   ├── knowledge_tool.py   # Vector store policy retrieval tool
│   │   ├── report_tool.py      # PDF, DOCX, Excel report generators
│   │   └── output_tools.py     # Markdown, Table, JSON, CSV output formatters
│   │
│   ├── mcp/                    # Model Context Protocol Implementation
│   │   ├── __init__.py         # MCP package initializer
│   │   ├── document_server.py  # Document server & policy diff comparator (AI + text fallback)
│   │   ├── website_connector.py # Client website scraper & Excel exporter
│   │   ├── github_connector.py  # GitHub developer ecosystem analyzer & comparator
│   │   │
│   │   ├── client/             # MCP Client Adapters
│   │   │   ├── website_mcp_client.py   # Website connector MCP client
│   │   │   ├── github_mcp_client.py    # GitHub analyzer MCP client
│   │   │   └── report_mcp_client.py    # Report conversion MCP client (stdio transport)
│   │   │
│   │   └── servers/            # Standalone MCP Subprocess Servers
│   │       ├── website_connector/      # Website scraper MCP server
│   │       ├── github_analyzer/        # GitHub analysis MCP server
│   │       └── report_conversion/      # Report format conversion MCP server
│   │           ├── server.py           # MCP server entry point (stdio)
│   │           ├── tools/
│   │           │   └── conversion_tools.py  # convert_report_format tool handler
│   │           └── services/
│   │               └── cloudconvert_service.py  # CloudConvert API + local fallback engine
│   │
│   ├── database/               # Relational Database Layer
│   │   ├── database.py         # SQLAlchemy engine & session factory
│   │   ├── models.py           # ORM models (Incidents, Tickets, Costs, Resources, AgentRuns, AuditLogs)
│   │   └── seed.py             # Synthetic dataset CSV generator & DB seeder
│   │
│   ├── evaluation/             # Quality Benchmarking
│   │   ├── dataset.json        # Evaluation test questions & ground truth
│   │   ├── baseline_results.json    # Initial RAG evaluation results
│   │   ├── optimized_results.json   # Post-optimization RAG evaluation results
│   │   └── ragas_evaluation.py      # Faithfulness/Relevance/Precision/Recall runner
│   │
│   └── reports/                # Storage for generated PDF, Word, Excel, and converted files
│                               # (gitignored — populated at runtime)
│
├── data/                       # Local Data Storage (created on boot)
│   ├── chroma/                 # Persistent ChromaDB vector index files
│   └── enterprise.db           # SQLite database file
│
├── knowledge_base/             # Drop enterprise files here (HR/, IT/, Compliance/)
└── datasets/                   # Generated operational CSV files (incidents, tickets, costs, resources)
```

---

## 📡 REST API Endpoint Reference

### System & Health Endpoints
- `GET /api/health`
  - **Returns**: Status (`healthy`), Gemini API configuration check (`active`/`missing`), ChromaDB connectivity status, and total indexed vector chunk count.

### Phase 1: RAG Knowledge Assistant Endpoints
- `POST /api/chat`
  - **Payload**: `{"message": "string", "department": "All|IT|HR|Compliance", "doc_type": "All|policy|guide|SOP"}`
  - **Returns**: Answer string, list of citations (`file_name`, `page`), and expandable retrieved text chunks.
- `GET /api/documents`
  - **Returns**: List of physical files in `knowledge_base/`, relative paths, file sizes, department tags, document types, and vector indexing status (`chunks_count`).
- `POST /api/documents/ingest`
  - **Returns**: Triggers parsing and vector store indexing for all documents in `knowledge_base/`.

### Phase 2 & 3: Agentic Operations Endpoints
- `POST /api/agents/execute`
  - **Payload**: `{"message": "string", "agent_type": "ops_agent"}`
  - **Returns**: `run_id`, status, generated plan steps, executed tool calls, observations, final synthesized answer, and step execution logs.
- `POST /api/multi-agent/execute`
  - **Payload**: `{"message": "string"}`
  - **Returns**: Supervisor execution result including `supervisor_plan`, `agents_used`, outputs per specialist agent, aggregated metrics, findings, recommendations, generated report files, and grounded executive answer.
- `POST /api/agents/run`
  - **Payload**: `{"agent_type": "ops_agent|incident|multi-agent", "user_request": "string"}`
  - **Returns**: Generic agent execution dispatcher.
- `POST /api/agents/approve`
  - **Payload**: `{"run_id": "string", "approve": true|false}`
  - **Returns**: Resumes a paused agent execution awaiting Human-in-the-Loop decision.

### Phase 4: Model Context Protocol (MCP) Endpoints
- `POST /api/mcp/execute`
  - **Payload**: `{"message": "string"}`
  - **Returns**: MCP routing result (`selected_tool`, matching documents, extracted answer, and sources).
- `POST /api/mcp/client-website`
  - **Payload**: `{"client_name": "Microsoft|IBM|TCS|Infosys|Wipro|Accenture"}`
  - **Returns**: Parsed client website overview, key business offerings, core services, and AI summary.
- `POST /api/mcp/export-client-excel`
  - **Payload**: `{"client_name": "Microsoft|IBM|TCS|Infosys|Wipro|Accenture"}`
  - **Returns**: Generates styled `.xlsx` file and returns file name, download path, and rows exported.
- `GET /api/mcp/clients`
  - **Returns**: List of registered enterprise clients.
- `GET /api/mcp/tools`
  - **Returns**: Combined tool definitions discovered across MCP servers.
- `GET /api/mcp/github/clients`
  - **Returns**: List of registered GitHub client organizations.
- `POST /api/mcp/github/analyze`
  - **Payload**: `{"client_name": "Microsoft|Google|IBM|Netflix|HashiCorp", "top_n": 10}`
  - **Returns**: GitHub organization audit, public repos, language distribution, open-source maturity rating, and active innovation areas.
- `POST /api/mcp/github/compare`
  - **Payload**: `{"client_names": ["Microsoft", "Google"], "top_n": 10}`
  - **Returns**: Side-by-side developer ecosystem comparison matrix.
- `POST /api/mcp/github/export`
  - **Payload**: `{"client_name": "Microsoft", "analysis_data": {...}, "format_type": "pdf|docx|xlsx"}`
  - **Returns**: Exports GitHub analysis report file.

### Reports & CloudConvert Conversion Endpoints
- `GET /api/reports`
  - **Returns**: List of all generated PDF, Word, and Excel report files available for download, sorted newest first.
- `GET /api/reports/mcp/tools`
  - **Returns**: Introspects and returns tool schemas exposed by the Report Conversion MCP Server.
- `POST /api/reports/{filename}/convert`
  - **Payload**: `{"target_format": "docx|txt|xlsx|csv|html"}`
  - **Flow**: FastAPI → `ReportMCPClient` (stdio) → `ReportConversionMCPServer` (subprocess) → `CloudConvertService` (API or local fallback)
  - **Returns**: `status`, `original_file`, `converted_file`, `target_format`, `file_path`, `download_url`, `message`
  - **Security**: Path traversal protection — only files inside `backend/reports/` can be converted.

### Phase 5: System Evaluation Endpoints
- `POST /api/evaluation/run`
  - **Returns**: Benchmarks current system performance against `dataset.json`, generating scores for Faithfulness, Relevance, Precision, and Recall.

---

## ⚡ Quick Start & Installation

### 1. Prerequisites
- **Python 3.10+** installed
- A **Google Gemini API Key** (free tier available at [ai.google.dev](https://ai.google.dev/))
- *(Optional)* A **CloudConvert API Key** for high-fidelity report format conversions ([cloudconvert.com](https://cloudconvert.com/) — free sandbox available)

### 2. Repository Setup

```bash
git clone https://github.com/yayatipatil/Enterprise-AI-Operations-Copilot.git
cd Enterprise-AI-Operations-Copilot

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Setup

Create `.env` from `.env.example`:

```bash
cp .env.example .env
```

Edit `.env` to configure your API keys and settings:

```env
# ── Required ─────────────────────────────────────
GEMINI_API_KEY=your_actual_gemini_api_key_here
GEMINI_MODEL=gemini-flash-lite-latest

# ── Server ───────────────────────────────────────
HOST=127.0.0.1
PORT=8000
LOG_LEVEL=info

# ── RAG Settings ─────────────────────────────────
CHUNK_SIZE=600
CHUNK_OVERLAP=120
RETRIEVAL_TOP_K=5

# ── Database Paths ────────────────────────────────
DATABASE_URL=sqlite:///./data/enterprise.db
CHROMA_DB_PATH=./data/chroma

# ── CloudConvert (Optional) ───────────────────────
# Get a free API key at https://cloudconvert.com/
# If left blank or set to placeholder, local conversion fallback is used automatically.
CLOUDCONVERT_API_KEY=your_cloudconvert_api_key_here
```

> **Note on CloudConvert:** If `CLOUDCONVERT_API_KEY` is not set or is set to a placeholder value, the system automatically falls back to a fully local conversion engine (PyMuPDF + python-docx + openpyxl + pandas). No functionality is lost — all five output formats (DOCX, TXT, XLSX, CSV, HTML) remain available.

### 4. Launch System

Execute the one-line setup and startup launcher:

```bash
python run.py
```

This single command automatically:
1. Creates local data folders (`data/`, `data/chroma/`, `backend/reports/`).
2. Generates synthetic datasets (`datasets/incidents.csv`, `tickets.csv`, `cloud_costs.csv`, `cloud_resources.csv`).
3. Seeds SQLite tables (`enterprise.db`).
4. Boots the FastAPI backend server with Uvicorn at **`http://127.0.0.1:8000`**.

Open your browser and navigate to **[http://127.0.0.1:8000](http://127.0.0.1:8000)**.

---

## 📋 Comprehensive Usage Guide

### 1. Knowledge Base Document Ingestion

Drop any PDF, Word, Markdown, or Text files into `knowledge_base/`:
```
knowledge_base/
├── HR/
│   └── employee_onboarding_guide.pdf
├── IT/
│   └── sop_incident_escalation.pdf
└── Compliance/
    └── data_privacy_policy.docx
```
Then navigate to **RAG Knowledge Assistant** in the UI and click **Sync Knowledge Base**, or call:
```bash
curl -X POST http://127.0.0.1:8000/api/documents/ingest
```

### 2. Operational Agent Queries
Navigate to **Agent Operations** tab and submit queries such as:
- *"What is the P1 incident escalation procedure, and how many P1 incidents occurred last month?"*
- *"Analyze support ticket resolution times across all categories and identify top recurring issues."*
- *"Generate a PDF operational summary report of open S1 incidents."*

### 3. Multi-Agent Audit Queries
Navigate to **Multi-Agent Analysis** tab and execute collaborative audits:
- *"Perform a comprehensive cloud FinOps cost audit, identify idle resources, calculate monthly waste, and recommend cost optimizations."*
- *"Cross-reference open incident SLAs against IT compliance policies and compile a formal Word report."*

### 4. MCP Connectors & Developer Ecosystem Audits
Navigate to **Developer Ecosystem** or **MCP Document Server** tabs:
- *"Analyze Microsoft's website and export business offerings to Excel."*
- *"Compare Microsoft and Google GitHub developer ecosystems side by side."*
- *"Compare Leave Policy 2024 and Leave Policy 2025 to find added and removed provisions."*

### 5. Report Conversion via CloudConvert MCP
After any agent generates a PDF report (visible in the **Reports Archive**):
1. Select the PDF report in the UI.
2. Choose your target format: **DOCX**, **TXT**, **XLSX**, **CSV**, or **HTML**.
3. Click **Convert** — the system invokes the Report Conversion MCP Server via stdio transport.
4. If `CLOUDCONVERT_API_KEY` is configured, conversion uses the CloudConvert API for high-fidelity output.
5. If no key is set, the local PyMuPDF/python-docx/openpyxl engine runs automatically.
6. The converted file is saved to `backend/reports/` and immediately available for download.

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

<div align="center">

**Built with ❤️ by [Yayati Patil](https://github.com/yayatipatil)**

*⭐ Star this repository if you find it useful!*

</div>
