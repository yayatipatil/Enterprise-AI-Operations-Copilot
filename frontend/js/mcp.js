/**
 * Phase 4 MCP Integration UI Module
 */

document.addEventListener('DOMContentLoaded', () => {
    loadClientDropdown();
});

async function loadClientDropdown() {
    const select = document.getElementById('client-select');
    if (!select) return;

    try {
        const data = await api.getClients();
        const clients = data.clients || [];

        if (clients.length === 0) {
            select.innerHTML = '<option value="">No clients found in registry</option>';
            return;
        }

        select.innerHTML = clients.map(c => 
            `<option value="${escapeHtml(c.client_name)}">${escapeHtml(c.client_name)} (${escapeHtml(c.industry)}) - ${escapeHtml(c.website_url)}</option>`
        ).join('');
    } catch (err) {
        console.error('Failed to load registered clients dropdown:', err);
        select.innerHTML = '<option value="Microsoft">Microsoft (Technology)</option><option value="IBM">IBM (Technology)</option><option value="Infosys">Infosys (IT Services)</option><option value="Wipro">Wipro (IT Services)</option>';
    }
}

function setMCPPresetPrompt(text) {
    const input = document.getElementById('mcp-input');
    if (input) {
        input.value = text;
    }
}

async function analyzeClientWebsite() {
    const select = document.getElementById('client-select');
    const btn = document.getElementById('btn-analyze-client');
    const preview = document.getElementById('mcp-results-preview');

    if (!select || !btn || !preview) return;

    const clientName = select.value.trim();
    if (!clientName) {
        showToast('Please select a registered enterprise client.', 'warning');
        return;
    }

    btn.disabled = true;
    btn.innerHTML = '⌛ Fetching Website...';

    preview.innerHTML = `
        <div class="card" style="text-align: center; padding: 3rem 1.5rem;">
            <div class="spinner" style="margin: 0 auto 1rem auto; width: 2.5rem; height: 2.5rem; border: 3px solid rgba(255,255,255,0.1); border-top-color: var(--accent-blue); border-radius: 50%; animation: spin 1s linear infinite;"></div>
            <div style="font-weight: bold; font-size: 1.1rem; color: var(--text-primary);">Invoking MCP Website Connector for ${escapeHtml(clientName)}...</div>
            <div style="font-size: 0.85rem; color: var(--text-secondary); margin-top: 0.5rem;">Fetching public homepage, sanitizing content, and extracting structured insights via Gemini...</div>
        </div>
    `;

    try {
        const data = await api.getClientWebsite(clientName);
        renderClientWebsiteResults(data);
        showToast(`Successfully analyzed ${clientName} website!`, 'success');
    } catch (err) {
        console.error('Website analysis error:', err);
        preview.innerHTML = `
            <div class="card" style="border-left: 4px solid var(--accent-red);">
                <h3 style="color: var(--accent-red); margin-bottom: 0.5rem;">Website Analysis Error</h3>
                <p>${escapeHtml(err.message || 'Failed to fetch or parse client website.')}</p>
            </div>
        `;
        showToast(`Website Error: ${err.message}`, 'error');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '🌐 Analyze Website';
    }
}

async function exportClientExcel() {
    const select = document.getElementById('client-select');
    const btn = document.getElementById('btn-export-excel');
    const preview = document.getElementById('mcp-results-preview');

    if (!select || !btn || !preview) return;

    const clientName = select.value.trim();
    if (!clientName) {
        showToast('Please select a registered enterprise client.', 'warning');
        return;
    }

    btn.disabled = true;
    btn.innerHTML = '⌛ Generating Excel...';

    try {
        const data = await api.exportClientExcel(clientName);
        
        preview.innerHTML = `
            <div class="card" style="border-left: 4px solid var(--accent-green); margin-top: 1rem;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                    <div>
                        <h3 style="color: var(--accent-green); font-size: 1.2rem; font-family: var(--font-heading);">📊 Excel Export Completed Successfully</h3>
                        <div style="font-size: 0.85rem; color: var(--text-secondary); margin-top: 0.25rem;">
                            Exported <strong>${data.rows_exported} rows</strong> of structured business data using openpyxl.
                        </div>
                    </div>
                    <a href="${data.download_path}" download class="btn btn-primary" style="text-decoration: none; display: inline-flex; align-items: center; gap: 0.5rem;">
                        ⬇️ Download ${escapeHtml(data.file_name)}
                    </a>
                </div>
                <div style="background: var(--bg-primary); padding: 1rem; border-radius: 6px; font-size: 0.9rem; color: var(--text-primary); border: 1px solid var(--border-color);">
                    <div><strong>File Name:</strong> ${escapeHtml(data.file_name)}</div>
                    <div><strong>Rows Exported:</strong> ${data.rows_exported}</div>
                    <div><strong>Status:</strong> ${escapeHtml(data.status)}</div>
                    <div style="margin-top: 0.5rem;"><a href="${data.download_path}" download style="color: var(--accent-blue); font-weight: bold;">Click here to download file</a></div>
                </div>
            </div>
        `;

        showToast(`Exported ${data.rows_exported} rows to ${data.file_name}!`, 'success');
    } catch (err) {
        console.error('Excel export error:', err);
        showToast(`Excel Export Error: ${err.message}`, 'error');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '📊 Export to Excel';
    }
}

