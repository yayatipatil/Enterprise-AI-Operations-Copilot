/**
 * MCP Developer Ecosystem Analyzer (GitHub Integration) UI Coordinator
 */

let lastGithubAnalysisData = null;

async function loadGithubClientsDropdown() {
    const select = document.getElementById('github-client-select');
    if (!select) return;

    try {
        const data = await api.getGithubClients();
        const clients = data.clients || [];

        select.innerHTML = '';
        clients.forEach(c => {
            const opt = document.createElement('option');
            opt.value = c.client_name;
            opt.textContent = `${c.client_name} (@${c.github_organization})`;
            select.appendChild(opt);
        });

        // Set default selection
        if (select.options.length > 0) {
            select.options[0].selected = true;
        }
    } catch (err) {
        console.error('Error loading GitHub clients:', err);
        showToast('Error', 'Failed to load GitHub client registry.', 'error');
    }
}

async function analyzeSingleGithub() {
    const select = document.getElementById('github-client-select');
    const preview = document.getElementById('github-results-preview');
    if (!select || !preview) return;

    const selectedOptions = Array.from(select.selectedOptions).map(opt => opt.value);
    if (selectedOptions.length === 0) {
        showToast('Selection Required', 'Please select a client organization to analyze.', 'warning');
        return;
    }

    // If multiple options selected, route to comparison automatically or take first
    const clientName = selectedOptions[0];

    preview.innerHTML = `
        <div style="text-align: center; padding: 2.5rem 0;">
            <div class="spinner" style="margin: 0 auto 1rem auto;"></div>
            <div style="color: var(--accent-blue); font-weight: bold;">Connecting via MCP to GitHub REST API...</div>
            <div style="font-size: 0.85rem; color: var(--text-secondary); margin-top: 0.35rem;">Analyzing top repositories, programming languages, and generating Gemini technical insights for <strong>${clientName}</strong>...</div>
        </div>
    `;

    try {
        const result = await api.analyzeGithub(clientName, 10);
        lastGithubAnalysisData = result;
        renderSingleGithubResults(result);
        showToast('Analysis Complete', `Successfully analyzed GitHub ecosystem for ${clientName}.`, 'success');
    } catch (err) {
        console.error('GitHub analysis error:', err);
        preview.innerHTML = `
            <div style="color: var(--accent-red); padding: 1.5rem; text-align: center;">
                ❌ <strong>GitHub Analysis Failed:</strong> ${err.message}
            </div>
        `;
        showToast('Analysis Failed', err.message, 'error');
    }
}

async function compareGithubClients() {
    const select = document.getElementById('github-client-select');
    const preview = document.getElementById('github-results-preview');
    if (!select || !preview) return;

    const selectedOptions = Array.from(select.selectedOptions).map(opt => opt.value);
    
    // If only 1 selected in UI, auto select top 3 for comparison comparison demonstration
    let clientNames = selectedOptions;
    if (clientNames.length < 2) {
        clientNames = ['Microsoft', 'Google', 'Red Hat'];
    }

    preview.innerHTML = `
        <div style="text-align: center; padding: 2.5rem 0;">
            <div class="spinner" style="margin: 0 auto 1rem auto;"></div>
            <div style="color: var(--accent-purple, #8b5cf6); font-weight: bold;">Executing MCP Multi-Client GitHub Comparison...</div>
            <div style="font-size: 0.85rem; color: var(--text-secondary); margin-top: 0.35rem;">Comparing open-source footprints for <strong>${clientNames.join(', ')}</strong>...</div>
        </div>
    `;

    try {
        const result = await api.compareGithub(clientNames, 10);
        lastGithubAnalysisData = result;
        renderGithubComparisonResults(result);
        showToast('Comparison Complete', `Multi-client comparison generated for ${clientNames.length} organizations.`, 'success');
    } catch (err) {
        console.error('GitHub comparison error:', err);
        preview.innerHTML = `
            <div style="color: var(--accent-red); padding: 1.5rem; text-align: center;">
                ❌ <strong>GitHub Comparison Failed:</strong> ${err.message}
            </div>
        `;
        showToast('Comparison Failed', err.message, 'error');
    }
}

