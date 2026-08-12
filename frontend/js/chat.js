/**
 * RAG Chat Assistant Controller
 */

// Cache retrieved chunks of the latest message for inspector
let currentRetrievedChunks = [];

function toggleSourcesPanel(show) {}

function renderRetrievedChunks(chunks) {}

function escapeHtml(text) {
    if (text === null || text === undefined) return "";
    if (typeof text !== "string") {
        if (typeof text === "object") {
            try { text = JSON.stringify(text, null, 2); } catch (e) { text = String(text); }
        } else {
            text = String(text);
        }
    }
    return text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function formatResponseText(text) {
    if (text === null || text === undefined) return "";
    if (typeof text !== "string") {
        if (typeof text === "object") {
            try { text = JSON.stringify(text, null, 2); } catch (e) { text = String(text); }
        } else {
            text = String(text);
        }
    }
    // Basic Markdown parser for citations, bold, code blocks and lists
    let html = escapeHtml(text);
    
    // Format Code Blocks
    html = html.replace(/```([\s\S]*?)```/g, '<pre style="background: #05070c; padding: 0.75rem; border-radius: 6px; overflow-x: auto; margin: 0.5rem 0; font-family: monospace; font-size: 0.85rem; border: 1px solid var(--border-color); color: #38bdf8;">$1</pre>');
    
    // Format Bold Text
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    
    // Format Lists (Lines starting with - or *)
    const lines = html.split('\n');
    let inList = false;
    let listFormatted = [];
    
    for (let line of lines) {
        let trimmed = line.trim();
        if (trimmed.startsWith('- ') || trimmed.startsWith('* ')) {
            if (!inList) {
                listFormatted.push('<ul style="margin-left: 1.5rem; margin-bottom: 0.5rem;">');
                inList = true;
            }
            listFormatted.push(`<li>${trimmed.substring(2)}</li>`);
        } else {
            if (inList) {
                listFormatted.push('</ul>');
                inList = false;
            }
            listFormatted.push(line);
        }
    }
    if (inList) {
        listFormatted.push('</ul>');
    }
    
    html = listFormatted.join('<br>');
    
    // Convert citations [file_name.pdf, Page X] to highlighted buttons/spans
    // Matches pattern like [filename.pdf, Page 4] or [filename.docx]
    html = html.replace(/\[([^\]]+?\.(?:pdf|docx|txt|md))(?:,\s*Page\s*(\d+))?\]/gi, (match, file, page) => {
        const pageText = page ? `, Page ${page}` : '';
        return `<span class="citation-tag"><span class="citation-icon">📖</span>${file}${pageText}</span>`;
    });
    
    return html;
}

function highlightCitation(fileName, page) {}

async function sendChatMessage() {
    const input = document.getElementById('chat-input');
    const message = input.value.trim();
    if (!message) return;
    
    const dept = "All";
    const type = "All";
    
    // Append user bubble
    appendMessage(message, 'user');
    input.value = '';
    
    // Append loading bubble
    const loaderId = appendLoadingBubble();
    
    try {
        const response = await api.sendChat(message, dept, type);
        removeBubble(loaderId);
        
        // Save current retrieved chunks
        currentRetrievedChunks = response.retrieved_chunks || [];
        
        // Append assistant response
        appendMessage(response.answer, 'assistant', response.sources);
    } catch (err) {
        removeBubble(loaderId);
        appendMessage(`Error: ${err.message}`, 'assistant');
        showToast('Error', err.message, 'error');
    }
}

function handleChatKey(event) {
    if (event.key === 'Enter') {
        sendChatMessage();
    }
}

function submitSuggested(query) {
    document.getElementById('chat-input').value = query;
    sendChatMessage();
}

function appendMessage(text, sender, sources = []) {
    const container = document.getElementById('chat-messages');
    const wrapper = document.createElement('div');
    wrapper.className = `message-wrapper ${sender}`;
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    
    if (sender === 'assistant') {
        bubble.innerHTML = formatResponseText(text);
    } else {
        bubble.innerText = text;
    }
    
    wrapper.appendChild(bubble);
    
    // If assistant has unique sources but text didn't render them, we can append tags
    if (sender === 'assistant' && sources && sources.length > 0) {
        const citations = document.createElement('div');
        citations.className = 'citations-wrapper';
        sources.forEach(src => {
            const pageText = src.page ? `, Page ${src.page}` : '';
            citations.innerHTML += `<span class="citation-tag"><span class="citation-icon">📖</span>${src.file_name}${pageText}</span>`;
        });
        wrapper.appendChild(citations);
    }
    
    container.appendChild(wrapper);
    container.scrollTop = container.scrollHeight;
}

function appendLoadingBubble() {
    const container = document.getElementById('chat-messages');
    const id = 'loader_' + Date.now();
    
    const wrapper = document.createElement('div');
    wrapper.className = 'message-wrapper assistant';
    wrapper.id = id;
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    
    bubble.innerHTML = `
        <div class="typing-indicator">
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
        </div>
    `;
    
    wrapper.appendChild(bubble);
    container.appendChild(wrapper);
    container.scrollTop = container.scrollHeight;
    return id;
}

function removeBubble(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}