function renderClientWebsiteResults(data) {
    const preview = document.getElementById('mcp-results-preview');
    if (!preview) return;

    const cName = data.client_name || 'Enterprise Client';
    const website = data.website || data.source || '#';
    const summary = data.summary || 'Summary unavailable.';
    const services = data.services || [];

    let servicesHtml = '';
    if (Array.isArray(services) && services.length > 0) {
        servicesHtml = `
            <div style="margin-bottom: 1.25rem;">
                <div style="font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-secondary); margin-bottom: 0.5rem; font-weight: bold;">
                    💼 Identifiable Core Services
                </div>
                <div style="display: flex; flex-wrap: wrap; gap: 0.5rem;">
                    ${services.map(s => `
                        <span class="badge" style="background: rgba(59, 130, 246, 0.15); color: var(--accent-blue); padding: 0.4rem 0.75rem; font-size: 0.85rem;">
                            ✦ ${escapeHtml(s)}
                        </span>
                    `).join('')}
                </div>
            </div>
        `;
    }

    preview.innerHTML = `
        <div class="card" style="margin-top: 1rem;">
            <!-- Header bar with export button -->
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.25rem; padding-bottom: 0.75rem; border-bottom: 1px solid var(--border-color);">
                <div>
                    <h2 style="font-family: var(--font-heading); font-size: 1.3rem; color: var(--text-primary); margin: 0;">🏢 ${escapeHtml(cName)}</h2>
                    <a href="${escapeHtml(website)}" target="_blank" style="color: var(--accent-blue); font-size: 0.85rem; text-decoration: underline;">🔗 ${escapeHtml(website)}</a>
                </div>
                <button class="btn btn-success btn-sm" onclick="exportClientExcel()">📊 Export to Excel</button>
            </div>

            <!-- Identified Services -->
            ${servicesHtml}

            <!-- AI Summary -->
            <div>
                <div style="font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-secondary); margin-bottom: 0.5rem; font-weight: bold;">
                    💡 AI-Generated Business Summary
                </div>
                <div class="markdown-body" style="background: var(--bg-primary); padding: 1.25rem; border-radius: 8px; line-height: 1.6; font-size: 0.95rem; color: var(--text-primary); border: 1px solid var(--border-color);">
                    ${formatMarkdown(summary)}
                </div>
            </div>
        </div>
    `;
}

async function runMCPTask() {
    const input = document.getElementById('mcp-input');
    const btn = document.getElementById('btn-run-mcp');
    const preview = document.getElementById('mcp-results-preview');

    if (!input || !btn || !preview) return;

    const message = input.value.trim();
    if (!message) {
        showToast('Please enter a request or select a preset.', 'warning');
        return;
    }

    btn.disabled = true;
    btn.innerHTML = '⌛ Executing MCP Workflow...';

    preview.innerHTML = `
        <div class="card" style="text-align: center; padding: 3rem 1.5rem;">
            <div class="spinner" style="margin: 0 auto 1rem auto; width: 2.5rem; height: 2.5rem; border: 3px solid rgba(255,255,255,0.1); border-top-color: var(--accent-blue); border-radius: 50%; animation: spin 1s linear infinite;"></div>
            <div style="font-weight: bold; font-size: 1.1rem; color: var(--text-primary);">Executing MCP Tool Workflow...</div>
            <div style="font-size: 0.85rem; color: var(--text-secondary); margin-top: 0.5rem;">Evaluating query requirements & executing MCP tools...</div>
        </div>
    `;

    try {
        const data = await api.executeMCPTask(message);
        renderMCPResults(data, message);
        showToast('MCP execution completed successfully!', 'success');
    } catch (err) {
        console.error('MCP execution error:', err);
        preview.innerHTML = `
            <div class="card" style="border-left: 4px solid var(--accent-red);">
                <h3 style="color: var(--accent-red); margin-bottom: 0.5rem;">Execution Error</h3>
                <p>${escapeHtml(err.message || 'Failed to execute MCP operation.')}</p>
            </div>
        `;
        showToast(`MCP Error: ${err.message}`, 'error');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '⚡ Execute MCP Workflow';
    }
}