function renderSingleGithubResults(data) {
    const preview = document.getElementById('github-results-preview');
    if (!preview) return;

    const org = data.organization || {};
    const ana = data.gemini_analysis || {};
    const repos = data.repositories || [];
    const langs = data.language_statistics || [];
    const act = data.activity_summary || {};
    const maturity = ana.open_source_maturity || { rating: 'Enterprise Leader', reasoning: '' };

    let langsHtml = langs.map(l => `
        <div style="margin-bottom: 0.6rem;">
            <div style="display: flex; justify-content: space-between; font-size: 0.85rem; margin-bottom: 0.25rem;">
                <span style="font-weight: bold; color: var(--text-primary);">${l.language}</span>
                <span style="color: var(--text-secondary);">${l.repository_count} repos (${l.percentage}%)</span>
            </div>
            <div style="width: 100%; height: 6px; background: var(--bg-tertiary); border-radius: 3px; overflow: hidden;">
                <div style="width: ${l.percentage}%; height: 100%; background: var(--accent-blue);"></div>
            </div>
        </div>
    `).join('');

    let techTagsHtml = (act.detected_technologies || []).map(t => 
        `<span class="badge" style="background: rgba(59, 130, 246, 0.15); color: var(--accent-blue); border: 1px solid rgba(59, 130, 246, 0.3); margin: 0.2rem; font-size: 0.8rem; padding: 0.3rem 0.6rem;">${t}</span>`
    ).join('');

    let reposRows = repos.slice(0, 6).map(r => `
        <tr>
            <td style="font-weight: bold; color: var(--accent-blue);">${r.name}</td>
            <td><span class="badge" style="font-size: 0.75rem;">${r.primary_language}</span></td>
            <td>⭐ ${r.stars.toLocaleString()}</td>
            <td>🍴 ${r.forks.toLocaleString()}</td>
            <td style="font-size: 0.8rem; color: var(--text-secondary);">${r.description || 'N/A'}</td>
        </tr>
    `).join('');

    let innovHtml = (ana.innovation_areas || []).map(i => `<li>${i}</li>`).join('');
    let collabHtml = (ana.collaboration_opportunities || []).map(c => `<li>${c}</li>`).join('');

    preview.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.25rem; flex-wrap: wrap; gap: 0.75rem;">
            <div>
                <h2 style="font-family: var(--font-heading); font-size: 1.4rem; color: var(--text-primary); font-weight: bold;">
                    🐙 ${data.client_name} Developer Ecosystem
                </h2>
                <span style="color: var(--text-secondary); font-size: 0.85rem;">
                    GitHub Org: <strong>@${org.github_organization}</strong> | Website: <a href="${org.company_website}" target="_blank" style="color: var(--accent-blue);">${org.company_website}</a>
                </span>
            </div>
            
            <!-- Export Options -->
            <div style="display: flex; gap: 0.5rem; align-items: center;">
                <label style="font-size: 0.8rem; color: var(--text-secondary); font-weight: bold;">Export Format:</label>
                <select id="github-export-format" class="chat-input-field" style="height: 2.2rem; padding: 0 0.5rem; font-size: 0.8rem;">
                    <option value="pdf">📄 PDF Report</option>
                    <option value="xlsx">📊 Excel (.xlsx)</option>
                    <option value="docx">📝 Word (.docx)</option>
                    <option value="csv">📑 CSV Data</option>
                    <option value="md">📝 Markdown</option>
                </select>
                <button class="btn btn-sm btn-success" onclick="triggerGithubExport()">📥 Download</button>
            </div>
        </div>

        <!-- Org Metadata Grid Cards -->
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 1.5rem;">
            <div class="card" style="padding: 1rem; border-left: 4px solid var(--accent-blue);">
                <div style="font-size: 0.75rem; color: var(--text-secondary); text-transform: uppercase; font-weight: bold;">Public Repositories</div>
                <div style="font-size: 1.6rem; font-weight: bold; color: var(--text-primary); margin-top: 0.2rem;">${(org.public_repos || 0).toLocaleString()}</div>
            </div>
            <div class="card" style="padding: 1rem; border-left: 4px solid #10b981;">
                <div style="font-size: 0.75rem; color: var(--text-secondary); text-transform: uppercase; font-weight: bold;">GitHub Followers</div>
                <div style="font-size: 1.6rem; font-weight: bold; color: var(--text-primary); margin-top: 0.2rem;">${(org.followers || 0).toLocaleString()}</div>
            </div>
            <div class="card" style="padding: 1rem; border-left: 4px solid #8b5cf6;">
                <div style="font-size: 0.75rem; color: var(--text-secondary); text-transform: uppercase; font-weight: bold;">Open Source Maturity</div>
                <div style="font-size: 1.2rem; font-weight: bold; color: #8b5cf6; margin-top: 0.2rem;">${maturity.rating}</div>
            </div>
            <div class="card" style="padding: 1rem; border-left: 4px solid #f59e0b;">
                <div style="font-size: 0.75rem; color: var(--text-secondary); text-transform: uppercase; font-weight: bold;">Primary Language</div>
                <div style="font-size: 1.3rem; font-weight: bold; color: var(--text-primary); margin-top: 0.2rem;">${langs.length > 0 ? langs[0].language : 'Multi-lang'}</div>
            </div>
        </div>

        <!-- Technical Summary & Maturity -->
        <div class="card" style="margin-bottom: 1.5rem; background: var(--bg-secondary);">
            <h3 style="font-size: 1rem; color: var(--accent-blue); margin-bottom: 0.5rem;">🤖 Gemini Technical Summary</h3>
            <p style="font-size: 0.9rem; line-height: 1.5; color: var(--text-primary); margin-bottom: 0.75rem;">${ana.technical_summary || ''}</p>
            <div style="font-size: 0.85rem; color: var(--text-secondary); font-style: italic; border-left: 3px solid var(--accent-blue); padding-left: 0.75rem;">
                <strong>Maturity Justification:</strong> ${maturity.reasoning}
            </div>
        </div>

        <!-- Language Breakdown & Technologies -->
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; margin-bottom: 1.5rem;">
            <div class="card">
                <h3 style="font-size: 1rem; margin-bottom: 0.75rem; color: var(--text-primary);">📊 Programming Languages Breakdown</h3>
                ${langsHtml || '<div style="color: var(--text-secondary);">No language data available.</div>'}
            </div>
            <div class="card">
                <h3 style="font-size: 1rem; margin-bottom: 0.75rem; color: var(--text-primary);">🛠️ Detected Technologies & Stack</h3>
                <div style="margin-bottom: 1rem;">${techTagsHtml}</div>
                <div style="font-size: 0.85rem;">
                    <strong style="color: var(--text-secondary);">Engineering Focus Areas:</strong>
                    <ul style="margin-top: 0.35rem; padding-left: 1.2rem; color: var(--text-primary);">
                        ${(ana.engineering_focus || []).map(f => `<li>${f}</li>`).join('')}
                    </ul>
                </div>
            </div>
        </div>

        <!-- Top Repositories Table -->
        <div class="card" style="margin-bottom: 1.5rem;">
            <h3 style="font-size: 1rem; margin-bottom: 0.75rem; color: var(--text-primary);">⭐ Top Public Repositories</h3>
            <div class="table-container">
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Repository</th>
                            <th>Language</th>
                            <th>Stars</th>
                            <th>Forks</th>
                            <th>Description</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${reposRows}
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Insights Grid -->
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem;">
            <div class="card" style="border-top: 3px solid #10b981;">
                <h3 style="font-size: 1rem; color: #10b981; margin-bottom: 0.5rem;">💡 Innovation Areas</h3>
                <ul style="font-size: 0.85rem; line-height: 1.6; padding-left: 1.2rem; color: var(--text-primary);">
                    ${innovHtml}
                </ul>
            </div>
            <div class="card" style="border-top: 3px solid #8b5cf6;">
                <h3 style="font-size: 1rem; color: #8b5cf6; margin-bottom: 0.5rem;">🤝 Enterprise Collaboration Opportunities</h3>
                <ul style="font-size: 0.85rem; line-height: 1.6; padding-left: 1.2rem; color: var(--text-primary);">
                    ${collabHtml}
                </ul>
            </div>
        </div>
    `;
}

function renderGithubComparisonResults(data) {
    const preview = document.getElementById('github-results-preview');
    if (!preview) return;

    const matrix = data.comparison_matrix || [];
    const insights = data.comparison_insights || {};

    let matrixRows = matrix.map(m => `
        <tr>
            <td style="font-weight: bold; color: var(--accent-blue);">${m.client_name} (@${m.github_org})</td>
            <td>${m.public_repos.toLocaleString()}</td>
            <td>${m.followers.toLocaleString()}</td>
            <td><span class="badge badge-success">${m.maturity_rating}</span></td>
            <td>${m.dominant_languages}</td>
            <td>${m.key_technologies}</td>
            <td style="font-weight: bold;">${m.top_project}</td>
        </tr>
    `).join('');

    preview.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.25rem; flex-wrap: wrap; gap: 0.75rem;">
            <div>
                <h2 style="font-family: var(--font-heading); font-size: 1.4rem; color: var(--text-primary); font-weight: bold;">
                    ⚖️ Multi-Client Developer Ecosystem Comparison
                </h2>
                <span style="color: var(--text-secondary); font-size: 0.85rem;">
                    Comparing <strong>${data.clients_analyzed ? data.clients_analyzed.join(', ') : 'Organizations'}</strong> via MCP
                </span>
            </div>

            <!-- Export Options -->
            <div style="display: flex; gap: 0.5rem; align-items: center;">
                <label style="font-size: 0.8rem; color: var(--text-secondary); font-weight: bold;">Export Format:</label>
                <select id="github-export-format" class="chat-input-field" style="height: 2.2rem; padding: 0 0.5rem; font-size: 0.8rem;">
                    <option value="pdf">📄 PDF Report</option>
                    <option value="xlsx">📊 Excel (.xlsx)</option>
                    <option value="docx">📝 Word (.docx)</option>
                    <option value="csv">📑 CSV Data</option>
                    <option value="md">📝 Markdown</option>
                </select>
                <button class="btn btn-sm btn-success" onclick="triggerGithubExport()">📥 Download Comparison</button>
            </div>
        </div>

        <!-- Executive Comparison Summary Card -->
        <div class="card" style="margin-bottom: 1.5rem; background: var(--bg-secondary); border-left: 4px solid var(--accent-purple, #8b5cf6);">
            <h3 style="font-size: 1rem; color: var(--accent-purple, #8b5cf6); margin-bottom: 0.5rem;">🤖 Gemini Strategic Comparison Summary</h3>
            <p style="font-size: 0.9rem; line-height: 1.5; color: var(--text-primary); margin-bottom: 1rem;">${insights.executive_comparison_summary || ''}</p>

            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1rem;">
                <div style="background: var(--bg-tertiary); padding: 0.75rem; border-radius: 6px;">
                    <div style="font-size: 0.75rem; color: var(--text-secondary); font-weight: bold;">☁️ CLOUD INFRASTRUCTURE LEADER</div>
                    <div style="font-size: 0.85rem; font-weight: bold; color: var(--accent-blue); margin-top: 0.2rem;">${insights.cloud_leader || 'N/A'}</div>
                </div>
                <div style="background: var(--bg-tertiary); padding: 0.75rem; border-radius: 6px;">
                    <div style="font-size: 0.75rem; color: var(--text-secondary); font-weight: bold;">🤖 ARTIFICIAL INTELLIGENCE LEADER</div>
                    <div style="font-size: 0.85rem; font-weight: bold; color: #10b981; margin-top: 0.2rem;">${insights.ai_leader || 'N/A'}</div>
                </div>
                <div style="background: var(--bg-tertiary); padding: 0.75rem; border-radius: 6px;">
                    <div style="font-size: 0.75rem; color: var(--text-secondary); font-weight: bold;">🌐 OPEN SOURCE LEADER</div>
                    <div style="font-size: 0.85rem; font-weight: bold; color: #8b5cf6; margin-top: 0.2rem;">${insights.open_source_leader || 'N/A'}</div>
                </div>
            </div>
        </div>

        <!-- Comparison Table -->
        <div class="card" style="margin-bottom: 1.5rem;">
            <h3 style="font-size: 1rem; margin-bottom: 0.75rem; color: var(--text-primary);">📊 Side-by-Side Ecosystem Matrix</h3>
            <div class="table-container">
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Organization</th>
                            <th>Public Repos</th>
                            <th>Followers</th>
                            <th>Maturity</th>
                            <th>Dominant Languages</th>
                            <th>Key Technologies</th>
                            <th>Top Project</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${matrixRows}
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Differentiators & Recommendations Grid -->
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem;">
            <div class="card" style="border-top: 3px solid var(--accent-blue);">
                <h3 style="font-size: 1rem; color: var(--accent-blue); margin-bottom: 0.5rem;">⚡ Key Architectural Differentiators</h3>
                <ul style="font-size: 0.85rem; line-height: 1.6; padding-left: 1.2rem; color: var(--text-primary);">
                    ${(insights.key_differentiators || []).map(d => `<li>${d}</li>`).join('')}
                </ul>
            </div>
            <div class="card" style="border-top: 3px solid #10b981;">
                <h3 style="font-size: 1rem; color: #10b981; margin-bottom: 0.5rem;">🎯 Strategic Recommendations</h3>
                <ul style="font-size: 0.85rem; line-height: 1.6; padding-left: 1.2rem; color: var(--text-primary);">
                    ${(insights.strategic_recommendations || []).map(r => `<li>${r}</li>`).join('')}
                </ul>
            </div>
        </div>
    `;
}

async function triggerGithubExport() {
    if (!lastGithubAnalysisData) {
        showToast('Export Unavailable', 'Please run a GitHub analysis or comparison first.', 'warning');
        return;
    }

    const fmtSelect = document.getElementById('github-export-format');
    const formatType = fmtSelect ? fmtSelect.value : 'pdf';
    const clientName = lastGithubAnalysisData.client_name || (lastGithubAnalysisData.clients_analyzed ? lastGithubAnalysisData.clients_analyzed.join('_') : 'Enterprise_Clients');

    showToast('Generating Export', `Generating ${formatType.toUpperCase()} report...`, 'info');

    try {
        const result = await api.exportGithubReport(clientName, lastGithubAnalysisData, formatType);
        if (result.status === 'success') {
            showToast('Export Ready', `Report generated: ${result.file_name}`, 'success');
            if (result.download_path) {
                const a = document.createElement('a');
                a.href = result.download_path;
                a.download = result.file_name;
                document.body.appendChild(a);
                a.click();
                a.remove();
            }
        } else {
            throw new Error(result.error || 'Report generation failed');
        }
    } catch (err) {
        console.error('Export error:', err);
        showToast('Export Failed', err.message, 'error');
    }
}
