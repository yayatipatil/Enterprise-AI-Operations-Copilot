/**
 * API client for communicating with FastAPI backend
 */
const API_BASE = '/api';

const api = {
    // Health and server status
    async getHealth() {
        try {
            const res = await fetch(`${API_BASE}/health`);
            if (!res.ok) throw new Error(`HTTP error ${res.status}`);
            return await res.json();
        } catch (err) {
            console.error('Failed to get server health:', err);
            return { status: 'offline', gemini_api_configured: false, chromadb_connected: false, indexed_chunks: 0 };
        }
    },

    // RAG Chat assistant
    async sendChat(message, department = 'All', docType = 'All') {
        const res = await fetch(`${API_BASE}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message, department, doc_type: docType })
        });
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || `Server returned error ${res.status}`);
        }
        return await res.json();
    },

    // Document management
    async getDocuments() {
        const res = await fetch(`${API_BASE}/documents`);
        if (!res.ok) throw new Error('Failed to load documents listing.');
        return await res.json();
    },

    async triggerIngestion() {
        const res = await fetch(`${API_BASE}/documents/ingest`, {
            method: 'POST'
        });
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || 'Ingestion execution failed.');
        }
        return await res.json();
    },

    // Phase 2 Agent Execution API
    async executeOpsAgent(message) {
        const res = await fetch(`${API_BASE}/agents/execute`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message })
        });
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || 'Failed to execute operations agent task.');
        }
        return await res.json();
    },

    // Phase 3 Multi-Agent Execution API
    async executeMultiAgent(message) {
        const res = await fetch(`${API_BASE}/multi-agent/execute`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message })
        });
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || 'Failed to execute multi-agent task.');
        }
        return await res.json();
    },

    // Phase 4 MCP Execution API
    async executeMCPTask(message) {
        const res = await fetch(`${API_BASE}/mcp/execute`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message })
        });
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || 'Failed to execute MCP tool request.');
        }
        return await res.json();
    },

    // Phase 4 Client Website & Excel Export APIs
    async getClients() {
        const res = await fetch(`${API_BASE}/mcp/clients`);
        if (!res.ok) throw new Error('Failed to load registered enterprise clients.');
        return await res.json();
    },

    async getClientWebsite(clientName) {
        const res = await fetch(`${API_BASE}/mcp/client-website`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ client_name: clientName })
        });
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || `Failed to fetch website info for ${clientName}.`);
        }
        return await res.json();
    },

    async exportClientExcel(clientName) {
        const res = await fetch(`${API_BASE}/mcp/export-client-excel`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ client_name: clientName })
        });
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || `Failed to export Excel report for ${clientName}.`);
        }
        return await res.json();
    },

    // Phase 4 MCP Developer Ecosystem Analyzer (GitHub) APIs
    async getGithubClients() {
        const res = await fetch(`${API_BASE}/mcp/github/clients`);
        if (!res.ok) throw new Error('Failed to load registered GitHub clients.');
        return await res.json();
    },

    async analyzeGithub(clientName, topN = 10) {
        const res = await fetch(`${API_BASE}/mcp/github/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ client_name: clientName, top_n: topN })
        });
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || `GitHub analysis failed for ${clientName}.`);
        }
        return await res.json();
    },

    async compareGithub(clientNames, topN = 10) {
        const res = await fetch(`${API_BASE}/mcp/github/compare`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ client_names: clientNames, top_n: topN })
        });
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || 'GitHub multi-client comparison failed.');
        }
        return await res.json();
    },

    async exportGithubReport(clientName, analysisData, formatType = 'pdf') {
        const res = await fetch(`${API_BASE}/mcp/github/export`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ client_name: clientName, analysis_data: analysisData, format_type: formatType })
        });
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || 'Failed to export GitHub analysis report.');
        }
        return await res.json();
    },


    // Agent workflows (legacy & multi-agent)
    async runAgent(agentType, userRequest) {
        if (agentType === 'multi-agent') {
            return await this.executeMultiAgent(userRequest);
        }
        if (agentType === 'ops' || agentType === 'ops_agent' || agentType === 'incident') {
            return await this.executeOpsAgent(userRequest);
        }
        const res = await fetch(`${API_BASE}/agents/run`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ agent_type: agentType, user_request: userRequest })
        });
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || 'Failed to trigger agent workflow.');
        }
        return await res.json();
    },

    async submitApproval(runId, approve, details = {}) {
        const res = await fetch(`${API_BASE}/agents/approve`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ run_id: runId, approve, details })
        });
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || 'Failed to transmit approval decision.');
        }
        return await res.json();
    },

    // Reports fetcher & MCP conversion
    async getReports() {
        const res = await fetch(`${API_BASE}/reports`);
        if (!res.ok) throw new Error('Failed to fetch reports listing.');
        return await res.json();
    },

    async convertReport(fileName, targetFormat) {
        const res = await fetch(`${API_BASE}/reports/${encodeURIComponent(fileName)}/convert`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ target_format: targetFormat })
        });
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || `Conversion failed for ${fileName}.`);
        }
        return await res.json();
    },

    async getReportMCPTools() {
        const res = await fetch(`${API_BASE}/reports/mcp/tools`);
        if (!res.ok) throw new Error('Failed to discover MCP report tools.');
        return await res.json();
    },

    // RAGAS Evaluation
    async getEvaluationDataset() {
        const res = await fetch(`${API_BASE}/evaluation/dataset`);
        if (!res.ok) throw new Error('Failed to load evaluation dataset.');
        return await res.json();
    },

    async runEvaluation() {
        const res = await fetch(`${API_BASE}/evaluation/run`, {
            method: 'POST'
        });
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || 'RAGAS evaluation execution failed.');
        }
        return await res.json();
    }
};