function renderMCPResults(data, userRequest) {
    const preview = document.getElementById('mcp-results-preview');
    if (!preview) return;

    const docs = data.documents || [];
    const sources = data.sources || [];
    const answer = data.answer || 'No response generated.';
    const genFile = data.generated_file;

    let docsHtml = '';
    if (docs.length > 0) {
        docsHtml = `
            <div style="margin-bottom: 1.5rem;">
                <div style="font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-secondary); margin-bottom: 0.5rem; font-weight: bold;">
                    📁 Retrieved Item(s) (${docs.length})
                </div>
                <div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 0.75rem;">
                    ${docs.map(d => `
                        <div style="background: var(--bg-primary); border: 1px solid var(--border-color); border-radius: 8px; padding: 0.75rem; display: flex; flex-direction: column; gap: 0.25rem;">
                            <div style="font-weight: bold; color: var(--text-primary); word-break: break-all; font-size: 0.9rem;">📄 ${escapeHtml(d.filename || d.file_name || 'Item')}</div>
                            <div style="font-size: 0.75rem; color: var(--text-secondary);">
                                <span class="badge" style="background: rgba(59, 130, 246, 0.15); color: var(--accent-blue);">${escapeHtml(d.department || 'General')}</span>
                                <span class="badge" style="background: rgba(168, 85, 247, 0.15); color: var(--accent-indigo);">${escapeHtml(d.document_type || 'file')}</span>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    }

    let downloadHtml = '';
    if (genFile) {
        downloadHtml = `
            <div style="margin-bottom: 1.25rem; padding: 1rem; background: rgba(16, 185, 129, 0.1); border: 1px solid var(--accent-green); border-radius: 8px; display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <div style="font-weight: bold; color: var(--accent-green);">📊 Excel File Generated</div>
                    <div style="font-size: 0.85rem; color: var(--text-secondary);">${escapeHtml(genFile.filename)} (${genFile.rows_exported} rows exported)</div>
                </div>
                <a href="${genFile.download_path}" download class="btn btn-success btn-sm">⬇️ Download Excel File</a>
            </div>
        `;
    }

    let sourcesHtml = '';
    if (sources.length > 0) {
        sourcesHtml = `
            <div style="margin-top: 1.5rem; padding-top: 1rem; border-top: 1px solid var(--border-color);">
                <div style="font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-secondary); margin-bottom: 0.5rem; font-weight: bold;">
                    📌 Sources & References
                </div>
                <div style="display: flex; flex-wrap: wrap; gap: 0.5rem;">
                    ${sources.map(s => `
                        <span class="badge" style="background: var(--bg-primary); border: 1px solid var(--border-color); color: var(--text-primary); font-size: 0.8rem; padding: 0.35rem 0.65rem;">
                            📚 ${escapeHtml(s.file_name || s.filename || 'Source')} ${s.page ? '(Page ' + s.page + ')' : ''}
                        </span>
                    `).join('')}
                </div>
            </div>
        `;
    }

    preview.innerHTML = `
        <div class="card" style="margin-top: 1rem;">
            <div style="margin-bottom: 1.25rem; padding: 0.75rem 1rem; background: var(--bg-primary); border-left: 4px solid var(--accent-blue); border: 1px solid var(--border-color); border-left-width: 4px; border-radius: 6px;">
                <div style="font-size: 0.75rem; text-transform: uppercase; color: var(--text-secondary); font-weight: bold; margin-bottom: 0.25rem;">User Request</div>
                <div style="font-size: 0.95rem; color: var(--text-primary); font-weight: 500;">${escapeHtml(userRequest)}</div>
            </div>

            ${downloadHtml}
            ${docsHtml}

            <div style="margin-bottom: 1rem;">
                <div style="font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-secondary); margin-bottom: 0.5rem; font-weight: bold;">
                    💡 Output Result
                </div>
                <div class="markdown-body" style="background: var(--bg-primary); padding: 1.25rem; border-radius: 8px; line-height: 1.6; font-size: 0.95rem; color: var(--text-primary); border: 1px solid var(--border-color);">
                    ${formatMarkdown(answer)}
                </div>
            </div>

            ${sourcesHtml}
        </div>
    `;
}

function escapeHtml(str) {
    if (!str) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

function formatMarkdown(text) {
    if (!text) return '';
    let html = escapeHtml(text);

    html = html.replace(/^### (.*$)/gim, '<h3 style="font-size: 1.05rem; color: var(--accent-blue); margin-top: 1rem; margin-bottom: 0.5rem; font-weight: 600;">$1</h3>');
    html = html.replace(/^## (.*$)/gim, '<h2 style="font-size: 1.2rem; color: var(--accent-blue); margin-top: 1.25rem; margin-bottom: 0.5rem; font-weight: 600;">$1</h2>');
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong style="color: var(--text-primary); font-weight: 600;">$1</strong>');
    html = html.replace(/`(.*?)`/g, '<code style="background: rgba(0,0,0,0.05); color: var(--accent-indigo); padding: 2px 6px; border-radius: 4px; font-family: monospace; font-size: 0.85em;">$1</code>');
    html = html.replace(/^\- (.*$)/gim, '<li style="margin-left: 1.25rem; list-style-type: disc; color: var(--text-primary);">$1</li>');
    html = html.replace(/\n\n/g, '<br><br>');

    return html;
}
