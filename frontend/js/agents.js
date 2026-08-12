/**
 * Phase 2 & 3 Enterprise Operations Agent & Multi-Agent Interface Controller
 */

let activeRunId = null;
let activeAgentType = null;
let isAgentExecuting = false;

function setPresetPrompt(promptText) {
    const input = document.getElementById('agent-input');
    if (input) {
        input.value = promptText;
    }
}

function setMultiAgentPresetPrompt(promptText) {
    const input = document.getElementById('multi-agent-input');
    if (input) {
        input.value = promptText;
    }
}

async function runAgentTask(type) {
    if (isAgentExecuting) {
        showToast('Info', 'An operations agent task is currently running. Please wait for completion.', 'info');
        return;
    }

    activeAgentType = type;
    const isMulti = type === 'multi-agent';
    const inputId = isMulti ? 'multi-agent-input' : 'agent-input';
    const btnId = isMulti ? 'btn-run-multi' : 'btn-run-ops';
    const query = document.getElementById(inputId).value.trim();
    
    if (!query) {
        showToast('Warning', 'Please enter an operational request instruction.', 'warning');
        return;
    }
    
    const previewId = isMulti ? 'multi-agent-report-preview' : 'agent-report-preview';
    const container = document.getElementById(previewId);
    const runBtn = document.getElementById(btnId);
    
    isAgentExecuting = true;
    if (runBtn) runBtn.disabled = true;

    if (container) {
        container.innerHTML = `
            <div class="report-loading" style="padding: 3rem 1rem;">
                <div class="spinner"></div>
                <div style="font-weight: 600; color: var(--text-primary); margin-top: 1rem; font-size: 1.1rem;">
                    ${isMulti ? 'Multi-Agent System Active' : 'Enterprise Operations Agent Active'}
                </div>
                <div style="font-size: 0.85rem; color: var(--text-secondary); text-align: center; max-width: 480px; margin-top: 0.5rem; line-height: 1.5;">
                    ${isMulti ? 'Supervisor Agent evaluating task intent, selecting specialized agents (Retrieval, Data Analysis, FinOps, Report), and coordinating collaborative execution...' : 'Understanding request intent, generating execution plan, executing tools, and synthesizing findings...'}
                </div>
            </div>
        `;
    }
    
    hideApprovalCard(isMulti);
    
    try {
        const response = isMulti ? await api.executeMultiAgent(query) : await api.executeOpsAgent(query);
        if (isMulti) {
            handleMultiAgentResponse(response);
        } else {
            renderOpsAgentResponse(response);
        }
    } catch (err) {
        showToast('Error', err.message, 'error');
        if (container) {
            container.innerHTML = `
                <div style="color: var(--accent-red); padding: 3rem 1rem; text-align: center; background: rgba(239, 68, 68, 0.05); border-radius: 8px;">
                    <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">⚠️</div>
                    <div style="font-weight: 600; font-size: 1.1rem;">Agent Execution Failed</div>
                    <p style="font-size: 0.85rem; color: var(--text-secondary); margin-top: 0.5rem; max-width: 500px; margin-left: auto; margin-right: auto;">
                        ${escapeHtml(err.message)}
                    </p>
                </div>
            `;
        }
    } finally {
        isAgentExecuting = false;
        if (runBtn) runBtn.disabled = false;
    }
}

