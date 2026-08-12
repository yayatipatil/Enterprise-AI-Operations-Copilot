/**
 * Main application coordinator (Single Page Application view switching & status checking)
 */

function switchView(viewId) {
    // Toggle active class on views
    const views = document.querySelectorAll('.view-panel');
    views.forEach(v => {
        if (v.id === viewId) {
            v.classList.add('active');
        } else {
            v.classList.remove('active');
        }
    });

    // Toggle active class on sidebar items
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
        if (item.getAttribute('onclick').includes(viewId)) {
            item.classList.add('active');
        } else {
            item.classList.remove('active');
        }
    });

    // Trigger page-specific loads
    if (viewId === 'view-reports') {
        loadReportsArchive();
    } else if (viewId === 'view-evaluation') {
        loadEvaluationDataset();
    } else if (viewId === 'view-mcp-github') {
        loadGithubClientsDropdown();
    }
}

function showToast(title, message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    // Choose icon
    let icon = 'ℹ️';
    if (type === 'success') icon = '✅';
    else if (type === 'error') icon = '❌';
    else if (type === 'warning') icon = '⚠️';

    toast.innerHTML = `
        <span style="font-size: 1.25rem;">${icon}</span>
        <div>
            <strong style="display: block; font-size: 0.85rem; text-transform: uppercase;">${title}</strong>
            <span style="font-size: 0.8rem; color: var(--text-secondary);">${message}</span>
        </div>
    `;

    container.appendChild(toast);
    
    // Animate in
    setTimeout(() => {
        toast.classList.add('show');
    }, 100);

    // Remove after 4s
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

async function checkSystemHealth() {
    const statusText = document.getElementById('status-text');
    const indicator = document.getElementById('status-indicator');
    const keyStatus = document.getElementById('key-status');
    const chunksStatus = document.getElementById('chunks-status');
    
    const health = await api.getHealth();
    
    if (health.status === 'healthy') {
        indicator.className = 'status-indicator';
        statusText.innerText = 'Connected';
        
        if (health.gemini_api_configured) {
            keyStatus.innerText = 'ACTIVE';
            keyStatus.className = 'badge badge-success';
        } else {
            keyStatus.innerText = 'MISSING';
            keyStatus.className = 'badge badge-danger';
        }
        
        chunksStatus.innerText = health.indexed_chunks;
    } else {
        indicator.className = 'status-indicator offline';
        statusText.innerText = 'Offline';
        keyStatus.innerText = 'OFFLINE';
        keyStatus.className = 'badge badge-danger';
        chunksStatus.innerText = '0';
    }
}

async function triggerIngestion() {
    showToast('Ingestion Started', 'Processing knowledge base files. Please wait...', 'info');
    
    try {
        const result = await api.triggerIngestion();
        showToast('Ingestion Complete', result.message, 'success');
        
        // Refresh health stats to show new chunks count
        checkSystemHealth();
    } catch (err) {
        showToast('Ingestion Failed', err.message, 'error');
    }
}

// Initial triggers
document.addEventListener('DOMContentLoaded', () => {
    checkSystemHealth();
    // Poll system health every 15 seconds
    setInterval(checkSystemHealth, 15000);
});

// ── Developer Ecosystem Analyzer preset helpers ──────────────────────────────
function githubPreset(clientName) {
    const select = document.getElementById('github-client-select');
    if (!select) return;
    Array.from(select.options).forEach(o => {
        o.selected = o.value === clientName;
    });
    analyzeSingleGithub();
}

function githubPresetCompare(clientNames) {
    const select = document.getElementById('github-client-select');
    if (!select) return;
    Array.from(select.options).forEach(o => {
        o.selected = clientNames.includes(o.value);
    });
    compareGithubClients();
}