function renderOpsAgentResponse(response) {
    activeRunId = response.run_id;
    const container = document.getElementById('agent-report-preview');
    if (!container) return;

    const statusStr = (response.status || 'completed').toUpperCase();
    const finalAnswer = response.answer || 'No answer generated.';
    const planSteps = response.plan || [];
    const toolCalls = response.tool_calls || [];
    const generatedFiles = response.generated_files || [];
    const sources = response.sources || [];

    let planHtml = '';
    if (planSteps.length > 0) {
        const stepsList = planSteps.map((step, idx) => {
            const desc = typeof step === 'object' ? (step.description || step.tool) : step;
            const toolName = typeof step === 'object' ? step.tool : '';
            return `
                <div style="display: flex; align-items: flex-start; gap: 0.75rem; padding: 0.5rem 0; border-bottom: 1px solid var(--border-color);">
                    <div style="background: var(--accent-blue-alpha, #e0e7ff); color: #3b82f6; font-weight: bold; border-radius: 50%; width: 24px; height: 24px; display: flex; align-items: center; justify-content: center; font-size: 0.75rem;">${idx + 1}</div>
                    <div style="flex-grow: 1;">
                        <div style="font-size: 0.9rem; color: var(--text-primary); font-weight: 500;">${escapeHtml(desc)}</div>
                        ${toolName ? `<div style="font-size: 0.75rem; color: var(--text-secondary);">Tool: <code style="background: rgba(0,0,0,0.05); padding: 2px 5px; border-radius: 3px;">${escapeHtml(toolName)}</code></div>` : ''}
                    </div>
                </div>
            `;
        }).join('');
        
        planHtml = `
            <div style="background: var(--card-bg, #f8fafc); border: 1px solid var(--border-color, #e2e8f0); border-radius: 8px; padding: 1rem; margin-bottom: 1.5rem;">
                <div style="font-weight: 600; font-size: 0.95rem; margin-bottom: 0.75rem; display: flex; align-items: center; gap: 0.5rem;">
                    <span>📋</span> Agent Execution Plan
                </div>
                ${stepsList}
            </div>
        `;
    }

    let toolsHtml = '';
    if (toolCalls.length > 0) {
        const badges = toolCalls.map(tc => {
            const isErr = tc.status === 'error';
            const badgeBg = isErr ? '#fee2e2' : '#dcfce7';
            const badgeColor = isErr ? '#991b1b' : '#166534';
            return `<span style="background: ${badgeBg}; color: ${badgeColor}; font-size: 0.8rem; font-weight: 600; padding: 4px 10px; border-radius: 12px; display: inline-flex; align-items: center; gap: 4px;">
                ${isErr ? '❌' : '✓'} ${escapeHtml(tc.tool)}
            </span>`;
        }).join(' ');
        
        toolsHtml = `
            <div style="margin-bottom: 1.5rem;">
                <div style="font-size: 0.85rem; font-weight: 600; color: var(--text-secondary); margin-bottom: 0.5rem; text-transform: uppercase; letter-spacing: 0.5px;">Executed Operations Tools</div>
                <div style="display: flex; flex-wrap: wrap; gap: 0.5rem;">${badges}</div>
            </div>
        `;
    }

    let filesHtml = '';
    if (generatedFiles.length > 0) {
        const fileBtns = generatedFiles.map(f => {
            const path = f.report_path || f.path || `/reports/${f.filename}`;
            const name = f.filename || 'Generated Report';
            return `
                <a href="${path}" target="_blank" class="btn btn-primary btn-sm" style="display: inline-flex; align-items: center; gap: 6px; text-decoration: none;">
                    📄 Download ${escapeHtml(name)}
                </a>
            `;
        }).join(' ');

        filesHtml = `
            <div style="background: rgba(59, 130, 246, 0.08); border: 1px dashed #3b82f6; border-radius: 8px; padding: 1rem; margin-bottom: 1.5rem; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 1rem;">
                <div>
                    <div style="font-weight: 600; color: #1e3a8a; font-size: 0.95rem;">Operational Artifact Compiled</div>
                    <div style="font-size: 0.8rem; color: #3b82f6;">Click to view or download generated export.</div>
                </div>
                <div style="display: flex; gap: 0.5rem;">${fileBtns}</div>
            </div>
        `;
    }

    let sourcesHtml = '';
    if (sources.length > 0) {
        const srcItems = sources.map(s => {
            const txt = typeof s.text === 'string' ? s.text : JSON.stringify(s.text || '');
            return `<li><strong>${escapeHtml(s.source || 'Doc')}</strong> (Page ${s.page || 1}): <em>"${escapeHtml(txt.substring(0, 150))}..."</em></li>`;
        }).join('');
        sourcesHtml = `
            <div style="margin-top: 1.5rem; padding-top: 1rem; border-top: 1px solid var(--border-color); font-size: 0.85rem; color: var(--text-secondary);">
                <div style="font-weight: 600; margin-bottom: 0.5rem;">Grounding Sources & Policy References:</div>
                <ul style="padding-left: 1.25rem; margin: 0; display: flex; flex-direction: column; gap: 0.25rem;">${srcItems}</ul>
            </div>
        `;
    }

    container.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
            <div style="font-size: 1.1rem; font-weight: 700; font-family: var(--font-heading);">Agent Operational Report</div>
            <div style="background: ${statusStr === 'COMPLETED' ? '#dcfce7' : '#fee2e2'}; color: ${statusStr === 'COMPLETED' ? '#166534' : '#991b1b'}; font-weight: 700; font-size: 0.75rem; padding: 4px 10px; border-radius: 4px;">
                ${statusStr}
            </div>
        </div>

        ${filesHtml}

        <div style="font-weight: 600; font-size: 1rem; margin-bottom: 0.75rem; color: var(--text-primary);">Agent Synthesis & Findings</div>
        <div class="report-commentary" style="background: var(--card-bg, #ffffff); border: 1px solid var(--border-color, #e2e8f0); border-radius: 8px; padding: 1.25rem; line-height: 1.6; font-size: 0.95rem;">
            ${formatResponseText(finalAnswer)}
        </div>

        ${sourcesHtml}
    `;

    showToast('Agent Complete', 'Operations workflow completed successfully.', 'success');
    loadReportsArchive();
}

function handleMultiAgentResponse(response) {
    activeRunId = response.run_id;
    const container = document.getElementById('multi-agent-report-preview');
    if (!container) return;

    renderMultiAgentReport(response);
    showToast('Success', 'Multi-Agent Analysis Completed!', 'success');
    loadReportsArchive();
}

function renderMultiAgentReport(response) {
    const container = document.getElementById('multi-agent-report-preview');
    if (!container) return;

    const statusStr = (response.status || 'completed').toUpperCase();
    const finalAnswer = response.answer || response.final_answer || 'Analysis complete.';
    const supervisorPlan = response.supervisor_plan || [];
    const agentsUsed = response.agents_used || [];
    const metrics = response.metrics || {};
    const recommendations = response.recommendations || [];
    const sources = response.sources || [];
    const generatedFiles = response.generated_files || [];

    // Specialist Agent Progress Checkmarks
    const allKnownAgents = ["RetrievalAgent", "DataAnalysisAgent", "FinOpsAgent", "ReportAgent"];
    const agentBadges = allKnownAgents.map(agName => {
        const isUsed = agentsUsed.includes(agName);
        const displayName = agName.replace("Agent", " Agent");
        const badgeBg = isUsed ? '#dcfce7' : '#f1f5f9';
        const badgeColor = isUsed ? '#15803d' : '#94a3b8';
        const icon = isUsed ? '✓' : '○';
        return `
            <div style="background: ${badgeBg}; color: ${badgeColor}; font-size: 0.85rem; font-weight: 600; padding: 6px 12px; border-radius: 20px; display: inline-flex; align-items: center; gap: 6px; border: 1px solid ${isUsed ? '#bbf7d0' : '#e2e8f0'};">
                <span>${icon}</span> ${escapeHtml(displayName)}
            </div>
        `;
    }).join(' ');

    // Format Supervisor Plan
    let planHtml = '';
    if (supervisorPlan.length > 0) {
        const steps = supervisorPlan.map((s, idx) => `
            <div style="display: flex; align-items: center; gap: 0.5rem; font-size: 0.85rem; color: var(--text-primary); margin-bottom: 0.25rem;">
                <span style="font-weight: bold; color: #4f46e5;">Step ${idx + 1}:</span> ${escapeHtml(s.description || s.agent || 'Execute specialist task')}
            </div>
        `).join('');

        planHtml = `
            <div style="background: rgba(79, 70, 229, 0.04); border: 1px solid rgba(79, 70, 229, 0.2); border-radius: 8px; padding: 1rem; margin-bottom: 1.25rem;">
                <div style="font-weight: 600; font-size: 0.9rem; color: #4338ca; margin-bottom: 0.5rem; display: flex; align-items: center; gap: 0.5rem;">
                    <span>🧠</span> Supervisor Dynamic Execution Plan
                </div>
                ${steps}
            </div>
        `;
    }

    // Format Metrics Grid
    let metricsHtml = '';
    const metricKeys = Object.keys(metrics);
    if (metricKeys.length > 0) {
        const cards = metricKeys.slice(0, 4).map(k => {
            const val = metrics[k];
            const displayVal = typeof val === 'number' ? (k.includes('cost') || k.includes('waste') ? `$${val.toFixed(2)}` : val) : String(val);
            return `
                <div style="background: var(--card-bg, #ffffff); border: 1px solid var(--border-color, #e2e8f0); border-radius: 8px; padding: 0.75rem 1rem;">
                    <div style="font-size: 0.75rem; font-weight: 600; color: var(--text-secondary); text-transform: uppercase;">${escapeHtml(k.replace(/_/g, ' '))}</div>
                    <div style="font-size: 1.25rem; font-weight: 700; color: var(--text-primary); margin-top: 0.25rem;">${escapeHtml(displayVal)}</div>
                </div>
            `;
        }).join('');

        metricsHtml = `
            <div style="margin-bottom: 1.25rem;">
                <div style="font-size: 0.85rem; font-weight: 600; color: var(--text-secondary); margin-bottom: 0.5rem; text-transform: uppercase;">Empirical Analytics Metrics</div>
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 0.75rem;">${cards}</div>
            </div>
        `;
    }

    // Format Recommendations
    let recsHtml = '';
    if (recommendations.length > 0) {
        const recList = recommendations.map(r => `<li style="margin-bottom: 0.35rem;">${escapeHtml(r)}</li>`).join('');
        recsHtml = `
            <div style="background: rgba(245, 158, 11, 0.08); border-left: 4px solid #f59e0b; border-radius: 4px; padding: 0.85rem 1rem; margin-bottom: 1.25rem;">
                <div style="font-weight: 600; color: #b45309; font-size: 0.9rem; margin-bottom: 0.35rem;">Grounded Optimization Recommendations:</div>
                <ul style="margin: 0; padding-left: 1.25rem; font-size: 0.85rem; color: #78350f;">${recList}</ul>
            </div>
        `;
    }

    // Format Generated Files Download Buttons
    let filesHtml = '';
    if (generatedFiles.length > 0) {
        const btns = generatedFiles.map(f => `
            <a href="${f.report_path || f.path || `/reports/${f.filename}`}" target="_blank" class="btn btn-primary btn-sm" style="text-decoration: none; display: inline-flex; align-items: center; gap: 6px;">
                📥 Download ${escapeHtml(f.filename || 'Executive Report')}
            </a>
        `).join(' ');

        filesHtml = `
            <div style="background: rgba(59, 130, 246, 0.08); border: 1px dashed #3b82f6; border-radius: 8px; padding: 1rem; margin-bottom: 1.25rem; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 1rem;">
                <div>
                    <div style="font-weight: 600; color: #1e3a8a; font-size: 0.95rem;">Multi-Agent Report Compiled</div>
                    <div style="font-size: 0.8rem; color: #3b82f6;">Executive document artifact ready for export.</div>
                </div>
                <div style="display: flex; gap: 0.5rem;">${btns}</div>
            </div>
        `;
    }

    // Format Citations
    let sourcesHtml = '';
    if (sources.length > 0) {
        const srcItems = sources.map(s => {
            const txt = typeof s.text === 'string' ? s.text : JSON.stringify(s.text || '');
            return `<li><strong>${escapeHtml(s.source || 'Doc')}</strong> (Page ${s.page || 1}): <em>"${escapeHtml(txt.substring(0, 140))}..."</em></li>`;
        }).join('');
        sourcesHtml = `
            <div style="margin-top: 1.25rem; padding-top: 0.85rem; border-top: 1px solid var(--border-color); font-size: 0.85rem; color: var(--text-secondary);">
                <div style="font-weight: 600; margin-bottom: 0.35rem;">ChromaDB Policy Citations & Evidence:</div>
                <ul style="padding-left: 1.25rem; margin: 0; display: flex; flex-direction: column; gap: 0.25rem;">${srcItems}</ul>
            </div>
        `;
    }

    container.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
            <div style="font-size: 1.1rem; font-weight: 700; font-family: var(--font-heading);">Multi-Agent Operational Synthesis</div>
            <div style="background: ${statusStr === 'COMPLETED' ? '#dcfce7' : '#fee2e2'}; color: ${statusStr === 'COMPLETED' ? '#166534' : '#991b1b'}; font-weight: 700; font-size: 0.75rem; padding: 4px 10px; border-radius: 4px;">
                ${statusStr}
            </div>
        </div>

        <div style="margin-bottom: 1.25rem;">
            <div style="font-size: 0.8rem; font-weight: 600; color: var(--text-secondary); text-transform: uppercase; margin-bottom: 0.5rem; letter-spacing: 0.5px;">Active Specialist Collaboration Team</div>
            <div style="display: flex; flex-wrap: wrap; gap: 0.5rem;">${agentBadges}</div>
        </div>

        ${planHtml}
        ${metricsHtml}
        ${recsHtml}
        ${filesHtml}

        <div style="font-weight: 600; font-size: 1rem; margin-bottom: 0.75rem; color: var(--text-primary);">Supervisor Synthesis & Final Answer</div>
        <div class="report-commentary" style="background: var(--card-bg, #ffffff); border: 1px solid var(--border-color, #e2e8f0); border-radius: 8px; padding: 1.25rem; line-height: 1.6; font-size: 0.95rem;">
            ${formatResponseText(finalAnswer)}
        </div>

        ${sourcesHtml}
    `;
}

function showApprovalCard(details, isMulti) {
    const cardId = isMulti ? 'multi-approval-card' : 'approval-card';
    const detailsId = isMulti ? 'multi-approval-details' : 'approval-details';
    const card = document.getElementById(cardId);
    const detailsEl = document.getElementById(detailsId);
    if (card && detailsEl) {
        detailsEl.innerHTML = formatResponseText(details);
        card.style.display = 'block';
    }
}

function hideApprovalCard(isMulti) {
    const cardId = isMulti ? 'multi-approval-card' : 'approval-card';
    const card = document.getElementById(cardId);
    if (card) {
        card.style.display = 'none';
    }
}

async function submitApproval(approve) {
    if (!activeRunId) return;
    hideApprovalCard(false);
    try {
        const response = await api.submitApproval(activeRunId, approve, { agent_type: 'ops_agent' });
        renderOpsAgentResponse(response);
    } catch (err) {
        showToast('Error', err.message, 'error');
    }
}

async function submitApprovalMulti(approve) {
    if (!activeRunId) return;
    hideApprovalCard(true);
    try {
        const response = await api.submitApproval(activeRunId, approve, { agent_type: 'multi-agent' });
        renderMultiAgentReport(response);
    } catch (err) {
        showToast('Error', err.message, 'error');
    }
}
