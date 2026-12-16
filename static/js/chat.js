
function loadSarvatraPresets() {
    const el = document.getElementById('sarvatra-presets');
    if (el && el.textContent) {
        try {
            return JSON.parse(el.textContent);
        } catch (e) {}
    }
    return {};
}

const SARVATRA_PRESETS = loadSarvatraPresets();

const LETTERHEAD_PRESETS = (SARVATRA_PRESETS && SARVATRA_PRESETS.letterheads) ? SARVATRA_PRESETS.letterheads : {
    'hq_cme': {
        org: 'COLLEGE OF MILITARY ENGINEERING',
        sub: 'Dapodi, Pune - 411031 | Corps of Engineers',
        dept: 'Combat Engineering Wing',
        unit_code: 'HQ CME',
        tele: '020-27146000/2204'
    },
    'fce': {
        org: 'FACULTY OF COMBAT ENGINEERING',
        sub: 'College of Military Engineering, Dapodi, Pune – 411031',
        dept: 'Faculty of Combat Engineering',
        unit_code: 'FCE',
        tele: '020-27146000/2204'
    },
    'feme': {
        org: 'FACULTY OF ELEC & MECH ENGINEERING',
        sub: 'College of Military Engineering, Dapodi, Pune – 411031',
        dept: 'Faculty of Electrical & Mechanical Engineering',
        unit_code: 'FE&M',
        tele: '020-27146000/2204'
    },
    'feme_scri': {
        org: 'FAC OF ELECT & MECH ENGG (SCRI)',
        sub: 'College of Military Engineering, Dapodi, Pune – 411031',
        dept: 'SCRI, Faculty of Electrical & Mechanical Engineering',
        unit_code: 'SCRI',
        tele: '7532'
    },
    'ctw': {
        org: 'CADETS TRAINING WING',
        sub: 'College of Military Engineering, Dapodi, Pune – 411031',
        dept: 'Cadets Training Wing',
        unit_code: 'CTW',
        tele: '020-27146000/2204'
    },
    'cme_it': {
        org: 'FACULTY OF INFORMATION TECHNOLOGY',
        sub: 'College of Military Engineering, Dapodi, Pune – 411031',
        dept: 'Faculty of Information Technology',
        unit_code: 'CME-IT',
        tele: '020-27146000/2204'
    }
};

function onLetterheadPresetChanged(val) {
    if (val === 'custom') {
        const customOrg = prompt('Enter Organization / Unit Name:', 'COLLEGE OF MILITARY ENGINEERING');
        if (customOrg) {
            const customSub = prompt('Enter Station / Subtitle:', 'Dapodi, Pune – 411031 | Indian Army');
            updatePaperLetterhead(customOrg.toUpperCase(), customSub || '', 'General Staff Branch');
        }
        return;
    }
    const preset = LETTERHEAD_PRESETS[val];
    if (preset) {
        const deptInput = document.getElementById('doc_field_from_department');
        if (deptInput && preset.dept) deptInput.value = preset.dept;
        const unitInput = document.getElementById('doc_field_unit_code');
        if (unitInput && preset.unit_code) unitInput.value = preset.unit_code;
        const teleInput = document.getElementById('doc_field_tele');
        if (teleInput && preset.tele) teleInput.value = preset.tele;
        const teleEl = document.getElementById('docPaperTele');
        if (teleEl && preset.tele) teleEl.textContent = 'Tele: ' + preset.tele;
        updatePaperLetterhead(preset.org, preset.sub, preset.dept);
        if (currentDocType === 'weekly_report') {
            refreshWeeklyHeadingPreview();
        }
    }
}

function updatePaperLetterhead(org, sub, dept) {
    const orgEl = document.getElementById('docPaperOrg');
    const subEl = document.getElementById('docPaperSub');
    const wingEl = document.getElementById('docPaperWing');
    if (orgEl) orgEl.textContent = org;
    if (subEl) subEl.textContent = sub;
    if (wingEl && dept) wingEl.textContent = dept;
    if (typeof saveDocumentContentChanges === 'function' && currentGeneratedDocId) {
        saveDocumentContentChanges();
    }
}
window.onLetterheadPresetChanged = onLetterheadPresetChanged;
window.updatePaperLetterhead = updatePaperLetterhead;


function detectDocumentIntent(text) {
    if (!text || typeof text !== 'string') return null;
    const lower = text.toLowerCase();
    
    if (/\b(leave|casual leave|annual leave|station leave|sick leave)\b/.test(lower)) {
        return { type: 'leave_application', label: 'Leave Application' };
    }
    if (/\b(letter|formal letter|doh letter|demi official|hq letter)\b/.test(lower) && /\b(draft|write|compose|prepare|generate|format|create|send)\b/.test(lower)) {
        return { type: 'formal_letter', label: 'Formal Military Letter' };
    }
    if (/\b(memo|memorandum|circular)\b/.test(lower)) {
        return { type: 'office_memo', label: 'Office Memorandum' };
    }
    if (/\b(mom|minutes|meeting minutes|conference minutes)\b/.test(lower)) {
        return { type: 'meeting_minutes', label: 'Minutes of Meeting' };
    }
    if (/\b(note sheet|office note|file note)\b/.test(lower)) {
        return { type: 'office_note', label: 'Office Note / Note Sheet' };
    }
    if (/\b(order|office order|promulgate|promulgation)\b/.test(lower)) {
        return { type: 'office_order', label: 'Office Order' };
    }
    if (/\b(technical report|trial report|evaluation report)\b/.test(lower)) {
        return { type: 'technical_report', label: 'Technical Report' };
    }
    if (/\b(weekly report|weekly update|cdr update|commander update|weekly brief|scri update)\b/.test(lower)) {
        return { type: 'weekly_report', label: 'Weekly Report' };
    }
    return null;
}

/**
 * Sarvatra AI Client Application
 * 100% Self-Contained Offline JavaScript
 */

/* ==========================================================================
   Theme Management (Tactical Dark <-> Command Center Light)
   ========================================================================== */

function initTheme() {
    const saved = localStorage.getItem('sarvatra_theme') || 'dark';
    setTheme(saved);
}

function setTheme(theme) {
    const text = document.getElementById('themeToggleText');
    if (theme === 'light') {
        document.documentElement.setAttribute('data-theme', 'light');
        localStorage.setItem('sarvatra_theme', 'light');
        if (text) text.textContent = 'Dark';
    } else {
        document.documentElement.removeAttribute('data-theme');
        localStorage.setItem('sarvatra_theme', 'dark');
        if (text) text.textContent = 'Light';
    }
}

function toggleAppTheme() {
    const current = document.documentElement.getAttribute('data-theme');
    if (current === 'light') {
        setTheme('dark');
    } else {
        setTheme('light');
    }
}
window.toggleAppTheme = toggleAppTheme;
initTheme();

let activeConversationId = window.ACTIVE_CONVERSATION_ID || null;
let stagedFiles = []; // { id, name, size }
let currentAbortController = null;
let isGenerating = false;

// Helper to retrieve CSRF token from window or cookies
function getCsrfToken() {
    if (window.CSRF_TOKEN && window.CSRF_TOKEN.length > 0) {
        return window.CSRF_TOKEN;
    }
    const name = 'csrftoken';
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue || '';
}

function setupTextareaAutoresize() {
    const ta = document.getElementById('chatTextarea');
    if (ta) {
        autoResizeTextarea(ta);
    }
}

function getElValue(id) {
    const el = document.getElementById(id);
    return el ? el.value : '';
}

function getElText(id, useInnerText) {
    const el = document.getElementById(id);
    if (!el) return '';
    const txt = useInnerText ? el.innerText : el.textContent;
    return txt ? txt.trim() : '';
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    const initSteps = [
        loadSignatureAssets,
        loadFieldSuggestions,
        attachStaticStudioComboboxes,
        initStudioSidebarLayout,
        initSidebarState,
        initMarkdownAndHighlighting,
        initExistingMessages,
        setupTextareaAutoresize,
        setupDragAndDrop,
        setupCopyButtonDelegation,
        setupEventHandlers,
        resumePendingGenerationIfNeeded
    ];
    for (const step of initSteps) {
        try {
            step();
        } catch (err) {
            console.error('Initialization step failed:', err);
        }
    }
    if (document.querySelectorAll('.message-row').length > 0) {
        scrollToBottom();
    } else {
        const container = document.getElementById('messagesContainer');
        if (container) container.scrollTop = 0;
    }

    // Auto-focus chat input
    const textarea = document.getElementById('chatTextarea');
    if (textarea) textarea.focus();

    // Handle ?clone=<docId> opened from the standalone document viewer tab
    try {
        const params = new URLSearchParams(window.location.search || '');
        const cloneId = params.get('clone');
        if (cloneId) {
            cloneDocumentFromId(null, cloneId);
            if (window.history && window.history.replaceState) {
                params.delete('clone');
                const cleanUrl = window.location.pathname + (params.toString() ? '?' + params.toString() : '');
                window.history.replaceState({}, '', cleanUrl);
            }
        }
    } catch (err) {
        console.warn('Could not process clone query parameter:', err);
    }
});

/* ==========================================================================
   Markdown & Code Highlighting Engine
   ========================================================================== */

function initMarkdownAndHighlighting() {
    if (typeof marked !== 'undefined' && typeof marked.setOptions === 'function') {
        marked.setOptions({
            breaks: true,
            gfm: true,
            headerIds: false
        });
    }
}

function renderMarkdownText(rawMarkdown) {
    if (typeof marked === 'undefined') {
        return escapeHtml(rawMarkdown).replace(/\n/g, '<br>');
    }
    try {
        const html = typeof marked.parse === 'function'
            ? marked.parse(rawMarkdown)
            : marked(rawMarkdown);
        return enhanceMarkdownElements(html);
    } catch (e) {
        return escapeHtml(rawMarkdown).replace(/\n/g, '<br>');
    }
}

function enhanceMarkdownElements(html) {
    const template = document.createElement('template');
    template.innerHTML = html;
    const allowed = new Set('A B BLOCKQUOTE BR CODE DEL EM H1 H2 H3 H4 H5 H6 HR I LI OL P PRE S STRONG TABLE TBODY TD TH THEAD TR UL'.split(' '));
    for (const element of template.content.querySelectorAll('*')) {
        if (!allowed.has(element.tagName)) {
            element.replaceWith(document.createTextNode(element.textContent));
            continue;
        }
        for (const { name, value } of [...element.attributes]) {
            const localDocument = /^\/api\/documents\/[0-9a-f-]{36}\/(?:download|pdf)\/$/i.test(value);
            const safeLink = element.tagName === 'A' && name === 'href' &&
                (/^https?:\/\//i.test(value) || localDocument);
            const language = element.tagName === 'CODE' && name === 'class' && /^language-[\w+-]+$/.test(value);
            if (!safeLink && !language) element.removeAttribute(name);
        }
    }
    const tempDiv = document.createElement('div');
    tempDiv.appendChild(template.content);

    // 1. Enhance Code Blocks with Language Header & Copy Button
    tempDiv.querySelectorAll('pre code').forEach((codeBlock) => {
        const pre = codeBlock.parentElement;
        if (pre.parentElement && pre.parentElement.classList.contains('code-block-wrapper')) {
            return;
        }
        const codeText = codeBlock.textContent;

        if (typeof hljs !== 'undefined') {
            try {
                hljs.highlightElement(codeBlock);
            } catch (e) {
                // Ignore highlight errors
            }
        }

        let lang = 'code';
        const classes = codeBlock.className.split(' ');
        for (const c of classes) {
            if (c.startsWith('language-')) {
                lang = c.replace('language-', '');
                break;
            }
        }

        const wrapper = document.createElement('div');
        wrapper.className = 'code-block-wrapper';

        const header = document.createElement('div');
        header.className = 'code-header';
        header.innerHTML = `
            <span>${escapeHtml(lang)}</span>
            <button class="btn-copy-code" type="button" title="Copy code to clipboard">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                    <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                </svg>
                <span>Copy</span>
            </button>
        `;

        pre.parentNode.insertBefore(wrapper, pre);
        wrapper.appendChild(header);
        wrapper.appendChild(pre);
    });

    // 2. Enhance Tables with Header, Table Data Label & Copy Table Button
    tempDiv.querySelectorAll('table').forEach((table) => {
        if (table.parentElement && table.parentElement.classList.contains('table-responsive-wrapper')) {
            return;
        }

        const wrapper = document.createElement('div');
        wrapper.className = 'table-block-wrapper';

        const header = document.createElement('div');
        header.className = 'table-header';
        header.innerHTML = `
            <div class="table-title">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
                    <line x1="3" y1="9" x2="21" y2="9"></line>
                    <line x1="3" y1="15" x2="21" y2="15"></line>
                    <line x1="9" y1="3" x2="9" y2="21"></line>
                    <line x1="15" y1="3" x2="15" y2="21"></line>
                </svg>
                <span>Table Data</span>
            </div>
            <button class="btn-copy-table" type="button" title="Copy table data (Excel / Word / Sheets compatible)">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                    <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                </svg>
                <span>Copy Table</span>
            </button>
        `;

        const scrollContainer = document.createElement('div');
        scrollContainer.className = 'table-responsive-wrapper';

        table.parentNode.insertBefore(wrapper, table);
        scrollContainer.appendChild(table);
        wrapper.appendChild(header);
        wrapper.appendChild(scrollContainer);
    });

    return tempDiv.innerHTML;
}

function copyTableData(table, buttonElement) {
    if (!table) return;
    const rows = Array.from(table.querySelectorAll('tr'));
    if (rows.length === 0) return;

    const rowTexts = rows.map(row => {
        const cells = Array.from(row.querySelectorAll('th, td'));
        return cells.map(c => {
            let text = c.innerText.replace(/[\r\n]+/g, ' ').trim();
            if (text.includes('\t') || text.includes('"')) {
                text = `"${text.replace(/"/g, '""')}"`;
            }
            return text;
        }).join('\t');
    });

    const tsvContent = rowTexts.join('\n');
    copyToClipboard(tsvContent, buttonElement);
}
window.copyTableData = copyTableData;

function copyCompleteMessage(buttonElement) {
    const messageWrapper = buttonElement.closest('.message-content-wrapper');
    if (!messageWrapper) return;

    const bubble = messageWrapper.querySelector('.message-bubble');
    if (!bubble) return;

    let textToCopy = '';

    const renderedTarget = bubble.querySelector('.rendered-markdown');
    const rawScript = bubble.querySelector('.raw-markdown-data');

    const rawText = rawScript ? (rawScript.tagName === 'TEXTAREA' ? rawScript.value : rawScript.textContent) : '';
    if (renderedTarget && renderedTarget.dataset.raw) {
        textToCopy = renderedTarget.dataset.raw.trim();
    } else if (rawText && rawText.trim()) {
        textToCopy = rawText.trim();
    } else if (bubble.dataset.raw) {
        textToCopy = bubble.dataset.raw.trim();
    } else {
        // Fallback: clone bubble, remove headers and buttons, and grab innerText
        const clone = bubble.cloneNode(true);
        clone.querySelectorAll('.code-header, .table-header, .btn-copy-code, .btn-copy-table').forEach(el => el.remove());
        textToCopy = clone.innerText.trim();
    }

    if (textToCopy) {
        copyToClipboard(textToCopy, buttonElement);
    }
}
window.copyCompleteMessage = copyCompleteMessage;

function initExistingMessages() {
    document.querySelectorAll('.message-bubble.markdown-content').forEach((bubble) => {
        const rawScript = bubble.querySelector('.raw-markdown-data');
        const renderedTarget = bubble.querySelector('.rendered-markdown');
        if (renderedTarget) {
            let raw = '';
            if (rawScript) {
                raw = rawScript.tagName === 'TEXTAREA' ? rawScript.value : rawScript.textContent;
            } else {
                raw = bubble.getAttribute('data-raw') || '';
            }
            if (raw) {
                // Unescape any escaped unicode newlines or literals
                raw = raw.replace(/\\u000A/g, '\n').replace(/\\u000a/g, '\n');
                try {
                    renderedTarget.innerHTML = renderMarkdownText(raw);
                    renderedTarget.dataset.raw = raw;
                } catch (e) {
                    renderedTarget.innerHTML = '<p style="white-space: pre-wrap;">' + escapeHtml(raw) + '</p>';
                }
            }
        }
    });
}

function resumePendingGenerationIfNeeded() {
    const pendingRow = document.getElementById('pendingAssistantRow');
    if (!pendingRow || !activeConversationId) return;

    const bubbleTarget = pendingRow.querySelector('.rendered-markdown');
    const metricsContainer = pendingRow.querySelector('.message-metrics-bar');
    if (!bubbleTarget) return;

    const poll = async () => {
        try {
            const resp = await fetch(`/api/conversations/${activeConversationId}/pending/`, {
                cache: 'no-store'
            });
            if (!resp.ok) return;
            const data = await resp.json();
            if (data.content) {
                bubbleTarget.innerHTML = renderMarkdownText(data.content);
                bubbleTarget.dataset.raw = data.content;
                scrollToBottom();
            }
            if (!data.pending) {
                if (data.metrics && metricsContainer) {
                    displayPerformanceTelemetry(metricsContainer, data.metrics);
                }
                pendingRow.removeAttribute('id');
                return;
            }
        } catch (err) {
            console.warn('Pending generation poll failed:', err);
        }
        setTimeout(poll, 800);
    };

    setTimeout(poll, 400);
}

function copyToClipboard(text, buttonElement) {
    if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(() => showCopiedFeedback(buttonElement));
    } else {
        // Fallback for non-https or air-gapped intranet
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.left = '-999999px';
        document.body.appendChild(ta);
        ta.focus();
        ta.select();
        try {
            document.execCommand('copy');
            showCopiedFeedback(buttonElement);
        } catch (err) {
            console.error('Fallback copy failed', err);
        }
        document.body.removeChild(ta);
    }
}

function showCopiedFeedback(buttonElement) {
    const originalHtml = buttonElement.innerHTML;
    buttonElement.innerHTML = `
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <polyline points="20 6 9 17 4 12"></polyline>
        </svg>
        <span style="color:#10b981; font-weight:600;">Copied!</span>
    `;
    setTimeout(() => {
        buttonElement.innerHTML = originalHtml;
    }, 2000);
}

/* ==========================================================================
   Chat Interactions & Streaming Pipeline
   ========================================================================== */

let _confirmModalResolver = null;

function resolveConfirmModal(result) {
    const modal = document.getElementById('sarvatraConfirmModal');
    if (modal) modal.style.display = 'none';
    const resolver = _confirmModalResolver;
    _confirmModalResolver = null;
    if (typeof resolver === 'function') {
        resolver(Boolean(result));
    }
}

function showConfirmModal(message, options) {
    const opts = options || {};
    const modal = document.getElementById('sarvatraConfirmModal');
    const titleEl = document.getElementById('sarvatraConfirmTitle');
    const msgEl = document.getElementById('sarvatraConfirmMessage');
    const okBtn = document.getElementById('sarvatraConfirmOkBtn');
    if (!modal || !msgEl) {
        return Promise.resolve(false);
    }
    if (typeof _confirmModalResolver === 'function') {
        _confirmModalResolver(false);
        _confirmModalResolver = null;
    }
    if (titleEl) titleEl.textContent = opts.title || 'Confirm Action';
    msgEl.textContent = String(message || '');
    if (okBtn) {
        okBtn.textContent = opts.okLabel || 'Confirm';
        okBtn.style.background = opts.danger ? '#b91c1c' : '';
    }
    modal.style.display = 'flex';
    return new Promise((resolve) => {
        _confirmModalResolver = resolve;
    });
}
window.resolveConfirmModal = resolveConfirmModal;
window.showConfirmModal = showConfirmModal;

async function sendMessage() {
    if (isGenerating) {
        stopGeneration();
        return;
    }

    const textarea = document.getElementById('chatTextarea');
    const prompt = textarea.value.trim();
    const modelSelect = document.getElementById('modelSelect');
    const selectedModel = modelSelect ? modelSelect.value : 'llama3:latest';

    if (!prompt && stagedFiles.length === 0) {
        return;
    }
    if (stagedFiles.some(file => file.isUploading)) {
        showToast('Wait for the attachments to finish uploading.', 'error');
        return;
    }
    const selectedDraft = currentGeneratedDocId;
    const stationChange = prompt.match(/^(?:change|set|update)\s+(?:the\s+)?station\s+to\s+(.+?)(?=\s+and\s+(?:keep|leave|change|set|update)\b|[.;]?$)/i);
    const reviseStation = selectedDraft && stationChange && !stagedFiles.length;
    if (reviseStation) {
        const oldStation = getElText('docPaperStation', false) || '(blank)';
        const title = getElText('docPaperSubject', false) || 'Selected draft';
        const confirmed = await showConfirmModal(
            `${title}\nStation: ${oldStation} → ${stationChange[1].trim()}\nSave as a new Word version?`,
            { title: 'Update Station & Save Version', okLabel: 'Save New Version' }
        );
        if (!confirmed) return;
    }

    // Hide empty state if present
    const emptyState = document.getElementById('emptyState');
    if (emptyState) {
        emptyState.remove();
    }

    // Auto-create conversation if none is selected
    if (!activeConversationId) {
        try {
            const res = await fetch('/api/conversations/create/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                },
                body: JSON.stringify({
                    title: prompt.slice(0, 30) || 'New Conversation',
                    model_name: selectedModel,
                    force: true
                })
            });
            const data = await res.json();
            activeConversationId = data.id;
            history.pushState(null, '', `/c/${data.id}/`);
            addNewChatToSidebar(data.id, data.title);
        } catch (e) {
            showToast('Failed to initialize conversation: ' + e, 'error');
            return;
        }
    }

    // Update sidebar title if it's currently a placeholder
    if (activeConversationId) {
        const sideItem = document.getElementById(`chat-item-${activeConversationId}`);
        if (sideItem) {
            const titleSpan = sideItem.querySelector('.chat-item-title');
            const currentTitle = titleSpan ? titleSpan.textContent.trim() : '';
            if (currentTitle === 'New Chat' || currentTitle === 'New Conversation') {
                const newTitle = prompt.split('\n')[0].slice(0, 35) + (prompt.length > 35 ? '...' : '');
                if (titleSpan) {
                    titleSpan.textContent = newTitle;
                    titleSpan.title = newTitle;
                }
            }
        }
    }

    // Keep snapshot of staged files for this message
    const currentFiles = [...stagedFiles];
    stagedFiles = [];
    renderStagedFiles();

    // Append User Message to UI
    const userRow = appendUserMessageToUI(prompt, currentFiles);
    textarea.value = '';
    autoResizeTextarea(textarea);

    // Create Assistant Message Placeholder
    const assistantRow = createAssistantMessagePlaceholder();
    const fileIds = currentFiles.map(f => f.id);

    await streamChatTurn({
        url: `/api/conversations/${activeConversationId}/send/`,
        prompt: prompt,
        selectedModel: selectedModel,
        selectedDraft: selectedDraft,
        fileIds: fileIds,
        hasFiles: fileIds.length > 0,
        reviseStation: reviseStation,
        userRow: userRow,
        assistantRow: assistantRow
    });
}

async function streamChatTurn({
    url,
    prompt,
    selectedModel,
    selectedDraft,
    fileIds = [],
    hasFiles = false,
    reviseStation = false,
    userRow = null,
    assistantRow
}) {
    const bubbleTarget = assistantRow.querySelector('.rendered-markdown');
    const metricsContainer = assistantRow.querySelector('.message-metrics-bar');

    setGeneratingState(true);
    currentAbortController = new AbortController();

    let accumulatedText = '';

    try {
        const hostedNasEl = document.getElementById('searchHostedNas');
        const useHostedNas = Boolean(hostedNasEl && hostedNasEl.checked) &&
            !hasFiles && !reviseStation;
        const useFolder = !useHostedNas && nasSearch.connected && !hasFiles && !reviseStation;
        const passages = useFolder ? await nasSearch.find(prompt, currentAbortController.signal) : [];
        if (useFolder && !passages.length) {
            bubbleTarget.textContent = 'No matching passage was found in the supported files searched.';
            return;
        }
        nasSearch.showSources(bubbleTarget.parentElement, passages);
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                prompt: prompt,
                model_name: selectedModel,
                file_ids: fileIds,
                document_id: useFolder || useHostedNas ? null : selectedDraft,
                search_nas: Boolean(useHostedNas),
                nas_passages: passages.map(({name, line, location, excerpt}) => ({name, line, location, excerpt}))
            }),
            signal: currentAbortController.signal
        });

        if (!response.ok) {
            const detail = await response.json().catch(() => ({}));
            throw new Error(detail.error || `Server returned status ${response.status}`);
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder('utf-8');
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop(); // keep remainder

            for (const line of lines) {
                const trimmed = line.trim();
                if (!trimmed || !trimmed.startsWith('data: ')) continue;

                try {
                    const payload = JSON.parse(trimmed.slice(6));
                    if (payload.user_message_id && userRow) {
                        userRow.dataset.messageId = String(payload.user_message_id);
                    }
                    if (payload.nas_sources) {
                        nasSearch.showHostedSources(bubbleTarget.parentElement, payload.nas_sources);
                    }

                    if (payload.chunk) {
                        accumulatedText += payload.chunk;
                        bubbleTarget.innerHTML = renderMarkdownText(accumulatedText);
                        scrollToBottom();
                    }

                    if (payload.doc_updated) {
                        currentGeneratedDocId = payload.doc_updated.document_id;
                        const updateCard = document.createElement('div');
                        updateCard.className = 'chat-doc-updated-card';
                        updateCard.style.cssText = 'margin-top: 10px; padding: 10px 14px; background: rgba(15, 23, 42, 0.95); border: 1px solid #22c55e; border-radius: 8px; display: flex; align-items: center; justify-content: space-between; gap: 12px;';
                        updateCard.innerHTML = `
                            <div style="display: flex; align-items: center; gap: 10px;">
                                <div style="width: 28px; height: 28px; border-radius: 6px; background: #14532d; display: flex; align-items: center; justify-content: center; font-size: 14px; color: #22c55e;">✓</div>
                                <div>
                                    <div style="font-size: 0.82rem; font-weight: 600; color: #f8fafc;">${escapeHtml(payload.doc_updated.title || 'Official Document')} (v${payload.doc_updated.version})</div>
                                    <div style="font-size: 0.72rem; color: #86efac;">Word DOCX &amp; PDF recompiled with new parameters</div>
                                </div>
                            </div>
                            <div style="display: flex; gap: 6px;">
                                <button type="button" onclick="openPdfPreview('/api/documents/${payload.doc_updated.document_id}/pdf/')" class="btn-sec-cancel" style="padding: 5px 10px; font-size: 0.72rem; cursor: pointer;">Preview PDF</button>
                                <button type="button" onclick="window.location.href='/api/documents/${payload.doc_updated.document_id}/download/'" class="btn-sec-unlock" style="padding: 5px 10px; font-size: 0.72rem; cursor: pointer;">Download</button>
                            </div>
                        `;
                        bubbleTarget.parentElement.appendChild(updateCard);
                        if (typeof loadDocumentIntoStudio === 'function') {
                            loadDocumentIntoStudio(payload.doc_updated);
                            addDocumentToSidebar(payload.doc_updated);
                        }
                    }

                    if (payload.done && payload.metrics) {
                        displayPerformanceTelemetry(metricsContainer, payload.metrics);
                    }
                } catch (jsonErr) {
                    // Ignore transient chunk parse errors
                }
            }
        }

        // Final render check
        bubbleTarget.innerHTML = renderMarkdownText(accumulatedText);
        bubbleTarget.dataset.raw = accumulatedText;

        // Bridge: Offer one-click Document Formulation Studio if prompt contains document intent
        const detectedDoc = detectDocumentIntent(prompt);
        if (detectedDoc && !bubbleTarget.parentElement.querySelector('.chat-doc-suggestion-card')) {
            const safePrompt = prompt.replace(/'/g, "\\'").replace(/"/g, '&quot;');
            const suggestionCard = document.createElement('div');
            suggestionCard.className = 'chat-doc-suggestion-card';
            suggestionCard.style.cssText = 'margin-top: 10px; padding: 10px 14px; background: rgba(15, 23, 42, 0.9); border: 1px solid #3b82f6; border-radius: 8px; display: flex; align-items: center; justify-content: space-between; gap: 12px;';
            suggestionCard.innerHTML = `
                <div style="display: flex; align-items: center; gap: 10px;">
                    <div style="width: 28px; height: 28px; border-radius: 6px; background: #1e3a8a; display: flex; align-items: center; justify-content: center; font-size: 14px;">📄</div>
                    <div>
                        <div style="font-size: 0.82rem; font-weight: 600; color: #f8fafc;">Military Document Archetype: ${escapeHtml(detectedDoc.label)}</div>
                        <div style="font-size: 0.72rem; color: #94a3b8;">Format, digitally sign, and export authentic A4 DOCX/PDF with AES-256.</div>
                    </div>
                </div>
                <button type="button" onclick="startDocumentCreation('${detectedDoc.type}', '${safePrompt}')" class="btn-sec-unlock" style="padding: 6px 14px; font-size: 0.75rem; white-space: nowrap; cursor: pointer;">Open Studio</button>
            `;
            bubbleTarget.parentElement.appendChild(suggestionCard);
            scrollToBottom();
        }

    } catch (err) {
        if (err.name === 'AbortError') {
            const finalTxt = accumulatedText + '\n\n*(Generation stopped by user)*';
            bubbleTarget.innerHTML = renderMarkdownText(finalTxt);
            bubbleTarget.dataset.raw = finalTxt;
        } else {
            const finalTxt = accumulatedText + `\n\n**Error:** ${err.message}`;
            bubbleTarget.innerHTML = renderMarkdownText(finalTxt);
            bubbleTarget.dataset.raw = finalTxt;
        }
    } finally {
        setGeneratingState(false);
        currentAbortController = null;
        scrollToBottom();
    }
}

function cancelAllMessageEdits() {
    document.querySelectorAll('.message-row.is-editing').forEach(row => {
        cancelEditMessage(row);
    });
}

function startEditMessage(buttonElement) {
    if (isGenerating) {
        showToast('Please wait for or stop the current response before editing a message.', 'error');
        return;
    }

    const row = buttonElement.closest('.message-row.user');
    if (!row) return;

    const messageId = row.dataset.messageId;
    if (!activeConversationId || !messageId) {
        showToast('This message is not ready to edit yet. Please wait a moment and try again.', 'info');
        return;
    }

    const bubble = row.querySelector('.message-bubble');
    if (!bubble) return;

    cancelAllMessageEdits();

    const p = bubble.querySelector('p');
    const originalText = p ? p.textContent : bubble.textContent.trim();
    row.dataset.originalText = originalText;
    row.classList.add('is-editing');

    bubble.innerHTML = `
        <div class="msg-edit-box">
            <textarea class="msg-edit-textarea" rows="3"></textarea>
            <div class="msg-edit-actions">
                <span class="msg-edit-hint">Chat will continue from this edited message</span>
                <button type="button" class="btn-msg-edit-cancel">Cancel</button>
                <button type="button" class="btn-msg-edit-save">Save &amp; Submit</button>
            </div>
        </div>
    `;

    const editTextarea = bubble.querySelector('.msg-edit-textarea');
    const cancelBtn = bubble.querySelector('.btn-msg-edit-cancel');
    const saveBtn = bubble.querySelector('.btn-msg-edit-save');

    if (editTextarea) {
        editTextarea.value = originalText;
        editTextarea.style.height = 'auto';
        editTextarea.style.height = Math.min(Math.max(editTextarea.scrollHeight, 70), 260) + 'px';
        editTextarea.focus();
        editTextarea.setSelectionRange(editTextarea.value.length, editTextarea.value.length);

        editTextarea.addEventListener('input', () => {
            editTextarea.style.height = 'auto';
            editTextarea.style.height = Math.min(Math.max(editTextarea.scrollHeight, 70), 260) + 'px';
        });

        editTextarea.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                submitEditMessage(row);
            } else if (e.key === 'Escape') {
                e.preventDefault();
                cancelEditMessage(row);
            }
        });
    }

    if (cancelBtn) {
        cancelBtn.addEventListener('click', () => cancelEditMessage(row));
    }
    if (saveBtn) {
        saveBtn.addEventListener('click', () => submitEditMessage(row));
    }
}
window.startEditMessage = startEditMessage;

function cancelEditMessage(row) {
    if (!row || !row.classList.contains('is-editing')) return;
    const bubble = row.querySelector('.message-bubble');
    const originalText = row.dataset.originalText || '';
    if (bubble) {
        bubble.innerHTML = `<p style="white-space: pre-wrap;">${escapeHtml(originalText)}</p>`;
    }
    row.classList.remove('is-editing');
}

async function submitEditMessage(row) {
    if (!row || isGenerating) return;
    const messageId = row.dataset.messageId;
    const editTextarea = row.querySelector('.msg-edit-textarea');
    const newPrompt = editTextarea ? editTextarea.value.trim() : '';

    if (!newPrompt) {
        showToast('Message cannot be empty.', 'error');
        if (editTextarea) editTextarea.focus();
        return;
    }
    if (!activeConversationId || !messageId) {
        cancelEditMessage(row);
        return;
    }

    const bubble = row.querySelector('.message-bubble');
    if (bubble) {
        bubble.innerHTML = `<p style="white-space: pre-wrap;">${escapeHtml(newPrompt)}</p>`;
    }
    row.classList.remove('is-editing');
    row.dataset.originalText = newPrompt;

    // Discard all subsequent messages in the UI so the chat follows this path only
    while (row.nextElementSibling) {
        row.nextElementSibling.remove();
    }

    const modelSelect = document.getElementById('modelSelect');
    const selectedModel = modelSelect ? modelSelect.value : 'llama3:latest';
    const hasAttachments = row.querySelectorAll('.bubble-attachments .file-chip').length > 0;
    const assistantRow = createAssistantMessagePlaceholder();

    await streamChatTurn({
        url: `/api/conversations/${activeConversationId}/messages/${messageId}/edit/`,
        prompt: newPrompt,
        selectedModel: selectedModel,
        selectedDraft: null,
        fileIds: [],
        hasFiles: hasAttachments,
        reviseStation: false,
        userRow: row,
        assistantRow: assistantRow
    });
}

function stopGeneration() {
    if (currentAbortController) {
        currentAbortController.abort();
    }
}

function setGeneratingState(generating) {
    isGenerating = generating;
    const sendBtn = document.getElementById('btnSend');
    if (!sendBtn) return;

    if (generating) {
        sendBtn.classList.add('btn-stop');
        sendBtn.title = "Stop generation";
        sendBtn.innerHTML = `
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                <rect x="6" y="6" width="12" height="12" rx="2"></rect>
            </svg>
        `;
    } else {
        sendBtn.classList.remove('btn-stop');
        sendBtn.title = "Send Message";
        sendBtn.innerHTML = `
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <line x1="22" y1="2" x2="11" y2="13"></line>
                <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
            </svg>
        `;
    }
}

/* ==========================================================================
   UI DOM Helpers
   ========================================================================== */

function appendUserMessageToUI(content, files) {
    const wrapper = document.getElementById('messagesWrapper');
    const row = document.createElement('div');
    row.className = 'message-row user';

    let attachmentsHtml = '';
    if (files && files.length > 0) {
        attachmentsHtml = '<div class="bubble-attachments">';
        for (const f of files) {
            attachmentsHtml += `
                <div class="file-chip">
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                        <polyline points="14 2 14 8 20 8"></polyline>
                    </svg>
                    <span>${escapeHtml(f.name)}</span>
                    <span style="color:var(--text-muted)">(${escapeHtml(f.size)})</span>
                </div>
            `;
        }
        attachmentsHtml += '</div>';
    }

    row.innerHTML = `
        <div class="message-avatar">${window.USER_INITIAL || 'U'}</div>
        <div class="message-content-wrapper">
            ${attachmentsHtml}
            <div class="message-bubble">
                <p style="white-space: pre-wrap;">${escapeHtml(content)}</p>
            </div>
            <div class="message-actions-bar">
                <button type="button" class="btn-edit-msg" title="Edit message and continue from here" onclick="startEditMessage(this)">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M17 3a2.828 2.828 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z"></path>
                    </svg>
                    <span>Edit</span>
                </button>
                <button type="button" class="btn-copy-msg" title="Copy complete message" onclick="copyCompleteMessage(this)">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                        <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                    </svg>
                    <span>Copy</span>
                </button>
            </div>
        </div>
    `;

    wrapper.appendChild(row);
    scrollToBottom();
    return row;
}

function createAssistantMessagePlaceholder() {
    const wrapper = document.getElementById('messagesWrapper');
    const row = document.createElement('div');
    row.className = 'message-row assistant';

    row.innerHTML = `
        <div class="message-avatar"><span class="assistant-badge">AI</span></div>
        <div class="message-content-wrapper">
            <div class="message-bubble markdown-content">
                <div class="rendered-markdown">
                    <div class="typing-indicator">
                        <span class="typing-dot"></span>
                        <span class="typing-dot"></span>
                        <span class="typing-dot"></span>
                    </div>
                </div>
            </div>
            <div class="message-actions-bar">
                <button type="button" class="btn-copy-msg" title="Copy complete message" onclick="copyCompleteMessage(this)">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                        <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                    </svg>
                    <span>Copy</span>
                </button>
                <div class="message-metrics-bar"></div>
            </div>
        </div>
    `;

    wrapper.appendChild(row);
    scrollToBottom();
    return row;
}

function displayPerformanceTelemetry(container, metrics) {
    if (!container || !metrics) return;

    let html = '';
    if (metrics.total_time) {
        html += `<span class="metric-pill speed" title="Total response generation time">${metrics.total_time}s</span>`;
    }
    if (metrics.tokens_per_second) {
        html += `<span class="metric-pill speed" title="Generation speed">${metrics.tokens_per_second} tok/s</span>`;
    }
    if (metrics.eval_count) {
        html += `<span class="metric-pill" title="Tokens evaluated">${metrics.eval_count} tok</span>`;
    }
    if (metrics.load_time) {
        html += `<span class="metric-pill" title="Model load latency">load: ${metrics.load_time}s</span>`;
    }
    if (metrics.model) {
        html += `<span class="metric-pill model">${escapeHtml(metrics.model)}</span>`;
    }

    container.innerHTML = html;
}

/* ==========================================================================
   File Upload Handling
   ========================================================================== */

async function handleFileSelect(event) {
    const files = event.target.files;
    if (!files || files.length === 0) return;

    for (const file of files) {
        await uploadSingleFile(file);
    }
    event.target.value = ''; // Reset input
}

async function uploadSingleFile(file) {
    const formData = new FormData();
    formData.append('file', file);
    if (activeConversationId) {
        formData.append('conversation_id', activeConversationId);
    }

    // Temporary placeholder badge
    const tempId = 'temp-' + Date.now();
    stagedFiles.push({
        id: tempId,
        name: file.name,
        size: 'Uploading...',
        isUploading: true
    });
    renderStagedFiles();

    try {
        const response = await fetch('/api/upload/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCsrfToken()
            },
            body: formData
        });

        const data = await response.json();
        if (response.ok) {
            // Replace placeholder with saved file
            const idx = stagedFiles.findIndex(f => f.id === tempId);
            if (idx !== -1) {
                stagedFiles[idx] = {
                    id: data.id,
                    name: data.name,
                    size: data.size,
                    preview: data.preview,
                    charCount: data.char_count
                };
            }
        } else {
            showToast('File upload failed: ' + (data.error || 'Unknown error'), 'error');
            stagedFiles = stagedFiles.filter(f => f.id !== tempId);
        }
    } catch (e) {
        showToast('File upload failed: ' + e, 'error');
        stagedFiles = stagedFiles.filter(f => f.id !== tempId);
    }

    renderStagedFiles();
}

function renderStagedFiles() {
    const bar = document.getElementById('stagedFilesBar');
    if (!bar) return;

    if (stagedFiles.length === 0) {
        bar.innerHTML = '';
        return;
    }

    let html = '';
    stagedFiles.forEach((f, idx) => {
        let statusBadge = '';
        if (f.isUploading) {
            statusBadge = '<span style="color:var(--text-muted); font-size:0.75rem;">Uploading...</span>';
        } else if (f.charCount > 0) {
            statusBadge = `<span style="color:#10b981; font-size:0.75rem; font-weight:600;">✓ ${f.charCount.toLocaleString()} chars</span>`;
        } else {
            statusBadge = '<span style="color:#f59e0b; font-size:0.75rem;" title="No selectable text found (image scan)">⚠️ 0 text chars</span>';
        }

        const tooltip = f.preview ? `Extracted preview:\n${f.preview}` : f.name;

        html += `
            <div class="staged-file-badge" title="${escapeHtml(tooltip)}">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                    <polyline points="14 2 14 8 20 8"></polyline>
                </svg>
                <span>${escapeHtml(f.name)} (${escapeHtml(f.size)})</span>
                ${statusBadge}
                <button type="button" class="btn-remove-staged-file" onclick="removeStagedFile(${idx})" title="Remove attachment">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <line x1="18" y1="6" x2="6" y2="18"></line>
                        <line x1="6" y1="6" x2="18" y2="18"></line>
                    </svg>
                </button>
            </div>
        `;
    });

    bar.innerHTML = html;
}

function removeStagedFile(index) {
    stagedFiles.splice(index, 1);
    renderStagedFiles();
}

function setupDragAndDrop() {
    const dropArea = document.querySelector('.chat-workspace');
    if (!dropArea) return;

    ['dragenter', 'dragover'].forEach(eventName => {
        dropArea.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropArea.style.border = '2px dashed #3b82f6';
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropArea.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropArea.style.border = 'none';
        }, false);
    });

    dropArea.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files && files.length > 0) {
            for (const file of files) {
                uploadSingleFile(file);
            }
        }
    });
}

/* ==========================================================================
   Conversations & Model Management
   ========================================================================== */

function setupEventHandlers() {
    // New chat button
    const btnNewChat = document.getElementById('btnNewChat');
    if (btnNewChat) {
        btnNewChat.addEventListener('click', (e) => {
            e.preventDefault();
            startNewConversation();
        });
    }

    // Refresh models button
    const btnRefreshModels = document.getElementById('btnRefreshModels');
    if (btnRefreshModels) {
        btnRefreshModels.addEventListener('click', refreshModels);
    }

    // Global click listener: clicking outside cancels any active inline rename or delete confirmation
    document.addEventListener('click', (e) => {
        if (!e.target.closest('.chat-item-inline-edit') && !e.target.closest('.chat-item-delete-confirm') && !e.target.closest('.btn-icon-sm')) {
            cancelAllInlineActions();
        }
    });
}

function initSidebarState() {
    try {
        const collapsed = localStorage.getItem('sarvatra_sidebar_collapsed') === 'true';
        setSidebarCollapsed(collapsed, false);
        const savedTab = localStorage.getItem('sarvatra_sidebar_tab') || 'chats';
        switchSidebarTab(savedTab, false);
    } catch (e) {}
}

function setSidebarCollapsed(collapsed, persist = true) {
    const layout = document.getElementById('appLayout');
    if (!layout) return;
    layout.classList.toggle('sidebar-collapsed', Boolean(collapsed));
    if (persist) {
        try {
            localStorage.setItem('sarvatra_sidebar_collapsed', collapsed ? 'true' : 'false');
        } catch (e) {}
    }
}

function toggleSidebar() {
    const layout = document.getElementById('appLayout');
    if (!layout) return;
    setSidebarCollapsed(!layout.classList.contains('sidebar-collapsed'));
}
window.toggleSidebar = toggleSidebar;

function switchSidebarTab(tabName, persist = true) {
    const target = tabName === 'documents' ? 'documents' : 'chats';
    const tabBtns = document.querySelectorAll('.sidebar-tab-btn');
    const tabPanels = document.querySelectorAll('.sidebar-tab-panel');
    tabBtns.forEach((btn) => {
        const isActive = btn.getAttribute('data-tab') === target;
        btn.classList.toggle('active', isActive);
        btn.setAttribute('aria-selected', isActive ? 'true' : 'false');
    });
    tabPanels.forEach((panel) => {
        const isActive = panel.getAttribute('data-tab-panel') === target;
        panel.classList.toggle('active', isActive);
    });
    if (persist) {
        try {
            localStorage.setItem('sarvatra_sidebar_tab', target);
        } catch (e) {}
    }
}
window.switchSidebarTab = switchSidebarTab;

function handleChatItemClick(event, url) {
    // If clicking on an input or inline action button, do not navigate
    if (event.target.closest('.chat-item-inline-edit') || event.target.closest('.chat-item-delete-confirm') || event.target.closest('.chat-item-actions')) {
        return;
    }
    const item = event.currentTarget;
    if (item && (item.classList.contains('inline-editing') || item.classList.contains('inline-deleting'))) {
        return;
    }
    window.location.href = url;
}
window.handleChatItemClick = handleChatItemClick;

function cancelAllInlineActions() {
    // Restore any inline editing
    document.querySelectorAll('.chat-item.inline-editing').forEach(item => {
        const id = item.id.replace('chat-item-', '');
        cancelInlineRename(null, id);
    });
    // Restore any inline delete confirmations for chats and documents
    document.querySelectorAll('.chat-item.inline-deleting').forEach(item => {
        const id = item.id.replace('chat-item-', '');
        cancelInlineDelete(null, id);
    });
    document.querySelectorAll('.doc-sidebar-item.inline-deleting').forEach(item => {
        const id = item.getAttribute('data-doc-id') || item.id.replace('doc-item-', '');
        cancelInlineDocDelete(null, id);
    });
}

/* --- Inline Rename (Happens in place in sidebar) --- */

function startInlineRename(event, id) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    cancelAllInlineActions();

    const item = document.getElementById(`chat-item-${id}`);
    if (!item) return;

    const titleSpan = item.querySelector('.chat-item-title');
    const currentTitle = titleSpan ? titleSpan.textContent.trim() : 'Conversation';

    item.dataset.originalTitle = currentTitle;
    item.classList.add('inline-editing');

    item.innerHTML = `
        <div class="chat-item-inline-edit" onclick="event.stopPropagation()">
            <input type="text" class="chat-rename-input" id="rename-input-${id}" value="${escapeHtml(currentTitle)}" maxlength="100" />
            <button type="button" class="btn-inline-action btn-inline-save" title="Save" onclick="saveInlineRename(event, '${id}')">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                    <polyline points="20 6 9 17 4 12"></polyline>
                </svg>
            </button>
            <button type="button" class="btn-inline-action btn-inline-cancel" title="Cancel" onclick="cancelInlineRename(event, '${id}')">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                    <line x1="18" y1="6" x2="6" y2="18"></line>
                    <line x1="6" y1="6" x2="18" y2="18"></line>
                </svg>
            </button>
        </div>
    `;

    const input = document.getElementById(`rename-input-${id}`);
    if (input) {
        input.focus();
        input.select();
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                saveInlineRename(e, id);
            } else if (e.key === 'Escape') {
                e.preventDefault();
                cancelInlineRename(e, id);
            }
        });
    }
}
window.startInlineRename = startInlineRename;

async function saveInlineRename(event, id) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    const item = document.getElementById(`chat-item-${id}`);
    if (!item) return;

    const input = document.getElementById(`rename-input-${id}`);
    const newTitle = input ? input.value.trim() : '';
    const originalTitle = item.dataset.originalTitle || 'Conversation';

    if (!newTitle || newTitle === originalTitle) {
        cancelInlineRename(event, id);
        return;
    }

    try {
        const res = await fetch(`/api/conversations/${id}/rename/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({ title: newTitle })
        });

        if (res.ok) {
            const data = await res.json();
            renderNormalChatItem(item, id, data.title);
            if (activeConversationId === id) {
                const headerTitle = document.getElementById('currentChatTitle');
                if (headerTitle) headerTitle.textContent = data.title;
                document.title = `${data.title} - Sarvatra AI`;
            }
        } else {
            const errData = await res.json().catch(() => ({}));
            showToast('Rename failed: ' + (errData.message || res.statusText), 'error');
            cancelInlineRename(event, id);
        }
    } catch (e) {
        showToast('Rename failed: ' + e, 'error');
        cancelInlineRename(event, id);
    }
}
window.saveInlineRename = saveInlineRename;

function cancelInlineRename(event, id) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    const item = document.getElementById(`chat-item-${id}`);
    if (!item) return;
    const title = item.dataset.originalTitle || 'Conversation';
    renderNormalChatItem(item, id, title);
}
window.cancelInlineRename = cancelInlineRename;

/* --- Inline Delete (Nearby delete button, no browser prompt) --- */

function startInlineDelete(event, id) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    cancelAllInlineActions();

    const item = document.getElementById(`chat-item-${id}`);
    if (!item) return;

    const titleSpan = item.querySelector('.chat-item-title');
    const title = titleSpan ? titleSpan.textContent.trim() : 'Conversation';
    item.dataset.originalTitle = title;

    item.classList.add('inline-deleting');

    // Replace the actions area with an inline confirmation bar right next to the delete button
    const actionsArea = item.querySelector('.chat-item-actions');
    if (actionsArea) {
        actionsArea.style.display = 'flex';
        actionsArea.innerHTML = `
            <div class="chat-item-delete-confirm" onclick="event.stopPropagation()">
                <span class="delete-confirm-label">Delete?</span>
                <button type="button" class="btn-inline-action btn-inline-delete" title="Confirm Delete" onclick="confirmInlineDelete(event, '${id}')">
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                        <polyline points="20 6 9 17 4 12"></polyline>
                    </svg>
                </button>
                <button type="button" class="btn-inline-action btn-inline-cancel" title="Cancel" onclick="cancelInlineDelete(event, '${id}')">
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                        <line x1="18" y1="6" x2="6" y2="18"></line>
                        <line x1="6" y1="6" x2="18" y2="18"></line>
                    </svg>
                </button>
            </div>
        `;
    }
}
window.startInlineDelete = startInlineDelete;

async function confirmInlineDelete(event, id) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    const item = document.getElementById(`chat-item-${id}`);

    try {
        const res = await fetch(`/api/conversations/${id}/delete/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            }
        });

        if (res.ok) {
            if (item) item.remove();
            if (activeConversationId === id) {
                window.location.href = '/';
            } else {
                const nav = document.getElementById('conversationsNav');
                if (nav && nav.querySelectorAll('.chat-item').length === 0) {
                    const notice = document.createElement('div');
                    notice.className = 'no-chats-notice';
                    notice.style.cssText = 'padding: 16px; color: var(--text-muted); font-size: 0.85rem; text-align: center;';
                    notice.textContent = 'No chats yet. Start a new one!';
                    nav.appendChild(notice);
                }
            }
        } else {
            const errData = await res.json().catch(() => ({}));
            showToast('Delete failed: ' + (errData.message || res.statusText), 'error');
            cancelInlineDelete(event, id);
        }
    } catch (e) {
        showToast('Delete failed: ' + e, 'error');
        cancelInlineDelete(event, id);
    }
}
window.confirmInlineDelete = confirmInlineDelete;

function cancelInlineDelete(event, id) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    const item = document.getElementById(`chat-item-${id}`);
    if (!item) return;

    item.classList.remove('inline-deleting');
    const titleSpan = item.querySelector('.chat-item-title');
    const title = titleSpan ? titleSpan.textContent.trim() : (item.dataset.originalTitle || 'Conversation');
    renderNormalChatItem(item, id, title);
}
window.cancelInlineDelete = cancelInlineDelete;

function renderNormalChatItem(item, id, title) {
    item.classList.remove('inline-editing');
    item.classList.remove('inline-deleting');
    item.innerHTML = `
        <span class="chat-item-title" title="${escapeHtml(title)}">${escapeHtml(title)}</span>
        <div class="chat-item-actions">
            <button type="button" class="btn-icon-sm rename-chat-btn" data-id="${id}" title="Rename" onclick="startInlineRename(event, '${id}')">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M17 3a2.828 2.828 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z"></path>
                </svg>
            </button>
            <button type="button" class="btn-icon-sm delete delete-chat-btn" data-id="${id}" title="Delete" onclick="startInlineDelete(event, '${id}')">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <polyline points="3 6 5 6 21 6"></polyline>
                    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                </svg>
            </button>
        </div>
    `;
}

/* --- Document Sidebar Click & Inline Delete --- */

function handleDocItemClick(event, docId, isLocked) {
    if (event.target.closest('.doc-item-actions') || event.target.closest('.chat-item-delete-confirm')) {
        return;
    }
    const item = event.currentTarget;
    if (item && item.classList.contains('inline-deleting')) {
        return;
    }
    handleArchiveDocumentClick(event, docId, isLocked);
}
window.handleDocItemClick = handleDocItemClick;

function startInlineDocDelete(event, id) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    cancelAllInlineActions();

    const item = document.getElementById(`doc-item-${id}`) || document.querySelector(`.doc-sidebar-item[data-doc-id="${id}"]`);
    if (!item) return;

    item.classList.add('inline-deleting');
    const actionsArea = item.querySelector('.doc-item-actions');
    if (actionsArea) {
        actionsArea.innerHTML = `
            <div class="chat-item-delete-confirm" onclick="event.stopPropagation()">
                <span class="delete-confirm-label">Delete?</span>
                <button type="button" class="btn-inline-action btn-inline-delete" title="Confirm Delete" onclick="confirmInlineDocDelete(event, '${id}')">
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                        <polyline points="20 6 9 17 4 12"></polyline>
                    </svg>
                </button>
                <button type="button" class="btn-inline-action btn-inline-cancel" title="Cancel" onclick="cancelInlineDocDelete(event, '${id}')">
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                        <line x1="18" y1="6" x2="6" y2="18"></line>
                        <line x1="6" y1="6" x2="18" y2="18"></line>
                    </svg>
                </button>
            </div>
        `;
    }
}
window.startInlineDocDelete = startInlineDocDelete;

async function confirmInlineDocDelete(event, id) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    const item = document.getElementById(`doc-item-${id}`) || document.querySelector(`.doc-sidebar-item[data-doc-id="${id}"]`);

    try {
        const res = await fetch(`/api/documents/${id}/delete/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            }
        });

        if (res.ok) {
            if (item) item.remove();
            if (currentGeneratedDocId === id) {
                currentGeneratedDocId = null;
                currentGeneratedDocTitle = '';
            }
            const list = document.getElementById('sidebarDocList');
            const badge = document.getElementById('docCountBadge');
            const remaining = list ? list.querySelectorAll('.doc-sidebar-item').length : 0;
            if (badge) badge.textContent = remaining;
            if (list && remaining === 0) {
                const notice = document.createElement('div');
                notice.className = 'no-docs-notice';
                notice.style.cssText = 'padding: 16px 12px; color: var(--text-muted); font-size: 0.85rem; text-align: center;';
                notice.textContent = 'No documents created yet.';
                list.appendChild(notice);
            }
        } else {
            const errData = await res.json().catch(() => ({}));
            showToast('Delete failed: ' + (errData.error || errData.message || res.statusText), 'error');
            cancelInlineDocDelete(event, id);
        }
    } catch (e) {
        showToast('Delete failed: ' + e, 'error');
        cancelInlineDocDelete(event, id);
    }
}
window.confirmInlineDocDelete = confirmInlineDocDelete;

function cancelInlineDocDelete(event, id) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    const item = document.getElementById(`doc-item-${id}`) || document.querySelector(`.doc-sidebar-item[data-doc-id="${id}"]`);
    if (!item) return;

    item.classList.remove('inline-deleting');
    const actionsArea = item.querySelector('.doc-item-actions');
    if (actionsArea) {
        actionsArea.innerHTML = `
            <button type="button" class="btn-icon-sm delete delete-doc-btn" data-id="${id}" title="Delete document" onclick="startInlineDocDelete(event, '${id}')">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <polyline points="3 6 5 6 21 6"></polyline>
                    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                </svg>
            </button>
        `;
    }
}
window.cancelInlineDocDelete = cancelInlineDocDelete;

async function startNewConversation() {
    if (isGenerating) {
        stopGeneration();
    }

    // Reset any staged attachments
    stagedFiles = [];
    renderStagedFiles();

    const btnNewChat = document.getElementById('btnNewChat');
    if (btnNewChat) {
        btnNewChat.style.opacity = '0.6';
        btnNewChat.style.pointerEvents = 'none';
    }

    // Check if we are already in an empty conversation (no messages)
    const existingMessages = document.querySelectorAll('.message-row');
    if (activeConversationId && existingMessages.length === 0) {
        const ta = document.getElementById('chatTextarea');
        if (ta) {
            ta.value = '';
            ta.focus();
        }
        if (btnNewChat) {
            btnNewChat.style.opacity = '1';
            btnNewChat.style.pointerEvents = 'auto';
        }
        return;
    }

    const modelSelect = document.getElementById('modelSelect');
    const selectedModel = modelSelect ? modelSelect.value : 'llama3:latest';

    try {
        const res = await fetch('/api/conversations/create/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                title: 'New Conversation',
                model_name: selectedModel
            })
        });

        if (res.ok) {
            const data = await res.json();
            if (data && data.id) {
                window.location.href = `/c/${data.id}/`;
                return;
            }
        }
    } catch (e) {
        console.error('Error creating conversation:', e);
    } finally {
        if (btnNewChat) {
            btnNewChat.style.opacity = '1';
            btnNewChat.style.pointerEvents = 'auto';
        }
    }

    // Fallback: navigate to home
    window.location.href = '/';
}
window.startNewConversation = startNewConversation;

async function refreshModels() {
    const btn = document.getElementById('btnRefreshModels');
    if (btn) btn.style.transform = 'rotate(180deg)';

    try {
        const res = await fetch('/api/models/');
        const data = await res.json();

        // Update dropdown
        const select = document.getElementById('modelSelect');
        const currentVal = select.value;
        select.innerHTML = '';

        if (data.models && data.models.length > 0) {
            data.models.forEach(m => {
                const opt = document.createElement('option');
                opt.value = m;
                opt.textContent = m;
                if (m === currentVal) opt.selected = true;
                select.appendChild(opt);
            });
        } else {
            const opt = document.createElement('option');
            opt.value = 'llama3:latest';
            opt.textContent = 'No models detected';
            select.appendChild(opt);
        }

        // Update status badge
        const badge = document.getElementById('aiStatusBadge');
        const text = document.getElementById('aiStatusText');
        if (badge && text) {
            if (data.healthy) {
                badge.className = 'status-indicator status-online';
                text.textContent = 'Local Online';
            } else {
                badge.className = 'status-indicator status-offline';
                text.textContent = 'Offline';
            }
        }

    } catch (e) {
        console.error('Failed to reload models', e);
    } finally {
        if (btn) {
            setTimeout(() => { btn.style.transform = 'none'; }, 300);
        }
    }
}

function addNewChatToSidebar(id, title) {
    const nav = document.getElementById('conversationsNav');
    if (!nav) return;

    // Remove empty notice if present
    const emptyNotice = nav.querySelector('.no-chats-notice');
    if (emptyNotice) {
        emptyNotice.remove();
    }

    const item = document.createElement('div');
    item.className = 'chat-item active';
    item.id = `chat-item-${id}`;
    item.style.cursor = 'pointer';
    item.onclick = (e) => { handleChatItemClick(e, `/c/${id}/`); };
    renderNormalChatItem(item, id, title);

    // Remove active class from others
    nav.querySelectorAll('.chat-item').forEach(i => i.classList.remove('active'));

    const sectionTitle = nav.querySelector('.nav-section-title');
    if (sectionTitle && sectionTitle.nextSibling) {
        nav.insertBefore(item, sectionTitle.nextSibling);
    } else {
        nav.appendChild(item);
    }
}

/* ==========================================================================
   Utilities
   ========================================================================== */

function handleTextareaKeydown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

function autoResizeTextarea(textarea) {
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 200) + 'px';
}

function setPrompt(text) {
    const ta = document.getElementById('chatTextarea');
    if (ta) {
        ta.value = text;
        autoResizeTextarea(ta);
        ta.focus();
    }
}

function scrollToBottom() {
    const container = document.getElementById('messagesContainer');
    if (container) {
        container.scrollTop = container.scrollHeight;
    }
}

function setupCopyButtonDelegation() {
    // Document-level event delegation for Copy Buttons (Code, Table, Message)
    document.addEventListener('click', (e) => {
        // Copy Code button
        const copyCodeBtn = e.target.closest('.btn-copy-code');
        if (copyCodeBtn) {
            e.preventDefault();
            e.stopPropagation();
            const wrapper = copyCodeBtn.closest('.code-block-wrapper');
            if (wrapper) {
                const codeEl = wrapper.querySelector('pre code') || wrapper.querySelector('pre');
                if (codeEl) copyToClipboard(codeEl.textContent, copyCodeBtn);
            }
            return;
        }

        // Copy Table button
        const copyTableBtn = e.target.closest('.btn-copy-table');
        if (copyTableBtn) {
            e.preventDefault();
            e.stopPropagation();
            const wrapper = copyTableBtn.closest('.table-block-wrapper');
            if (wrapper) {
                const table = wrapper.querySelector('table');
                if (table) copyTableData(table, copyTableBtn);
            }
            return;
        }

        // Copy Message button
        const copyMsgBtn = e.target.closest('.btn-copy-msg');
        if (copyMsgBtn) {
            e.preventDefault();
            e.stopPropagation();
            copyCompleteMessage(copyMsgBtn);
            return;
        }
    });
}

function escapeHtml(text) {
    if (!text) return '';
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.toString().replace(/[&<>"']/g, m => map[m]);
}


/* ==========================================================================
   Document Creation Agent Engine (Option Picking & 1-LLM DOCX Generation)
   ========================================================================== */

let currentDocType = 'formal_letter';
let currentDocSession = null;
let currentGeneratedDocId = null;
let currentGeneratedDocTitle = '';
let currentGeneratedDocContent = '';
let currentSuggestedPdfFilename = '';
let currentDocIsLocked = false;
let currentDocLockHint = '';
let currentDocEncryptExport = false;
let pendingUnlockDocId = null;
let activeSessionPasscode = '';

let isDocumentDirty = false;
let paperAutoSaveTimer = null;
let currentPreviewSigStyle = window.USER_SIG_STYLE || 'military';

function getDocTypeSvg(type) {
    switch (type) {
        case 'formal_letter':
            return '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"></path><polyline points="22,6 12,13 2,6"></polyline></svg>';
        case 'office_memo':
            return '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"></path><rect x="8" y="2" width="8" height="4" rx="1" ry="1"></rect></svg>';
        case 'meeting_minutes':
            return '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>';
        case 'office_note':
            return '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>';
        case 'office_order':
            return '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>';
        case 'technical_report':
            return '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>';
        case 'leave_application':
            return '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><path d="M9 14l2 2 4-4"></path></svg>';
        case 'weekly_report':
            return '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="8" y1="2" x2="8" y2="6"></line><line x1="16" y1="2" x2="16" y2="6"></line><line x1="7" y1="12" x2="17" y2="12"></line><line x1="7" y1="16" x2="13" y2="16"></line></svg>';
        default:
            return '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline></svg>';
    }
}

const CLASSIFICATION_LEVELS = [
    { key: 'NONE', label: 'NONE', btnClass: 'class-none', stampClass: 'stamp-none' },
    { key: 'CONFIDENTIAL', label: 'CONFIDENTIAL', btnClass: 'class-confidential', stampClass: 'stamp-confidential' },
    { key: 'RESTRICTED', label: 'RESTRICTED', btnClass: 'class-restricted', stampClass: 'stamp-restricted' },
    { key: 'SECRET', label: 'SECRET', btnClass: 'class-secret', stampClass: 'stamp-secret' },
    { key: 'UNCLASSIFIED', label: 'UNCLASSIFIED', btnClass: 'class-unclassified', stampClass: 'stamp-unclassified' }
];

let currentClassification = 'NONE';

function cycleClassification() {
    const currentIndex = CLASSIFICATION_LEVELS.findIndex(c => c.key === currentClassification);
    const nextIndex = (currentIndex + 1) % CLASSIFICATION_LEVELS.length;
    currentClassification = CLASSIFICATION_LEVELS[nextIndex].key;
    applyClassificationState();
}

function setClassification(levelKey) {
    const target = CLASSIFICATION_LEVELS.find(c => c.key === levelKey);
    if (target) {
        currentClassification = target.key;
    } else {
        currentClassification = 'NONE';
    }
    applyClassificationState();
}

function applyClassificationState() {
    const current = CLASSIFICATION_LEVELS.find(c => c.key === currentClassification) || CLASSIFICATION_LEVELS[0];
    const btn = document.getElementById('btnToggleClass');
    const textEl = document.getElementById('currentClassText');
    const selectEl = document.getElementById('selectClassification');

    if (textEl) {
        textEl.textContent = current.label;
    }

    if (btn) {
        btn.className = `studio-class-btn ${current.btnClass}`;
        btn.setAttribute('title', `Active: ${current.label} (Click to toggle)`);
    }

    if (selectEl) {
        selectEl.className = `studio-class-select ${current.btnClass}`;
        if (selectEl.value !== current.key) {
            selectEl.value = current.key;
        }
    }

    // Update Paper sheet stamps (Hide completely if NONE)
    const topStamp = document.getElementById('docPaperClassTop');
    const bottomStamp = document.getElementById('docPaperClassBottom');
    [topStamp, bottomStamp].forEach(el => {
        if (el) {
            if (current.key === 'NONE') {
                el.style.display = 'none';
                el.textContent = '';
            } else {
                el.style.display = '';
                el.textContent = current.label;
                el.className = `paper-classified-badge ${current.stampClass}`;
            }
        }
    });
    const footerWrap = bottomStamp ? bottomStamp.parentElement : null;
    if (footerWrap && footerWrap.classList.contains('paper-classified-footer')) {
        footerWrap.style.marginTop = current.key === 'NONE' ? '8px' : '24px';
    }
}

function triggerStudioDatePicker(e) {
    const picker = document.getElementById('formDatePicker');
    if (!picker) return;
    if (typeof picker.showPicker === 'function') {
        try {
            picker.showPicker();
            return;
        } catch (err) {}
    }
    picker.focus();
}

function handleDatePickerClick(e) {
    const picker = e.target || document.getElementById('formDatePicker');
    if (picker && typeof picker.showPicker === 'function') {
        try {
            picker.showPicker();
        } catch (err) {}
    }
}

function syncDateToPicker(dateStr) {
    if (!dateStr) return;
    const picker = document.getElementById('formDatePicker');
    if (!picker) return;
    const clean = dateStr.trim();
    if (/^\d{4}-\d{2}-\d{2}$/.test(clean)) {
        picker.value = clean;
        return;
    }
    const months = { jan: '01', feb: '02', mar: '03', apr: '04', may: '05', jun: '06', jul: '07', aug: '08', sep: '09', oct: '10', nov: '11', dec: '12' };
    const match = clean.match(/^(\d{1,2})\s+([A-Za-z]{3})\s+(\d{4})$/);
    if (match) {
        const d = match[1].padStart(2, '0');
        const m = months[match[2].toLowerCase()] || '01';
        const y = match[3];
        picker.value = `${y}-${m}-${d}`;
    }
}

function onDateSelected(isoValue) {
    if (!isoValue) return;
    const parts = isoValue.split('-');
    if (parts.length === 3) {
        const year = parts[0];
        const monthIndex = parseInt(parts[1], 10) - 1;
        const day = parts[2];
        const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
        const formatted = `${day} ${months[monthIndex]} ${year}`;
        const displayText = document.getElementById('formDateText');
        const hiddenInput = document.getElementById('formDate');
        const paperDate = document.getElementById('docPaperDate');
        const paperSignDate = document.getElementById('docPaperSignDate');

        if (displayText) displayText.textContent = formatted;
        if (hiddenInput) hiddenInput.value = formatted;
        if (paperDate) paperDate.textContent = formatted;
        if (paperSignDate) paperSignDate.textContent = formatted;

        if (typeof saveDocumentContentChanges === 'function' && typeof currentGeneratedDocId !== 'undefined' && currentGeneratedDocId) {
            saveDocumentContentChanges();
        }
    }
}

window.setClassification = setClassification;
window.cycleClassification = cycleClassification;
window.onDateSelected = onDateSelected;
window.triggerStudioDatePicker = triggerStudioDatePicker;
window.handleDatePickerClick = handleDatePickerClick;
window.syncDateToPicker = syncDateToPicker;
window.autoExpandTextarea = autoExpandTextarea;
window.resetStudioScroll = resetStudioScroll;
window.updateRegenerateButtonLabel = updateRegenerateButtonLabel;
window.handleDocumentRegenerate = handleDocumentRegenerate;
window.handleDocumentDownload = handleDocumentDownload;
window.handleDocumentPdfDownload = handleDocumentPdfDownload;
window.switchModalDocType = switchModalDocType;
window.openDocumentPickerModal = openDocumentPickerModal;
window.closeDocumentModal = closeDocumentModal;

function autoExpandTextarea(el) {
    if (!el) return;
    el.style.height = 'auto';
    const newHeight = Math.max(el.scrollHeight, 72);
    if (newHeight > 280) {
        el.style.height = '280px';
        el.style.overflowY = 'auto';
    } else {
        el.style.height = `${newHeight}px`;
        el.style.overflowY = 'hidden';
    }
}

function resetStudioScroll() {
    const modalBody = document.querySelector('.doc-modal-body');
    if (modalBody) modalBody.scrollLeft = 0;
    const studioGrid = document.querySelector('.studio-grid');
    if (studioGrid) studioGrid.scrollLeft = 0;
    const formCard = document.querySelector('.studio-form-card');
    if (formCard) formCard.scrollLeft = 0;
    const canvasWrap = document.querySelector('.studio-canvas-wrapper');
    if (canvasWrap) canvasWrap.scrollLeft = 0;
}

const DOC_DEFINITIONS = {
    formal_letter: {
        title: 'Formal Military Letter',
        required: [
            { name: 'to_name', label: 'To', placeholder: 'Recipient designation...' },
            { name: 'subject', label: 'Subject', placeholder: 'Official subject line...' },
            { name: 'key_points', label: 'Directives', type: 'textarea', placeholder: 'Enter directives or key bullet points...' }
        ],
        optional: [
            { name: 'cc_list', label: 'Copy to', placeholder: 'Copy to...' },
            { name: 'enclosures', label: 'Enclosures', placeholder: 'List enclosures...' }
        ]
    },
    office_memo: {
        title: 'Office Memorandum',
        required: [
            { name: 'to', label: 'To', placeholder: 'Branch / personnel...' },
            { name: 'subject', label: 'Subject', placeholder: 'Subject line...' },
            { name: 'key_points', label: 'Directives', type: 'textarea', placeholder: 'Enter memorandum directives...' }
        ],
        optional: [
            { name: 'action_required', label: 'Action Required', placeholder: 'Required action...' }
        ]
    },
    meeting_minutes: {
        title: 'Minutes of Meeting',
        required: [
            { name: 'meeting_title', label: 'Meeting Title', placeholder: 'Meeting title...' },
            { name: 'venue', label: 'Venue', placeholder: 'Venue location...' },
            { name: 'chairperson', label: 'Chairperson', placeholder: 'Chairperson name & rank...' },
            { name: 'attendees', label: 'Attendees', placeholder: 'Attendees list...' },
            { name: 'agenda_items', label: 'Discussions & Resolutions', type: 'textarea', placeholder: 'Record discussion points & decisions...' }
        ],
        optional: [
            { name: 'action_items', label: 'Action Items', type: 'textarea', placeholder: 'Action items & responsible officers...' },
            { name: 'next_meeting', label: 'Next Meeting', placeholder: 'Next meeting date...' }
        ]
    },
    office_note: {
        title: 'Office Note',
        required: [
            { name: 'subject', label: 'Subject', placeholder: 'Subject of proposal...' },
            { name: 'key_points', label: 'Justification & Proposal', type: 'textarea', placeholder: 'Brief background, justification & proposal...' }
        ],
        optional: [
            { name: 'references', label: 'References', placeholder: 'Reference files...' }
        ]
    },
    office_order: {
        title: 'Office Order',
        required: [
            { name: 'subject', label: 'Subject', placeholder: 'Order subject...' },
            { name: 'authority', label: 'Authority', placeholder: 'Reference order / authority...' },
            { name: 'key_points', label: 'Order Directives', type: 'textarea', placeholder: 'Order directives & instructions...' }
        ],
        optional: [
            { name: 'effective_date', label: 'Effective Date', placeholder: 'Effective date...' },
            { name: 'distribution', label: 'Distribution List', placeholder: 'Distribution list...' }
        ]
    },
    technical_report: {
        title: 'Technical Report',
        required: [
            { name: 'title', label: 'Report Title', placeholder: 'Report title...' },
            { name: 'key_points', label: 'Technical Content', type: 'textarea', placeholder: 'Enter technical assessment & findings...' }
        ],
        optional: [
            { name: 'abstract', label: 'Executive Summary', type: 'textarea', placeholder: 'Executive summary...' }
        ]
    },
    leave_application: {
        title: 'Leave Application',
        required: [
            { name: 'leave_type', label: 'Leave Type', placeholder: 'e.g. Casual Leave / Annual Leave / Station Leave' },
            { name: 'from_date', label: 'From Date', placeholder: 'e.g. 15 Dec 2026' },
            { name: 'to_date', label: 'To Date', placeholder: 'e.g. 20 Dec 2026' },
            { name: 'key_points', label: 'Reason for Leave', type: 'textarea', placeholder: 'State the reason for proceeding on leave...' }
        ],
        optional: [
            { name: 'station_address', label: 'Station / Contact Address During Leave', placeholder: 'Address or contact during leave...' },
            { name: 'relieving_officer', label: 'Relieving / Handover Officer', placeholder: 'Name & rank of relieving officer...' }
        ]
    },
    weekly_report: {
        title: 'Weekly Report',
        required: [
            {
                name: 'reporting_period',
                label: 'Reporting Period',
                type: 'select',
                optional: true,
                options: (SARVATRA_PRESETS && SARVATRA_PRESETS.reporting_periods) || [
                    'Current Week (Last 7 Days)',
                    'Previous Week',
                    'This Month to Date',
                    'Custom Dates'
                ]
            },
            { name: 'from_date', label: 'Period From', placeholder: 'e.g. 08 Dec 2026', optional: true, rowGroup: 'period_dates' },
            { name: 'to_date', label: 'Period To', placeholder: 'e.g. 15 Dec 2026', optional: true, rowGroup: 'period_dates' },
            {
                name: 'report_category',
                label: 'Primary Focus / Category',
                placeholder: 'Select or type custom focus (e.g. IR&D Projects & Trials)',
                optional: true
            },
            { name: 'to_name', label: 'Addressee HQ', list: 'weeklyAddresseeList', placeholder: 'e.g. HQ FE&M', optional: true, rowGroup: 'weekly_target' },
            { name: 'unit_code', label: 'Unit / Cell Code', list: 'unitCodeList', placeholder: 'e.g. SCRI, FCE', optional: true, rowGroup: 'weekly_target' },
            {
                name: 'section_snippet',
                label: 'Quick-Insert Section',
                type: 'snippet_combo',
                placeholder: 'Pick template or type custom section + Enter to insert...',
                optional: true,
                options: (SARVATRA_PRESETS && SARVATRA_PRESETS.weekly_snippets) || []
            },
            { name: 'key_points', label: 'Weekly Updates & Activities', type: 'textarea', placeholder: 'Optional: enter updates (visits, IR&D projects, trials, VCs) or use Quick-Insert above...', optional: true }
        ],
        optional: [
            {
                name: 'closing_note',
                label: 'Closing Remark',
                type: 'select',
                options: (SARVATRA_PRESETS && SARVATRA_PRESETS.closing_notes) || [
                    'For your info & necessary action pl.',
                    'For your necessary action pl.',
                    'For your info pl.',
                    'Submitted for perusal and necessary action, please.',
                    'None (Omit closing para)'
                ]
            },
            { name: 'tele', label: 'Tele / Intercom', list: 'telePresetList', placeholder: 'e.g. 7532' },
            { name: 'subject', label: 'Custom Heading Override', placeholder: 'Optional custom heading (auto-built from Unit & Period if blank)' }
        ]
    }
};

function openDocumentPickerModal() {
    loadSignatureAssets();
    startDocumentCreation('formal_letter');
    setTimeout(resetStudioScroll, 50);
}

function closeDocumentModal(e) {
    if (e && e.target !== e.currentTarget && !e.target.classList.contains('doc-modal-close') && !e.target.classList.contains('btn-modal-cancel')) {
        return;
    }
    const overlay = document.getElementById('documentModalOverlay');
    if (overlay) overlay.classList.remove('active');
}

const ARCHETYPE_FORM_CODES = {
    formal_letter: 'Form: LTR-MIL',
    office_memo: 'Form: MEMO-MIL',
    meeting_minutes: 'Form: MOM-CONF',
    office_note: 'Form: NOTE-SHEET',
    office_order: 'Form: ORDER-GEN',
    technical_report: 'Form: TECH-REP',
    leave_application: 'Form: LVE-APP',
    weekly_report: 'Form: WKLY-RPT'
};

function switchModalDocType(docType, preserveDoc = false) {
    currentDocType = docType;
    resetStudioScroll();

    if (!preserveDoc) {
        currentGeneratedDocId = null;
        currentGeneratedDocTitle = '';
        currentGeneratedDocContent = '';
        currentSuggestedPdfFilename = '';
        currentPreviewSigStyle = window.USER_SIG_STYLE || 'military';
        document.getElementById('openPreviousVersion').hidden = true;
        document.getElementById('restorePreviousVersion').hidden = true;
        isDocumentDirty = false;
        currentDocIsLocked = false;
        currentDocLockHint = '';
        currentDocEncryptExport = false;
        activeSessionPasscode = '';
        updateStudioLockState(false, false);
    }
    
    // Sync Studio Doc Type compact dropdown
    const studioTypeSel = document.getElementById('studioDocTypeSelect');
    if (studioTypeSel && studioTypeSel.value !== docType) {
        studioTypeSel.value = docType;
    }

    const def = DOC_DEFINITIONS[docType] || DOC_DEFINITIONS.formal_letter;
    const modalIcon = document.getElementById('docModalIcon');
    const modalTitle = document.getElementById('docModalTitle');
    const formTag = document.getElementById('docFormTag');

    if (modalIcon) modalIcon.innerHTML = getDocTypeSvg(docType);
    if (modalTitle) modalTitle.textContent = def.title;
    if (formTag) formTag.textContent = ARCHETYPE_FORM_CODES[docType] || 'Form: MIL-STD';

    if (!preserveDoc) {
        // Reset status badges
        const saveStatus = document.getElementById('paperSaveStatus');
        if (saveStatus) {
            saveStatus.textContent = 'Draft Ready';
            saveStatus.classList.remove('dirty');
        }
        const sizeBadge = document.getElementById('downloadFileSizeBadge');
        if (sizeBadge) sizeBadge.textContent = 'Draft';
        const metaEl = document.getElementById('docResultMeta');
        if (metaEl) metaEl.textContent = '';

        const lhSelect = document.getElementById('doc_field_letterhead_preset');
        if (lhSelect) {
            if (docType === 'weekly_report') {
                lhSelect.value = window.USER_LETTERHEAD || 'feme_scri';
            } else if (window.USER_LETTERHEAD) {
                lhSelect.value = window.USER_LETTERHEAD;
            } else {
                lhSelect.value = 'hq_cme';
            }
        }
    }

    renderModalFields(def);
    loadFieldSuggestions(docType);
    loadCarryForwardDocuments(docType, preserveDoc);

    if (!preserveDoc) {
        const lhSelect = document.getElementById('doc_field_letterhead_preset');
        const activeLh = (lhSelect && lhSelect.value) || window.USER_LETTERHEAD || (docType === 'weekly_report' ? 'feme_scri' : 'hq_cme');
        const lhObj = LETTERHEAD_PRESETS[activeLh];

        const fromNameEl = document.getElementById('doc_field_from_name');
        const fromRankEl = document.getElementById('doc_field_from_rank');
        const fromAppEl = document.getElementById('doc_field_from_appointment');
        const fromAuthEl = document.getElementById('doc_field_from_authority');
        const deptInput = document.getElementById('doc_field_from_department');
        if (fromNameEl && !fromNameEl.value && window.USER_NAME) fromNameEl.value = window.USER_NAME;
        if (fromRankEl && !fromRankEl.value && window.USER_RANK) fromRankEl.value = window.USER_RANK;
        if (fromAppEl && !fromAppEl.value && window.USER_APPOINTMENT) fromAppEl.value = window.USER_APPOINTMENT;
        if (fromAuthEl && !fromAuthEl.value && window.USER_AUTHORITY) fromAuthEl.value = window.USER_AUTHORITY;
        if (deptInput && (!deptInput.value || deptInput.value === 'Combat Engineering Wing')) {
            deptInput.value = (docType === 'weekly_report' && lhObj && lhObj.dept) ? lhObj.dept : (window.USER_DEPT || 'Combat Engineering Wing');
        }

        if (docType === 'weekly_report') {
            const unitInput = document.getElementById('doc_field_unit_code');
            const toInput = document.getElementById('doc_field_to_name');
            const teleInput = document.getElementById('doc_field_tele');
            const fromDateInput = document.getElementById('doc_field_from_date');
            const toDateInput = document.getElementById('doc_field_to_date');

            if (unitInput && !unitInput.value) {
                unitInput.value = window.USER_UNIT_CODE || (lhObj && lhObj.unit_code) || 'SCRI';
            }
            if (toInput && !toInput.value) {
                toInput.value = window.USER_WEEKLY_TO || 'HQ FE&M';
            }
            if (teleInput && !teleInput.value) {
                teleInput.value = window.USER_TELE || (lhObj && lhObj.tele) || '7532';
            }
            const computed = computeWeeklyDates('Current Week (Last 7 Days)');
            if (computed) {
                if (fromDateInput && !fromDateInput.value) fromDateInput.value = computed.fromDate;
                if (toDateInput && !toDateInput.value) toDateInput.value = computed.toDate;
            }
        }
    }

    if (!preserveDoc) {
        // Render fresh blank draft formulation sheet (no fake prebuilt text)
        const container = document.getElementById('docPreviewContainer');
        if (container) {
            const dummyDoc = {
                doc_type: docType,
                title: def.title,
                generated_content: ''
            };
            const fields = collectCurrentFormFields();
            container.innerHTML = renderDocumentPaperPreview(dummyDoc, fields);
        }
    }

    setupLivePreviewSync();
    const commentInput = document.getElementById('docRegenerateComment');
    if (commentInput) {
        if (!preserveDoc) {
            commentInput.value = '';
            autoResizeStudioPromptBar(commentInput);
        }
    }
    updateRegenerateButtonLabel();
    applyClassificationState();
    setTimeout(resetStudioScroll, 20);
}

function buildStudioFieldControl(field, isRequired) {
    const effectivelyRequired = Boolean(isRequired && !field.optional);
    const group = document.createElement('div');
    group.className = 'form-group';

    const label = document.createElement('label');
    label.className = 'doc-label';
    label.textContent = field.label;

    let input;
    if (field.type === 'select') {
        input = document.createElement('select');
        input.className = 'doc-input';
        (field.options || []).forEach(opt => {
            const optionEl = document.createElement('option');
            if (opt && typeof opt === 'object') {
                optionEl.value = opt.value !== undefined ? opt.value : (opt.label || '');
                optionEl.textContent = opt.label || opt.value || '';
            } else {
                optionEl.value = opt;
                optionEl.textContent = opt;
            }
            input.appendChild(optionEl);
        });
    } else if (field.type === 'snippet_combo') {
        input = document.createElement('input');
        input.type = 'text';
        input.className = 'doc-input';
        input.name = field.name;
        input.id = `doc_field_${field.name}`;
        input.placeholder = field.placeholder || 'Pick template or type custom line + Enter...';
        input.required = false;
        group.appendChild(label);
        group.appendChild(input);
        _attachSnippetCombobox(input, field.options || []);
        return group;
    } else if (field.type === 'textarea') {
        input = document.createElement('textarea');
        input.className = 'doc-textarea';
        input.rows = 2;
        input.addEventListener('input', function() {
            autoExpandTextarea(this);
        });
        setTimeout(() => autoExpandTextarea(input), 15);
    } else {
        input = document.createElement('input');
        input.type = 'text';
        input.className = 'doc-input';
        if (field.list) {
            input.setAttribute('list', field.list);
        }
    }

    input.name = field.name;
    input.id = `doc_field_${field.name}`;
    if (field.type !== 'select') {
        input.placeholder = field.placeholder || '';
        input.required = false;
    }

    group.appendChild(label);
    group.appendChild(input);
    if (field.type !== 'select') {
        attachSmartCombobox(input, field.name);
    }
    return group;
}

function appendFieldListToContainer(fields, container, isRequired) {
    if (!container || !Array.isArray(fields)) return;
    let i = 0;
    while (i < fields.length) {
        const field = fields[i];
        if (field.rowGroup && i + 1 < fields.length && fields[i + 1].rowGroup === field.rowGroup) {
            const row = document.createElement('div');
            row.style.display = 'grid';
            row.style.gridTemplateColumns = '1fr 1fr';
            row.style.gap = '8px';
            while (i < fields.length && fields[i].rowGroup === field.rowGroup) {
                row.appendChild(buildStudioFieldControl(fields[i], isRequired));
                i += 1;
            }
            container.appendChild(row);
        } else {
            container.appendChild(buildStudioFieldControl(field, isRequired));
            i += 1;
        }
    }
}

function renderModalFields(def) {
    const container = document.getElementById('dynamicFormFields');
    if (!container) return;
    container.innerHTML = '';
    appendFieldListToContainer(def.required || [], container, true);

    const optContainer = document.getElementById('dynamicOptionalFields');
    if (optContainer) {
        optContainer.innerHTML = '';
        if (def.optional && def.optional.length > 0) {
            appendFieldListToContainer(def.optional, optContainer, false);
        }
    }
}

function toggleOptionalFields() {
    const wrap = document.getElementById('dynamicOptionalFields');
    const icon = document.getElementById('optionalToggleIcon');
    if (!wrap) return;
    if (wrap.style.display === 'none') {
        wrap.style.display = 'flex';
        if (icon) {
            icon.textContent = '▲';
            icon.style.transform = 'rotate(180deg)';
        }
    } else {
        wrap.style.display = 'none';
        if (icon) {
            icon.textContent = '▼';
            icon.style.transform = 'rotate(0deg)';
        }
    }
}

function toggleSignatoryFields() {
    const wrap = document.getElementById('dynamicSignatoryFields');
    const icon = document.getElementById('signatoryToggleIcon');
    if (!wrap) return;
    if (wrap.style.display === 'none') {
        wrap.style.display = 'block';
        if (icon) {
            icon.textContent = '▲';
            icon.style.transform = 'rotate(180deg)';
        }
    } else {
        wrap.style.display = 'none';
        if (icon) {
            icon.textContent = '▼';
            icon.style.transform = 'rotate(0deg)';
        }
    }
}
window.toggleSignatoryFields = toggleSignatoryFields;

function collectCurrentFormFields() {
    const fields = {};
    const refInput = document.getElementById('formRefNo');
    const dateInput = document.getElementById('formDate');
    if (refInput && refInput.value) fields.reference_number = refInput.value.trim();
    if (dateInput && dateInput.value) fields.date = dateInput.value.trim();
    fields.classification = currentClassification;

    const form = document.getElementById('docGeneratorForm');
    if (form) {
        const fd = new FormData(form);
        for (const [k, v] of fd.entries()) {
            if (k === 'section_snippet') continue;
            if (v && v.trim().length > 0) fields[k] = v.trim();
        }
    }

    // Explicitly read signatory & station fields
    const fromNameInput = document.getElementById('doc_field_from_name');
    if (fromNameInput && fromNameInput.value) fields.from_name = fromNameInput.value.trim();

    const fromRankInput = document.getElementById('doc_field_from_rank');
    if (fromRankInput && fromRankInput.value) fields.from_rank = fromRankInput.value.trim();

    const fromAppInput = document.getElementById('doc_field_from_appointment');
    if (fromAppInput && fromAppInput.value) fields.from_appointment = fromAppInput.value.trim();

    const fromAuthInput = document.getElementById('doc_field_from_authority');
    if (fromAuthInput && fromAuthInput.value) fields.from_authority = fromAuthInput.value.trim();

    const deptInput = document.getElementById('doc_field_from_department');
    if (deptInput && deptInput.value) fields.from_department = deptInput.value.trim();

    const stationInput = document.getElementById('doc_field_station');
    if (stationInput && stationInput.value) fields.station = stationInput.value.trim();

    if (currentDocSession && currentDocSession.auto_filled) {
        for (const [k, v] of Object.entries(currentDocSession.auto_filled)) {
            if (!fields[k]) fields[k] = v;
        }
    }

    if (!fields.from_name && window.USER_NAME) fields.from_name = window.USER_NAME;
    if (!fields.from_rank && window.USER_RANK) fields.from_rank = window.USER_RANK;
    if (!fields.from_appointment && window.USER_APPOINTMENT) fields.from_appointment = window.USER_APPOINTMENT;
    if (!fields.from_authority && window.USER_AUTHORITY) fields.from_authority = window.USER_AUTHORITY;
    if (!fields.from_department) fields.from_department = window.USER_DEPT || 'Combat Engineering Wing';
    if (!fields.from_employee_id) fields.from_employee_id = window.USER_EMP_ID || 'EMP-001';

    let lhPreset = getElValue('doc_field_letterhead_preset');
    if (!lhPreset && currentDocType === 'weekly_report') {
        lhPreset = window.USER_LETTERHEAD || 'feme_scri';
    }
    if (lhPreset) {
        fields.letterhead_preset = lhPreset;
        if (LETTERHEAD_PRESETS[lhPreset]) {
            if (!fields.organization) fields.organization = LETTERHEAD_PRESETS[lhPreset].org;
            if (!fields.sub_header) fields.sub_header = LETTERHEAD_PRESETS[lhPreset].sub;
            if (!fields.from_department || fields.from_department === 'Combat Engineering Wing') {
                fields.from_department = LETTERHEAD_PRESETS[lhPreset].dept;
            }
            if (!fields.unit_code && LETTERHEAD_PRESETS[lhPreset].unit_code) {
                fields.unit_code = LETTERHEAD_PRESETS[lhPreset].unit_code;
            }
            if (!fields.tele && LETTERHEAD_PRESETS[lhPreset].tele) {
                fields.tele = LETTERHEAD_PRESETS[lhPreset].tele;
            }
        }
    }

    if (currentDocType === 'weekly_report') {
        if (!fields.unit_code && window.USER_UNIT_CODE) fields.unit_code = window.USER_UNIT_CODE;
        if (!fields.to_name && !fields.to) {
            const defTo = window.USER_WEEKLY_TO || 'HQ FE&M';
            fields.to_name = defTo;
            fields.to = defTo;
        }
        if (!fields.tele && window.USER_TELE) fields.tele = window.USER_TELE;
        if (!fields.from_date || !fields.to_date) {
            const periodDates = computeWeeklyDates(fields.reporting_period || 'Current Week (Last 7 Days)');
            if (periodDates) {
                if (!fields.from_date) fields.from_date = periodDates.fromDate;
                if (!fields.to_date) fields.to_date = periodDates.toDate;
            }
        }
    }

    fields.signature_style = currentPreviewSigStyle || window.USER_SIG_STYLE || 'military';
    const sigAssetVal = activeSignatureAssetId || getElValue('doc_field_signature_asset') || '';
    if (sigAssetVal === 'none') {
        fields._signature_asset_id = 'none';
        fields._no_signature = true;
    } else if (sigAssetVal) {
        fields._signature_asset_id = sigAssetVal;
        fields._no_signature = false;
    }
    return fields;
}

function updateSignSeparator() {
    const sep = document.getElementById('docPaperSignSep');
    const rankEl = document.getElementById('docPaperSignRank');
    const appEl = document.getElementById('docPaperSignAppointment');
    if (!sep) return;
    const hasRank = Boolean(rankEl && rankEl.textContent.trim().length > 0);
    const hasApp = Boolean(appEl && appEl.textContent.trim().length > 0);
    sep.textContent = (hasRank && hasApp) ? ', ' : '';
}

function setupLivePreviewSync() {
    const refInput = document.getElementById('formRefNo');
    const dateInput = document.getElementById('formDate');

    if (refInput) {
        refInput.oninput = () => {
            const el = document.getElementById('docPaperRef');
            if (el) el.textContent = refInput.value.trim() || 'CME/GEN/2026/0001';
        };
    }

    if (dateInput) {
        dateInput.oninput = () => {
            const el = document.getElementById('docPaperDate');
            if (el) el.textContent = dateInput.value.trim() || 'Today';
            const signDate = document.getElementById('docPaperSignDate');
            if (signDate) signDate.textContent = dateInput.value.trim() || 'Today';
        };
    }

    const toInput = document.getElementById('doc_field_to') || document.getElementById('doc_field_to_name');
    if (toInput) {
        toInput.oninput = () => {
            const el = document.getElementById('docPaperTo');
            if (el) {
                if (toInput.value.trim().length > 0) {
                    el.style.color = '';
                    el.style.fontStyle = '';
                    el.innerHTML = escapeHtml(toInput.value).replace(/\n/g, '<br/>');
                } else {
                    el.style.color = '#94a3b8';
                    el.style.fontStyle = 'italic';
                    el.innerHTML = '[Recipient Designation &amp; HQ Address]';
                }
            }
        };
    }

    const subInput = document.getElementById('doc_field_subject') || document.getElementById('doc_field_title') || document.getElementById('doc_field_meeting_title');
    if (subInput) {
        subInput.oninput = () => {
            if (currentDocType === 'weekly_report') {
                refreshWeeklyHeadingPreview();
                return;
            }
            const el = document.getElementById('docPaperSubjectText');
            if (el) {
                el.textContent = subInput.value.trim().toUpperCase() || '[OFFICIAL SUBJECT LINE WILL APPEAR HERE]';
            }
        };
    }

    if (currentDocType === 'weekly_report') {
        const periodSel = document.getElementById('doc_field_reporting_period');
        const fromDateInput = document.getElementById('doc_field_from_date');
        const toDateInput = document.getElementById('doc_field_to_date');
        const unitCodeInput = document.getElementById('doc_field_unit_code');
        const teleInput = document.getElementById('doc_field_tele');

        if (periodSel) {
            periodSel.onchange = () => {
                const computed = computeWeeklyDates(periodSel.value);
                if (computed) {
                    if (fromDateInput) fromDateInput.value = computed.fromDate;
                    if (toDateInput) toDateInput.value = computed.toDate;
                }
                refreshWeeklyHeadingPreview();
            };
        }
        if (fromDateInput) fromDateInput.oninput = refreshWeeklyHeadingPreview;
        if (toDateInput) toDateInput.oninput = refreshWeeklyHeadingPreview;
        if (unitCodeInput) unitCodeInput.oninput = refreshWeeklyHeadingPreview;
        if (teleInput) {
            teleInput.oninput = () => {
                const el = document.getElementById('docPaperTele');
                if (el) {
                    const val = teleInput.value.trim() || window.USER_TELE || '7532';
                    el.textContent = /^tele:/i.test(val) ? val : `Tele: ${val}`;
                }
            };
        }
    }

    const leaveTypeInput = document.getElementById('doc_field_leave_type');
    if (leaveTypeInput) {
        leaveTypeInput.oninput = () => {
            const el = document.getElementById('docPaperSubjectText');
            if (el) {
                const lt = leaveTypeInput.value.trim().toUpperCase() || 'CASUAL LEAVE';
                el.textContent = `APPLICATION FOR ${lt}`;
            }
        };
    }

    const nameInput = document.getElementById('doc_field_from_name');
    if (nameInput) {
        nameInput.oninput = () => {
            const el = document.getElementById('docPaperSignName');
            if (el) el.textContent = nameInput.value.trim();
        };
    }

    const rankInput = document.getElementById('doc_field_from_rank');
    if (rankInput) {
        rankInput.oninput = () => {
            const el = document.getElementById('docPaperSignRank');
            if (el) el.textContent = rankInput.value.trim();
            updateSignSeparator();
        };
    }

    const appInput = document.getElementById('doc_field_from_appointment');
    if (appInput) {
        appInput.oninput = () => {
            const el = document.getElementById('docPaperSignAppointment');
            if (el) el.textContent = appInput.value.trim();
            updateSignSeparator();
        };
    }

    const authInput = document.getElementById('doc_field_from_authority');
    if (authInput) {
        authInput.oninput = () => {
            const el = document.getElementById('docPaperSignAuthority');
            if (el) el.textContent = authInput.value.trim();
        };
    }

    const deptInput = document.getElementById('doc_field_from_department');
    if (deptInput) {
        deptInput.oninput = () => {
            const el = document.getElementById('docPaperWing');
            if (el) el.textContent = deptInput.value.trim() || 'Combat Engineering Wing';
        };
    }

    const stnInput = document.getElementById('doc_field_station');
    if (stnInput) {
        stnInput.oninput = () => {
            const el = document.getElementById('docPaperStation');
            if (el) el.textContent = stnInput.value.trim() || 'CME, Pune – 411031';
        };
    }

    const enclInput = document.getElementById('doc_field_enclosures');
    if (enclInput) {
        enclInput.oninput = () => {
            const el = document.getElementById('docPaperEncl');
            if (el) el.textContent = enclInput.value.trim() || 'As stated';
        };
    }

    const ccInput = document.getElementById('doc_field_cc_list') || document.getElementById('doc_field_cc');
    if (ccInput) {
        ccInput.oninput = () => {
            const el = document.getElementById('docPaperCc');
            if (el) el.textContent = ccInput.value.trim();
        };
    }

    const liveBodyInput = document.getElementById('doc_field_key_points') || document.getElementById('doc_field_agenda_items');
    if (liveBodyInput) {
        liveBodyInput.oninput = () => {
            if (currentGeneratedDocId) return;
            const paperBody = document.getElementById('paperBodyContent');
            if (!paperBody) return;
            const raw = String(liveBodyInput.value || '');
            if (raw.trim()) {
                paperBody.innerHTML = '<div style="font-size:0.7rem;color:#64748b;margin-bottom:8px;font-style:italic;">Live Draft Preview — click Generate Document to polish & finalize</div>' + renderWeeklyParagraphHtml(raw);
            } else {
                const isWeekly = currentDocType === 'weekly_report';
                const emptyTitle = isWeekly ? "Commander's Weekly Update Ready" : 'Awaiting Formulation Directives';
                const emptySub = isWeekly
                    ? 'All fields are optional. Pick a reporting period, add updates or insert section templates on the left, then click <strong>"Generate Document"</strong>.'
                    : 'Enter addressee, subject, and operational brief on the left, then click <strong>"Generate Document"</strong> to draft your official military document.';
                paperBody.innerHTML = `<div class="paper-draft-placeholder"><div class="placeholder-watermark"><div class="placeholder-title">${emptyTitle}</div><div class="placeholder-sub">${emptySub}</div></div></div>`;
            }
        };
    }
}

async function startDocumentCreation(docType, initialMessage = '') {
    currentDocType = docType || 'formal_letter';
    currentGeneratedDocId = null;
    isDocumentDirty = false;

    const overlay = document.getElementById('documentModalOverlay');
    if (overlay) overlay.classList.add('active');

    switchModalDocType(currentDocType);
    applyClassificationState();
    setTimeout(resetStudioScroll, 50);

    // Call /api/agent/start/ to get smart defaults
    try {
        const resp = await fetch('/api/agent/start/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                doc_type: currentDocType,
                initial_message: initialMessage
            })
        });

        if (resp.ok) {
            const data = await resp.json();
            currentDocSession = data;

            const refInput = document.getElementById('formRefNo');
            const dateInput = document.getElementById('formDate');

            if (refInput && data.auto_filled && data.auto_filled.reference_number) {
                refInput.value = data.auto_filled.reference_number;
            }
            if (dateInput && data.auto_filled && data.auto_filled.date) {
                dateInput.value = data.auto_filled.date;
                const dateText = document.getElementById('formDateText');
                if (dateText) dateText.textContent = data.auto_filled.date;
                syncDateToPicker(data.auto_filled.date);
            }

            if (data.auto_filled) {
                window._lastWeeklyToDate = data.auto_filled.last_weekly_to_date || '';
                if (data.auto_filled.letterhead_preset) {
                    const lhEl = document.getElementById('doc_field_letterhead_preset');
                    if (lhEl) lhEl.value = data.auto_filled.letterhead_preset;
                }
                for (const [k, v] of Object.entries(data.auto_filled)) {
                    if (!v) continue;
                    const el = document.getElementById(`doc_field_${k}`);
                    if (el && !el.value) el.value = v;
                }
            }

            // Pre-fill extracted fields if any was provided in initial chat
            if (data.collected_fields) {
                for (const [key, val] of Object.entries(data.collected_fields)) {
                    const el = document.getElementById(`doc_field_${key}`);
                    if (el && val) el.value = val;
                }
            }

            // Re-render draft sheet with updated autofill headers (clean slate, no fake content)
            const container = document.getElementById('docPreviewContainer');
            if (container) {
                const dummyDoc = {
                    doc_type: currentDocType,
                    title: (DOC_DEFINITIONS[currentDocType] && DOC_DEFINITIONS[currentDocType].title) || 'Military Document',
                    generated_content: ''
                };
                container.innerHTML = renderDocumentPaperPreview(dummyDoc, collectCurrentFormFields());
                setupLivePreviewSync();
            }
        }
    } catch (err) {
        console.warn('Could not initialize document session defaults:', err);
    }
}

async function submitGenerateDocument() {
    const form = document.getElementById('docGeneratorForm');
    if (!form) return;

    const collectedFields = collectCurrentFormFields();
    const commentInput = document.getElementById('docRegenerateComment');
    const promptInstruction = commentInput ? commentInput.value.trim() : '';

    // Model selection
    const modelSelect = document.getElementById('modelSelect');
    const selectedModel = modelSelect ? modelSelect.value : 'llama3:latest';

    // Show generating progress in generate buttons
    const btnSubmit = document.getElementById('btnSubmitGenerate');
    const btnText = document.getElementById('btnSubmitGenerateText');
    const btnPromptGen = document.getElementById('btnDocRegenerate');
    const btnPromptText = document.getElementById('btnRegenerateText');
    const saveStatus = document.getElementById('paperSaveStatus');

    if (btnSubmit) btnSubmit.disabled = true;
    if (btnText) btnText.textContent = 'Generating with local AI...';
    if (btnPromptGen) btnPromptGen.disabled = true;
    if (btnPromptText && !currentGeneratedDocId) btnPromptText.textContent = 'Generating...';
    if (saveStatus) saveStatus.textContent = 'Generating...';

    try {
        const selectedSigId = activeSignatureAssetId || getElValue('doc_field_signature_asset') || '';
        const resp = await fetch('/api/agent/generate/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                doc_type: currentDocType,
                collected_fields: collectedFields,
                prompt_instruction: promptInstruction,
                model_name: selectedModel,
                conversation_id: activeConversationId,
                security_pin: activeSessionPasscode || '',
                lock_hint: currentDocLockHint || '',
                encrypt_export: currentDocEncryptExport || false,
                signature_asset_id: (selectedSigId && selectedSigId !== 'none') ? selectedSigId : '',
                no_signature: selectedSigId === 'none'
            })
        });

        const data = await resp.json();

        if (resp.ok && data.status === 'ok') {
            const doc = data.document;
            currentGeneratedDocId = doc.document_id;
            currentGeneratedDocTitle = doc.title || '';
            currentGeneratedDocContent = doc.generated_content || '';
            currentSuggestedPdfFilename = doc.suggested_pdf_filename || '';

            const resolvedFields = doc.fields || collectedFields;
            if (doc.fields) {
                applyFieldsToStudioForm(doc.fields);
            }

            // Render live authentic A4 document in the studio preview
            const container = document.getElementById('docPreviewContainer');
            if (container) {
                container.innerHTML = renderDocumentPaperPreview(doc, resolvedFields);
                attachPaperEditListeners();
            }

            const metaEl = document.getElementById('docResultMeta');
            if (metaEl) metaEl.textContent = `Generated in ${doc.generation_time}s • ${doc.model_used}`;

            const sizeBadge = document.getElementById('downloadFileSizeBadge');
            if (sizeBadge && doc.file_size) sizeBadge.textContent = doc.file_size;

            isDocumentDirty = false;
            if (saveStatus) {
                saveStatus.textContent = 'Word doc synced';
                saveStatus.classList.remove('dirty');
            }

            if (commentInput) {
                commentInput.value = '';
                autoResizeStudioPromptBar(commentInput);
            }
            updateRegenerateButtonLabel();

            addDocumentToSidebar(doc);
            loadFieldSuggestions(currentDocType);

            // Ensure preview window remains open and active
            const overlay = document.getElementById('documentModalOverlay');
            if (overlay) overlay.classList.add('active');
            setTimeout(resetStudioScroll, 50);

            const emptyState = document.getElementById('emptyState');
            if (emptyState) emptyState.style.display = 'none';
        } else {
            showToast('Generation error: ' + (data.error || 'Unknown error'), 'error');
        }
    } catch (err) {
        showToast('Communication error: ' + err.message, 'error');
    } finally {
        if (btnSubmit) btnSubmit.disabled = false;
        if (btnText) btnText.textContent = 'Generate Document';
        if (btnPromptGen) btnPromptGen.disabled = false;
        updateRegenerateButtonLabel();
    }
}

/* ==========================================================================
   Editable Document Preview & Auto-Sync
   ========================================================================== */

function syncPaperToFormFields(sel, el) {
    const text = (el.innerText || el.textContent || '').trim();
    if (sel === '#docPaperRef') {
        const input = document.getElementById('formRefNo');
        if (input) input.value = text;
    } else if (sel === '#docPaperDate') {
        const dateText = document.getElementById('formDateText');
        if (dateText) dateText.textContent = text;
        const signDate = document.getElementById('docPaperSignDate');
        if (signDate) signDate.textContent = text;
        const formDate = document.getElementById('formDate');
        if (formDate) formDate.value = text;
        syncDateToPicker(text);
    } else if (sel === '#docPaperTo') {
        const input = document.getElementById('doc_field_to_name') || document.getElementById('doc_field_to');
        if (input && !text.startsWith('[')) input.value = text;
    } else if (sel === '#docPaperSubjectText') {
        const input = document.getElementById('doc_field_subject') || document.getElementById('doc_field_meeting_title') || document.getElementById('doc_field_title');
        if (input && !text.startsWith('[')) input.value = text;
    } else if (sel === '#docPaperWing') {
        const input = document.getElementById('doc_field_from_department');
        if (input) input.value = text;
    } else if (sel === '#docPaperStation') {
        const input = document.getElementById('doc_field_station');
        if (input) input.value = text;
    } else if (sel === '#docPaperEncl') {
        const input = document.getElementById('doc_field_enclosures');
        if (input) input.value = text;
    } else if (sel === '#docPaperCc') {
        const input = document.getElementById('doc_field_cc_list') || document.getElementById('doc_field_cc');
        if (input) input.value = text.replace(/^copy to:\s*/i, '');
    } else if (sel === '#docPaperSignName') {
        const input = document.getElementById('doc_field_from_name');
        if (input) input.value = text.replace(/[()]/g, '').trim();
    } else if (sel === '#docPaperSignRank') {
        const input = document.getElementById('doc_field_from_rank');
        if (input) input.value = text;
        updateSignSeparator();
    } else if (sel === '#docPaperSignAppointment') {
        const input = document.getElementById('doc_field_from_appointment');
        if (input) input.value = text;
        updateSignSeparator();
    } else if (sel === '#docPaperSignAuthority') {
        const input = document.getElementById('doc_field_from_authority');
        if (input) input.value = text;
    }
}

function attachPaperEditListeners() {
    const saveStatus = document.getElementById('paperSaveStatus');
    const editableSelectors = [
        '#paperBodyContent',
        '#docPaperRef',
        '#docPaperWing',
        '#docPaperStation',
        '#docPaperDate',
        '#docPaperTo',
        '#docPaperSubjectText',
        '#docPaperSalutation',
        '#docPaperEncl',
        '#docPaperCc',
        '#docPaperSignName',
        '#docPaperSignRank',
        '#docPaperSignAppointment',
        '#docPaperSignAuthority',
        '#docPaperOrg',
        '#docPaperSub',
        '#docPaperTele'
    ];

    editableSelectors.forEach(sel => {
        const el = document.querySelector(sel);
        if (!el) return;

        el.addEventListener('input', () => {
            isDocumentDirty = true;
            if (saveStatus) {
                saveStatus.textContent = 'Unsaved changes';
                saveStatus.classList.add('dirty');
            }

            syncPaperToFormFields(sel, el);

            if (paperAutoSaveTimer) clearTimeout(paperAutoSaveTimer);
            paperAutoSaveTimer = setTimeout(() => {
                saveDocumentContentChanges();
            }, 800);
        });

        el.addEventListener('blur', () => {
            if (isDocumentDirty) {
                saveDocumentContentChanges();
            }
        });
    });
}

function extractPaperBodyText() {
    const bodyEl = document.getElementById('paperBodyContent');
    if (!bodyEl) return '';

    const paras = bodyEl.querySelectorAll('.paper-para');
    if (paras.length > 0) {
        const lines = [];
        paras.forEach(p => {
            const t = p.innerText.trim();
            if (t.length > 0) lines.push(t);
        });
        return lines.join('\n\n');
    }

    return bodyEl.innerText.split('\n')
        .map(l => l.trim())
        .filter(l => l.length > 0)
        .join('\n\n');
}

function extractPaperAllFields() {
    const fields = collectCurrentFormFields();

    const org = getElText('docPaperOrg', true);
    if (org) fields.organization = org;

    const subHeader = getElText('docPaperSub', true);
    if (subHeader) fields.sub_header = subHeader;

    const teleRaw = getElText('docPaperTele', true);
    if (teleRaw) {
        const cleanedTele = teleRaw.replace(/^tele\s*:\s*/i, '').trim();
        if (cleanedTele) fields.tele = cleanedTele;
    }

    const ref = getElText('docPaperRef', true);
    if (ref) fields.reference_number = ref;

    const rawDate = getElText('docPaperDate', true);
    const date = (currentDocType === 'weekly_report' && rawDate)
        ? rawDate.replace(/^dt\s+/i, '').trim()
        : rawDate;
    if (date) fields.date = date;

    const to = getElText('docPaperTo', true);
    if (to && !to.startsWith('[')) {
        fields.to_name = to;
        fields.to = to;
    }

    const sub = getElText('docPaperSubjectText', true);
    if (sub && !sub.startsWith('[')) {
        fields.subject = sub;
    }

    const sal = getElText('docPaperSalutation', true);
    if (sal) fields.salutation = sal;

    const encl = getElText('docPaperEncl', true);
    if (encl) fields.enclosures = encl;

    const rawCc = getElText('docPaperCc', true);
    const cc = rawCc ? rawCc.replace(/^copy to:\s*/i, '').trim() : '';
    if (cc) {
        fields.cc = cc;
        fields.cc_list = cc;
    }

    const rawSignName = getElText('docPaperSignName', true);
    const signName = rawSignName ? rawSignName.replace(/[()]/g, '').trim() : '';
    if (signName && signName !== 'Issuing Officer') fields.from_name = signName;

    const signRank = getElText('docPaperSignRank', true);
    if (signRank) fields.from_rank = signRank;

    const signApp = getElText('docPaperSignAppointment', true);
    if (signApp) fields.from_appointment = signApp;

    const signAuth = getElText('docPaperSignAuthority', true);
    if (signAuth) fields.from_authority = signAuth;

    const wing = getElText('docPaperWing', true);
    if (wing) fields.from_department = wing;

    const station = getElText('docPaperStation', true);
    if (station) fields.station = station;

    fields.signature_style = currentPreviewSigStyle || window.USER_SIG_STYLE || 'military';
    return fields;
}

async function saveDocumentContentChanges() {
    if (!currentGeneratedDocId) return;
    const saveStatus = document.getElementById('paperSaveStatus');
    const text = extractPaperBodyText();
    const fields = extractPaperAllFields();

    if (saveStatus) {
        saveStatus.textContent = 'Saving to Word doc...';
        saveStatus.classList.remove('dirty');
    }

    try {
        const resp = await fetch(`/api/documents/${currentGeneratedDocId}/update-text/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                content: text || ' ',
                fields: fields
            })
        });

        const data = await resp.json();
        if (resp.ok && data.status === 'ok') {
            isDocumentDirty = false;
            if (saveStatus) {
                saveStatus.textContent = 'Word doc synced';
                saveStatus.classList.remove('dirty');
            }
            showToast('Document saved', 'success');
            loadFieldSuggestions(currentDocType);
            const sizeBadge = document.getElementById('downloadFileSizeBadge');
            if (sizeBadge && data.file_size) {
                sizeBadge.textContent = data.file_size;
            }
        } else {
            if (saveStatus) {
                saveStatus.textContent = 'Sync failed';
                saveStatus.classList.add('dirty');
            }
        }
    } catch (err) {
        console.warn('Document sync error:', err);
        if (saveStatus) {
            saveStatus.textContent = 'Sync error';
            saveStatus.classList.add('dirty');
        }
    }
}

async function handleDocumentDownload() {
    // If not generated yet, auto-generate first!
    if (!currentGeneratedDocId) {
        await submitGenerateDocument();
        if (!currentGeneratedDocId) {
            return;
        }
    }

    // Ensure any unsaved edits in the preview are synced to DOCX before downloading
    if (isDocumentDirty) {
        await saveDocumentContentChanges();
    }

    let downloadUrl = `/api/documents/${currentGeneratedDocId}/download/`;
    if (currentDocIsLocked && currentDocEncryptExport && activeSessionPasscode) {
        downloadUrl += `?passcode=${encodeURIComponent(activeSessionPasscode)}`;
    } else {
        downloadUrl += `?decrypted=1`;
    }

    window.location.href = downloadUrl;
}

function _sanitizePdfFilename(rawName) {
    let clean = String(rawName || '').trim();
    clean = clean.replace(/\.pdf$/i, '');
    clean = clean.replace(/[^A-Za-z0-9_\-\s]+/g, ' ').replace(/\s+/g, '_').replace(/^[_.-]+|[_.-]+$/g, '');
    clean = clean.slice(0, 65).replace(/^[_.-]+|[_.-]+$/g, '');
    if (!clean) clean = 'Military_Document';
    return `${clean}.pdf`;
}

function getSuggestedPdfFilename() {
    const placeholders = new Set(['untitled', 'untitled document', 'official matter', 'official document', 'no content']);
    const cleanCand = (val) => {
        const s = String(val || '').replace(/[#*_`]+/g, '').replace(/\s+/g, ' ').trim().replace(/^[.:\-\s]+|[.:\-\s]+$/g, '');
        if (!s || placeholders.has(s.toLowerCase())) return '';
        return s;
    };

    // 1. Live form inputs (Subject / Meeting Title / Title / Weekly Update Heading)
    for (const id of ['doc_field_subject', 'doc_field_meeting_title', 'doc_field_title']) {
        const val = cleanCand(getElValue(id));
        if (val) return _sanitizePdfFilename(val);
    }
    if (currentDocType === 'weekly_report') {
        const weeklyHeading = cleanCand(formatWeeklyPeriodHeading(collectCurrentFormFields()));
        if (weeklyHeading) return _sanitizePdfFilename(weeklyHeading);
    }

    // 2. Live paper preview subject or server-suggested filename
    const paperSubj = cleanCand(getElText('docPaperSubjectText', false) || getElText('docPaperSubj', false));
    if (paperSubj) return _sanitizePdfFilename(paperSubj);

    // 3. Extract Title/Subject or first meaningful line from rendered body or stored content
    const paperBodyEl = document.getElementById('docPaperBody');
    const bodyText = (paperBodyEl ? paperBodyEl.innerText : '') || currentGeneratedDocContent || '';
    const typeTitle = ((DOC_DEFINITIONS[currentDocType] && DOC_DEFINITIONS[currentDocType].title) || currentDocType || 'Document').toLowerCase();
    for (const rawLine of bodyText.split(/\r?\n/)) {
        const line = rawLine.replace(/^[#>\-*\s]+/, '').trim();
        if (!line) continue;
        const m = line.match(/^(?:\*\*)?(?:title|subject)\s*:\*?\*?\s*(.+)$/i);
        if (m) {
            const c = cleanCand(m[1]);
            if (c && c.toLowerCase() !== typeTitle) return _sanitizePdfFilename(c);
        }
    }
    for (const rawLine of bodyText.split(/\r?\n/)) {
        const line = rawLine.replace(/^[#>\-*\s]+/, '').trim();
        if (!line || /^(?:author|date|from|to|ref|reference)\s*:/i.test(line)) continue;
        const c = cleanCand(line);
        if (c && c.toLowerCase() !== typeTitle) return _sanitizePdfFilename(c);
    }

    // 4. Backend-provided title / filename
    if (cleanCand(currentGeneratedDocTitle)) {
        return _sanitizePdfFilename(currentGeneratedDocTitle);
    }
    if (currentSuggestedPdfFilename && !/^untitled/i.test(currentSuggestedPdfFilename)) {
        return _sanitizePdfFilename(currentSuggestedPdfFilename);
    }

    // 5. Fallback to Doc Type + Ref No or Date
    const defTitle = (DOC_DEFINITIONS[currentDocType] && DOC_DEFINITIONS[currentDocType].title) || 'Official_Document';
    const refVal = (getElValue('formRefNo') || '').trim();
    return _sanitizePdfFilename(refVal ? `${defTitle}_${refVal}` : `${defTitle}_${new Date().toISOString().slice(0, 10)}`);
}

function _buildPdfApiUrl(filenameOverride = '', preview = false) {
    let url = `/api/documents/${currentGeneratedDocId}/pdf/`;
    const params = [];
    if (preview) params.push('preview=1');
    if (currentDocIsLocked && currentDocEncryptExport && activeSessionPasscode) {
        params.push(`passcode=${encodeURIComponent(activeSessionPasscode)}`);
    } else {
        params.push('decrypted=1');
    }
    if (filenameOverride) {
        params.push(`filename=${encodeURIComponent(filenameOverride)}`);
    }
    return `${url}?${params.join('&')}`;
}

async function _fetchPdfBlob(url) {
    const resp = await fetch(url);
    if (!resp.ok) {
        let errMsg = `Export failed (HTTP ${resp.status})`;
        try {
            const errData = await resp.json();
            if (errData && errData.error) errMsg = errData.error;
        } catch (_) {}
        throw new Error(errMsg);
    }
    const blob = await resp.blob();
    const disp = resp.headers.get('Content-Disposition') || '';
    const match = disp.match(/filename="?([^"]+)"?/i);
    return { blob, serverFilename: match ? match[1] : '' };
}

function _triggerBrowserBlobDownload(blob, filename) {
    const blobUrl = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = blobUrl;
    link.download = _sanitizePdfFilename(filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
}

function openPdfSaveAsModal(suggestedName) {
    const modal = document.getElementById('pdfSaveAsModal');
    const input = document.getElementById('pdfSaveAsFilename');
    if (!modal || !input) return false;
    input.value = _sanitizePdfFilename(suggestedName || getSuggestedPdfFilename());
    modal.style.display = 'flex';
    setTimeout(() => {
        input.focus();
        const dotIdx = input.value.lastIndexOf('.');
        input.setSelectionRange(0, dotIdx > 0 ? dotIdx : input.value.length);
    }, 30);
    return true;
}

function closePdfSaveAsModal() {
    const modal = document.getElementById('pdfSaveAsModal');
    if (modal) modal.style.display = 'none';
}
window.closePdfSaveAsModal = closePdfSaveAsModal;

async function confirmPdfSaveAs() {
    const input = document.getElementById('pdfSaveAsFilename');
    const chosenName = _sanitizePdfFilename(input ? input.value : getSuggestedPdfFilename());
    const btn = document.getElementById('btnConfirmSavePdf');
    if (btn) btn.disabled = true;

    let fileHandle = null;
    if (typeof window.showSaveFilePicker === 'function') {
        try {
            fileHandle = await window.showSaveFilePicker({
                suggestedName: chosenName,
                types: [{ description: 'PDF Document', accept: { 'application/pdf': ['.pdf'] } }]
            });
        } catch (pickerErr) {
            if (pickerErr && pickerErr.name === 'AbortError') {
                if (btn) btn.disabled = false;
                return;
            }
            fileHandle = null;
        }
    }

    try {
        if (isDocumentDirty) {
            await saveDocumentContentChanges();
        }
        const { blob, serverFilename } = await _fetchPdfBlob(_buildPdfApiUrl(chosenName, false));
        if (fileHandle) {
            const writable = await fileHandle.createWritable();
            await writable.write(blob);
            await writable.close();
            if (typeof showToast === 'function') showToast('PDF saved successfully', 'success');
        } else {
            _triggerBrowserBlobDownload(blob, chosenName || serverFilename);
        }
        closePdfSaveAsModal();
    } catch (err) {
        const msg = 'PDF export error: ' + err.message;
        showToast(msg, 'error');
    } finally {
        if (btn) btn.disabled = false;
    }
}
window.confirmPdfSaveAs = confirmPdfSaveAs;

async function handleDocumentPdfDownload() {
    if (currentGeneratedDocId && typeof window.showSaveFilePicker === 'function') {
        const suggestedName = getSuggestedPdfFilename();
        try {
            const fileHandle = await window.showSaveFilePicker({
                suggestedName,
                types: [{ description: 'PDF Document', accept: { 'application/pdf': ['.pdf'] } }]
            });
            if (isDocumentDirty) {
                await saveDocumentContentChanges();
            }
            const { blob } = await _fetchPdfBlob(_buildPdfApiUrl(fileHandle.name || suggestedName, false));
            const writable = await fileHandle.createWritable();
            await writable.write(blob);
            await writable.close();
            if (typeof showToast === 'function') showToast(`Saved ${fileHandle.name}`, 'success');
            return;
        } catch (err) {
            if (err && err.name === 'AbortError') {
                return;
            }
            if (!err || !['SecurityError', 'NotAllowedError', 'TypeError'].includes(err.name)) {
                const msg = 'PDF export error: ' + err.message;
                showToast(msg, 'error');
                return;
            }
        }
    }

    // If not generated yet, auto-generate first, then let user confirm/save with suggested name
    if (!currentGeneratedDocId) {
        await submitGenerateDocument();
        if (!currentGeneratedDocId) {
            return;
        }
    }

    if (isDocumentDirty) {
        await saveDocumentContentChanges();
    }

    const suggestedName = getSuggestedPdfFilename();
    if (!openPdfSaveAsModal(suggestedName)) {
        try {
            const { blob, serverFilename } = await _fetchPdfBlob(_buildPdfApiUrl(suggestedName, false));
            _triggerBrowserBlobDownload(blob, serverFilename || suggestedName);
        } catch (err) {
            const msg = 'PDF export error: ' + err.message;
            showToast(msg, 'error');
        }
    }
}


function applyFieldsToStudioForm(fields) {
    if (!fields || typeof fields !== 'object') return;
    for (const [key, val] of Object.entries(fields)) {
        if (val === undefined || val === null || val === '') continue;
        const el = document.getElementById(`doc_field_${key}`);
        if (el) {
            el.value = val;
            if (el.tagName && el.tagName.toLowerCase() === 'textarea') {
                autoExpandTextarea(el);
            }
        }
    }
    const refInput = document.getElementById('formRefNo');
    const dateInput = document.getElementById('formDate');
    const dateText = document.getElementById('formDateText');

    if (refInput && fields.reference_number) refInput.value = fields.reference_number;
    if (dateInput && fields.date) {
        dateInput.value = fields.date;
        if (dateText) dateText.textContent = fields.date;
        syncDateToPicker(fields.date);
    }
    if (fields.classification) {
        setClassification(fields.classification);
    }
    if (fields.signature_style) {
        currentPreviewSigStyle = fields.signature_style;
    }
    const presetSelect = document.getElementById('doc_field_letterhead_preset');
    if (presetSelect) {
        let matchedPreset = fields.letterhead_preset || '';
        if (!matchedPreset && fields.organization) {
            const orgUpper = String(fields.organization).trim().toUpperCase();
            for (const [key, preset] of Object.entries(LETTERHEAD_PRESETS)) {
                if (preset.org.toUpperCase() === orgUpper) {
                    matchedPreset = key;
                    break;
                }
            }
            if (!matchedPreset) matchedPreset = 'custom';
        }
        if (matchedPreset) presetSelect.value = matchedPreset;
    }
}

function autoResizeStudioPromptBar(el) {
    if (!el) return;
    el.style.height = 'auto';
    const nextH = Math.min(Math.max(el.scrollHeight, 26), 92);
    el.style.height = `${nextH}px`;
}

function updateRegenerateButtonLabel() {
    const input = document.getElementById('docRegenerateComment');
    const label = document.getElementById('btnRegenerateText');
    const hasText = Boolean(input && input.value && input.value.trim().length > 0);

    if (input) {
        if (!currentGeneratedDocId) {
            input.placeholder = "Write a standalone prompt (who, what, why — any order) to create the doc...";
        } else {
            input.placeholder = "Add revision or restructuring instructions (e.g. 'Add clearance clause', 'Change To to Adjutant')...";
        }
    }

    if (!label) return;
    if (!currentGeneratedDocId) {
        label.textContent = hasText ? 'Generate from Prompt' : 'Generate';
    } else {
        label.textContent = hasText ? 'Apply Changes' : 'Regenerate';
    }
}

async function handleDocumentRegenerate(restorePrevious = false) {
    if (!currentGeneratedDocId) {
        submitGenerateDocument();
        return;
    }

    const commentInput = document.getElementById('docRegenerateComment');
    const instruction = commentInput ? commentInput.value.trim() : '';

    const btn = document.getElementById('btnDocRegenerate');
    const saveStatus = document.getElementById('paperSaveStatus');

    if (btn) btn.disabled = true;
    if (saveStatus) saveStatus.textContent = instruction ? 'Applying revision...' : 'Regenerating...';

    try {
        const resp = await fetch(`/api/agent/revise/${currentGeneratedDocId}/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({ instruction, restore_previous: restorePrevious })
        });

        const data = await resp.json();
        if (resp.ok && data.status === 'ok') {
            const doc = data.document;
            loadDocumentIntoStudio(doc);
            isDocumentDirty = false;

            const metaEl = document.getElementById('docResultMeta');
            if (metaEl) {
                const label = instruction ? `Revised (v${doc.version})` : `Regenerated (v${doc.version})`;
                metaEl.textContent = `${label} in ${doc.generation_time}s • ${doc.model_used}`;
            }

            const sizeBadge = document.getElementById('downloadFileSizeBadge');
            if (sizeBadge && doc.file_size) sizeBadge.textContent = doc.file_size;

            if (saveStatus) {
                saveStatus.textContent = 'Word doc synced';
                saveStatus.classList.remove('dirty');
            }

            if (commentInput) {
                commentInput.value = '';
                autoResizeStudioPromptBar(commentInput);
            }
            updateRegenerateButtonLabel();

            addDocumentToSidebar(doc);
            loadFieldSuggestions(currentDocType);
        } else {
            showToast('Regeneration error: ' + (data.error || 'Failed'), 'error');
        }
    } catch (err) {
        showToast('Communication error: ' + err.message, 'error');
    } finally {
        if (btn) btn.disabled = false;
    }
}

const WEEKLY_MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

function formatMilDateObj(dt) {
    const d = String(dt.getDate()).padStart(2, '0');
    const m = WEEKLY_MONTH_NAMES[dt.getMonth()];
    const y = dt.getFullYear();
    return `${d} ${m} ${y}`;
}

function parseWeeklyDateInput(val) {
    const s = String(val || '').trim();
    if (!s) return null;
    const m = s.match(/^(\d{1,2})\s+([A-Za-z]+)\s+(\d{2,4})$/);
    if (m) {
        const day = parseInt(m[1], 10);
        const monAbbr = m[2].slice(0, 3).toLowerCase();
        const monIdx = WEEKLY_MONTH_NAMES.findIndex(x => x.toLowerCase() === monAbbr);
        let yr = parseInt(m[3], 10);
        if (m[3].length === 2) yr += 2000;
        if (monIdx !== -1 && !isNaN(day) && !isNaN(yr)) {
            return new Date(yr, monIdx, day);
        }
    }
    const iso = s.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);
    if (iso) {
        return new Date(parseInt(iso[1], 10), parseInt(iso[2], 10) - 1, parseInt(iso[3], 10));
    }
    const fallback = new Date(s);
    return isNaN(fallback.getTime()) ? null : fallback;
}

function parseWeeklyShortDateParts(val) {
    const s = String(val || '').trim();
    if (!s) return null;
    const m = s.match(/^(\d{1,2})\s+([A-Za-z]+)\s+(\d{2,4})$/);
    if (!m) return null;
    return {
        day: m[1].padStart(2, '0'),
        mon: m[2].slice(0, 3).toUpperCase(),
        yr2: m[3].slice(-2),
    };
}

function formatWeeklyShortDate(val) {
    const parts = parseWeeklyShortDateParts(val);
    if (parts) {
        return `${parts.day} ${parts.mon} ${parts.yr2}`;
    }
    return String(val || '').trim().toUpperCase();
}

function computeWeeklyDates(periodName) {
    const label = String(periodName || '').toLowerCase();
    if (label.indexOf('custom') !== -1) return null;
    const today = new Date();
    let start = new Date(today.getTime());
    let end = new Date(today.getTime());
    if (label.indexOf('since last') !== -1) {
        const carrySel = document.getElementById('carryPrevDocSelect');
        const selectedDoc = carrySel && _carryDocsMap[carrySel.value];
        const refTo = (selectedDoc && selectedDoc.fields && selectedDoc.fields.to_date) || window._lastWeeklyToDate || '';
        const parsed = parseWeeklyDateInput(refTo);
        if (parsed && parsed.getTime() <= today.getTime()) {
            start = parsed;
        } else {
            start.setDate(today.getDate() - 7);
        }
    } else if (label.indexOf('previous') !== -1) {
        start.setDate(today.getDate() - 14);
        end.setDate(today.getDate() - 7);
    } else if (label.indexOf('month') !== -1) {
        start = new Date(today.getFullYear(), today.getMonth(), 1);
    } else {
        start.setDate(today.getDate() - 7);
    }
    return {
        fromDate: formatMilDateObj(start),
        toDate: formatMilDateObj(end)
    };
}

function resolveWeeklyUnitCode(fields) {
    fields = fields || {};
    if (fields.unit_code && String(fields.unit_code).trim()) {
        return String(fields.unit_code).trim().toUpperCase();
    }
    if (fields.letterhead_preset && LETTERHEAD_PRESETS[fields.letterhead_preset] && LETTERHEAD_PRESETS[fields.letterhead_preset].unit_code) {
        return LETTERHEAD_PRESETS[fields.letterhead_preset].unit_code;
    }
    if (window.USER_UNIT_CODE) {
        return String(window.USER_UNIT_CODE).trim().toUpperCase();
    }
    const org = String(fields.organization || fields.from_department || '').toUpperCase();
    if (org.indexOf('SCRI') !== -1) return 'SCRI';
    if (org.indexOf('FCE') !== -1 || org.indexOf('COMBAT') !== -1) return 'FCE';
    if (org.indexOf('CTW') !== -1 || org.indexOf('CADET') !== -1) return 'CTW';
    if (org.indexOf('IT') !== -1 || org.indexOf('INFORMATION') !== -1) return 'CME-IT';
    if (org.indexOf('FE&M') !== -1 || org.indexOf('ELEC') !== -1) return 'FE&M';
    return 'SCRI';
}

function formatWeeklyPeriodHeading(fields) {
    fields = fields || {};
    const customSubj = String(fields.subject || '').trim();
    if (customSubj && customSubj.indexOf('[OFFICIAL SUBJECT') === -1) {
        return customSubj.toUpperCase();
    }
    const unitCode = resolveWeeklyUnitCode(fields);
    const fallbackDates = computeWeeklyDates(fields.reporting_period || 'Current Week (Last 7 Days)');
    const fromVal = fields.from_date || (fallbackDates ? fallbackDates.fromDate : '');
    const toVal = fields.to_date || (fallbackDates ? fallbackDates.toDate : '');
    const fromParts = parseWeeklyShortDateParts(fromVal);
    const toParts = parseWeeklyShortDateParts(toVal);
    if (fromParts && toParts) {
        const fromStr = (fromParts.yr2 === toParts.yr2)
            ? `${fromParts.day} ${fromParts.mon}`
            : `${fromParts.day} ${fromParts.mon} ${fromParts.yr2}`;
        const toStr = `${toParts.day} ${toParts.mon} ${toParts.yr2}`;
        return `WEEKLY UPDATE ${unitCode}: FROM ${fromStr} TO ${toStr}`;
    }
    const fromShort = formatWeeklyShortDate(fromVal);
    const toShort = formatWeeklyShortDate(toVal);
    if (fromShort && toShort) {
        return `WEEKLY UPDATE ${unitCode}: FROM ${fromShort} TO ${toShort}`;
    }
    if (fromShort) {
        return `WEEKLY UPDATE ${unitCode}: ${fromShort}`;
    }
    return `WEEKLY UPDATE ${unitCode}`;
}

function refreshWeeklyHeadingPreview() {
    if (currentDocType !== 'weekly_report') return;
    const el = document.getElementById('docPaperSubjectText');
    if (el) {
        el.textContent = formatWeeklyPeriodHeading(collectCurrentFormFields());
    }
}

function splitWeeklyLeadIn(text) {
    if (!text) return { leadin: '', rest: '' };
    const abbrSet = /^(?:m\/s|dr|prof|mr|mrs|ms|col|lt|maj|gen|brig|capt|sub|hav|nk|sep|hon|retd|no|dt|sr|jr|st|vs|etc|e\.g|i\.e|fig|ref|approx|w\.e\.f|wef|tele|http|https)$/i;
    const stripped = text.trim();
    let pos = 0;
    const maxScan = Math.min(stripped.length, 75);
    while (pos < maxScan) {
        const slice = stripped.slice(pos);
        const match = slice.match(/[.:](?=\s+\S)/);
        if (!match) break;
        const splitAt = pos + match.index + 1;
        const candidate = stripped.slice(0, splitAt).trim();
        const rest = stripped.slice(splitAt).trim();
        const tokens = candidate.slice(0, -1).trim().split(/\s+/);
        const lastTok = tokens.length ? tokens[tokens.length - 1] : '';
        if (abbrSet.test(lastTok) || (lastTok.length <= 2 && /^[a-z]+$/i.test(lastTok) && candidate.endsWith('.'))) {
            pos = splitAt;
            continue;
        }
        const words = candidate.split(/\s+/);
        if (words.length >= 1 && words.length <= 8 && candidate.length <= 68 && rest) {
            return { leadin: candidate, rest: rest };
        }
        break;
    }
    return { leadin: '', rest: stripped };
}

function _isPipeTableLine(line) {
    return Boolean(line && line.indexOf('|') !== -1 && (line.match(/\|/g) || []).length >= 2);
}

function _isTableSeparatorLine(line) {
    const stripped = String(line || '').trim().replace(/^\|+|\|+$/g, '');
    if (!stripped) return false;
    const cells = stripped.split('|');
    return cells.length > 0 && cells.every(c => /^\s*:?-{2,}:?\s*$/.test(c));
}

function _splitPipeTableRow(line) {
    let s = String(line || '').trim();
    if (s.startsWith('|')) s = s.slice(1);
    if (s.endsWith('|')) s = s.slice(0, -1);
    return s.split('|').map(c => c.trim());
}

function _renderPipeTableHtml(tableLines) {
    const rows = [];
    let hasHeader = false;
    tableLines.forEach((rawLine, idx) => {
        if (_isTableSeparatorLine(rawLine)) {
            if (idx === 1 && rows.length === 1) {
                hasHeader = true;
            }
            return;
        }
        rows.push(_splitPipeTableRow(rawLine));
    });
    if (rows.length === 0) return '';
    const colCount = rows.reduce((maxC, r) => Math.max(maxC, r.length), 0);
    let html = '<table class="paper-table">';
    rows.forEach((row, rIdx) => {
        const isHeadRow = (rIdx === 0 && (hasHeader || rows.length > 1));
        if (rIdx === 0 && isHeadRow) html += '<thead>';
        if (rIdx === 1 || (!isHeadRow && rIdx === 0)) {
            if (rIdx === 0) html += '<tbody>';
        }
        html += '<tr>';
        for (let c = 0; c < colCount; c++) {
            const cellText = escapeHtml(row[c] !== undefined ? row[c] : '');
            const tag = isHeadRow ? 'th' : 'td';
            html += `<${tag}>${cellText}</${tag}>`;
        }
        html += '</tr>';
        if (rIdx === 0 && isHeadRow) {
            html += '</thead><tbody>';
        }
    });
    html += '</tbody></table>';
    return html;
}

function renderWeeklyParagraphHtml(rawContent) {
    const lines = (rawContent || '').split('\n').map(p => p.trim()).filter(p => p.length > 0);
    const blocks = [];
    let idx = 0;
    while (idx < lines.length) {
        if (_isPipeTableLine(lines[idx])) {
            const tableLines = [];
            while (idx < lines.length && _isPipeTableLine(lines[idx])) {
                tableLines.push(lines[idx]);
                idx += 1;
            }
            const tableHtml = _renderPipeTableHtml(tableLines);
            if (tableHtml) {
                blocks.push(tableHtml);
                continue;
            }
        }

        const line = lines[idx];
        idx += 1;
        let indentPx = 0;
        if (/^\d+\.\d+\.\d+\.?\s+/.test(line)) {
            indentPx = 44;
        } else if (/^\d+\.\d+\.?\s+/.test(line) || /^\([a-z0-9]+\)\s+/i.test(line) || /^[a-z]\)\s+/i.test(line)) {
            indentPx = 24;
        }

        let innerHtml = '';
        const numMatch = line.match(/^(\d+(?:\.\d+)*\.?|\([a-z0-9]+\)|[a-z]\)|[-•])\s+(.*)$/i);
        const prefix = numMatch ? `${numMatch[1]} ` : '';
        const restBody = numMatch ? numMatch[2].trim() : line;
        const split = splitWeeklyLeadIn(restBody);
        const isClosing = /(?:given in|given below|succeeding|for your info|for info|necessary action)/i.test(restBody);

        if (split.leadin) {
            innerHtml = `<strong>${escapeHtml(prefix + split.leadin)}</strong> ${escapeHtml(split.rest)}`;
        } else if (numMatch && restBody.split(/\s+/).length <= 6 && restBody.length <= 55 && !isClosing) {
            innerHtml = `<strong>${escapeHtml(prefix + restBody)}</strong>`;
        } else {
            innerHtml = escapeHtml(line);
        }

        const topMargin = isClosing && /^(?:for your info|for your necessary|submitted for)/i.test(restBody) ? ' margin-top: 10px;' : '';
        blocks.push(`<p class="paper-para" style="margin-left: ${indentPx}px; text-indent: 0;${topMargin}">${innerHtml}</p>`);
    }
    return blocks.join('');
}

function renderDocumentPaperPreview(doc, fields) {
    fields = fields || {};
    const isLetter = doc.doc_type === 'formal_letter';
    const isMemo = doc.doc_type === 'office_memo';
    const isMoM = doc.doc_type === 'meeting_minutes';
    const isNote = doc.doc_type === 'office_note';
    const isOrder = doc.doc_type === 'office_order';
    const isLeave = doc.doc_type === 'leave_application';
    const isWeekly = doc.doc_type === 'weekly_report';

    let docTypeBanner = '';
    if (isMemo) docTypeBanner = '<div class="paper-subject" style="font-size:0.95rem; margin: 4px 0;">OFFICE MEMORANDUM</div>';
    else if (isMoM) docTypeBanner = '<div class="paper-subject" style="font-size:0.95rem; margin: 4px 0;">MINUTES OF MEETING</div>';
    else if (isNote) docTypeBanner = '<div class="paper-subject" style="font-size:0.95rem; margin: 4px 0;">OFFICE NOTE / NOTE SHEET</div>';
    else if (isOrder) docTypeBanner = '<div class="paper-subject" style="font-size:0.95rem; margin: 4px 0;">OFFICE ORDER</div>';
    else if (isLeave) docTypeBanner = '<div class="paper-subject" style="font-size:0.95rem; margin: 4px 0;">APPLICATION FOR LEAVE</div>';

    let headerHtml = '';
    let metaHtml = '';
    let recipientHtml = '';
    let subjectHtml = '';

    if (isWeekly) {
        const weeklyOrg = fields.organization || (LETTERHEAD_PRESETS.feme_scri ? LETTERHEAD_PRESETS.feme_scri.org : 'FAC OF ELECT & MECH ENGG (SCRI)');
        const weeklyTele = String(fields.tele || window.USER_TELE || '7532').replace(/^Tele:\s*/i, '').trim();
        const weeklyTo = fields.to_name || fields.to || window.USER_WEEKLY_TO || 'HQ FE&M';
        const weeklyDate = fields.date || formatMilDateObj(new Date());
        const weeklyHeading = formatWeeklyPeriodHeading(fields);

        headerHtml = `
            <div class="paper-header" style="border-bottom: none; padding-bottom: 4px;">
                <div style="text-align: left; font-size: 0.78rem; margin-bottom: 8px;">
                    <span id="docPaperTele" contenteditable="true" spellcheck="false" class="paper-editable" title="Click to edit Tele">Tele: ${escapeHtml(weeklyTele)}</span>
                </div>
                <div style="text-align: center; font-weight: 700; text-decoration: underline; font-size: 0.96rem; margin-bottom: 10px;" class="paper-org paper-editable" id="docPaperOrg" contenteditable="true" spellcheck="false" title="Click to edit Wing Heading">${escapeHtml(weeklyOrg)}</div>
            </div>
        `;

        metaHtml = `
            <div class="paper-meta-row" style="margin-bottom: 10px;">
                <div style="display: flex; flex-direction: column; gap: 2px;">
                    <span>Ref: <strong id="docPaperRef" contenteditable="true" spellcheck="false" class="paper-editable" placeholder="Ref No." title="Click to edit Ref No">${escapeHtml(fields.reference_number || 'CME/SCRI/WKLY/2026/01')}</strong></span>
                </div>
                <div style="display: flex; flex-direction: column; text-align: right; gap: 2px;">
                    <span>dt <span id="docPaperDate" contenteditable="true" spellcheck="false" class="paper-editable" placeholder="Date" title="Click to edit Date">${escapeHtml(weeklyDate)}</span></span>
                </div>
            </div>
        `;

        recipientHtml = `
            <div class="paper-to" style="margin-bottom: 12px;">
                <strong><div id="docPaperTo" contenteditable="true" spellcheck="false" class="paper-editable" placeholder="[Addressee HQ]" title="Click to edit Addressee">${escapeHtml(weeklyTo).replace(/\n/g, '<br/>')}</div></strong>
            </div>
        `;

        subjectHtml = `
            <div class="paper-subject" id="docPaperSubject" style="text-align: center; margin: 12px 0;">
                <strong><u><span id="docPaperSubjectText" contenteditable="true" spellcheck="false" class="paper-editable" placeholder="[WEEKLY UPDATE HEADING]" title="Click to edit Weekly Update Heading">${escapeHtml(weeklyHeading)}</span></u></strong>
            </div>
        `;
    } else {
        headerHtml = `
            <div class="paper-header">
                <div class="paper-org paper-editable" id="docPaperOrg" contenteditable="true" spellcheck="false" title="Click to edit organization">${escapeHtml(fields.organization || 'COLLEGE OF MILITARY ENGINEERING')}</div>
                <div class="paper-sub paper-editable" id="docPaperSub" contenteditable="true" spellcheck="false" title="Click to edit subtitle">${escapeHtml(fields.sub_header || 'Dapodi, Pune – 411031 • Corps of Engineers')}</div>
                ${docTypeBanner}
                <div class="paper-divider"></div>
            </div>
        `;

        metaHtml = `
            <div class="paper-meta-row">
                <div style="display: flex; flex-direction: column; gap: 2px;">
                    <span id="docPaperTele" contenteditable="true" spellcheck="false" class="paper-editable" title="Click to edit Tele">${escapeHtml(fields.tele || 'Tele: 020-27146000/2204')}</span>
                    <span>Ref: <strong id="docPaperRef" contenteditable="true" spellcheck="false" class="paper-editable" placeholder="Ref No." title="Click to edit Ref No">${escapeHtml(fields.reference_number || 'CME/CEW/2026/1104')}</strong></span>
                </div>
                <div style="display: flex; flex-direction: column; text-align: right; gap: 2px;">
                    <span id="docPaperWing" contenteditable="true" spellcheck="false" class="paper-editable" placeholder="Wing / Department" title="Click to edit Wing">${escapeHtml(fields.from_department || 'Combat Engineering Wing')}</span>
                    <span id="docPaperStation" contenteditable="true" spellcheck="false" class="paper-editable" placeholder="Station" title="Click to edit Station">${escapeHtml(fields.station || 'CME, Pune – 411031')}</span>
                    <span id="docPaperDate" contenteditable="true" spellcheck="false" class="paper-editable" placeholder="Date" title="Click to edit Date">${escapeHtml(fields.date || 'Today')}</span>
                </div>
            </div>
        `;

        let toVal = fields.to_name || fields.to || '';
        if (isLeave && !toVal.trim()) {
            toVal = 'The Commandant,\nCollege of Military Engineering,\nDapodi, Pune – 411031';
        }
        recipientHtml = `
            <div class="paper-to">
                <strong>To,</strong><br>
                <div id="docPaperTo" contenteditable="true" spellcheck="false" class="paper-editable" placeholder="[Recipient Designation &amp; HQ Address]" title="Click to edit Addressee">${toVal.trim().length > 0 ? escapeHtml(toVal).replace(/\n/g, '<br/>') : ''}</div>
            </div>
        `;

        let subjectClean = fields.subject || fields.meeting_title || fields.title || '';
        if (isLeave && !subjectClean.trim()) {
            subjectClean = `APPLICATION FOR ${(fields.leave_type || 'CASUAL LEAVE').toUpperCase()}`;
        }
        subjectClean = subjectClean.replace(/key\s+points\s*:?/gi, '').replace(/^subject\s*:?/gi, '').trim();

        subjectHtml = `
            <div class="paper-subject" id="docPaperSubject">
                <strong>SUBJECT:</strong> <u><span id="docPaperSubjectText" contenteditable="true" spellcheck="false" class="paper-editable" placeholder="[OFFICIAL SUBJECT LINE]" title="Click to edit Subject">${escapeHtml(subjectClean.toUpperCase())}</span></u>
            </div>
        `;
    }

    const hasContent = Boolean(doc && doc.generated_content && doc.generated_content.trim().length > 0);

    let paragraphsHtml = '';
    if (hasContent) {
        if (isWeekly || doc.generated_content.indexOf('|') !== -1) {
            paragraphsHtml = renderWeeklyParagraphHtml(doc.generated_content);
        } else {
            paragraphsHtml = (doc.generated_content || '').split('\n')
                .map(p => p.trim())
                .filter(p => p.length > 0)
                .map(p => `<p class="paper-para">${escapeHtml(p)}</p>`)
                .join('');
        }
    } else if (isWeekly) {
        paragraphsHtml = `
            <div class="paper-draft-placeholder">
                <div class="placeholder-watermark">
                    <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
                        <rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect>
                        <line x1="16" y1="2" x2="16" y2="6"></line>
                        <line x1="8" y1="2" x2="8" y2="6"></line>
                        <line x1="3" y1="10" x2="21" y2="10"></line>
                    </svg>
                    <div class="placeholder-title">Commander's Weekly Update Ready</div>
                    <div class="placeholder-sub">
                        All fields are optional. Pick a reporting period, add updates or insert section templates on the left, then click <strong>"Generate Document"</strong>.
                    </div>
                </div>
            </div>
        `;
    } else {
        paragraphsHtml = `
            <div class="paper-draft-placeholder">
                <div class="placeholder-watermark">
                    <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                        <polyline points="14 2 14 8 20 8"></polyline>
                        <line x1="16" y1="13" x2="8" y2="13"></line>
                        <line x1="16" y1="17" x2="8" y2="17"></line>
                    </svg>
                    <div class="placeholder-title">Awaiting Formulation Directives</div>
                    <div class="placeholder-sub">
                        Enter addressee, subject, and operational brief on the left, then click <strong>"Generate Document"</strong> to draft your official military document.
                    </div>
                </div>
            </div>
        `;
    }

    const fromName = fields.from_name || '';
    const fromRank = fields.from_rank || '';
    const fromApp = fields.from_appointment || '';
    const fromAuth = fields.from_authority || '';
    const dateStr = fields.date || 'Today';

    const currentSigId = fields._signature_asset_id !== undefined ? fields._signature_asset_id : (activeSignatureAssetId || getElValue('doc_field_signature_asset') || '');
    let activeSigAsset = null;
    if (currentSigId && currentSigId !== 'none' && Array.isArray(userSignatureAssets)) {
        activeSigAsset = userSignatureAssets.find(s => s.id === currentSigId);
    }
    if (!activeSigAsset && currentSigId !== 'none' && Array.isArray(userSignatureAssets)) {
        activeSigAsset = userSignatureAssets.find(s => s.is_default);
    }

    let sigGraphicHtml = '';
    if (currentSigId === 'none' || fields._no_signature) {
        sigGraphicHtml = '<div class="mil-signature-line" style="height: 38px;"></div>';
    } else if (activeSigAsset && activeSigAsset.url) {
        sigGraphicHtml = `
            <div class="mil-signature-line" style="min-height: 70px; display: flex; justify-content: flex-end; align-items: center; margin-bottom: 4px;">
                <img src="${activeSigAsset.url}" alt="${escapeHtml(activeSigAsset.label)}" style="height: 68px; max-width: 220px; object-fit: contain; display: block;" />
            </div>
        `;
    } else {
        sigGraphicHtml = `
            <div class="mil-signature-line">
                <svg class="signature-svg" viewBox="0 0 160 40" fill="none" stroke="#1e3a8a" stroke-width="1.6" stroke-linecap="round">
                    <path d="M12 28 C 28 14, 34 8, 48 14 C 58 18, 52 30, 68 22 C 82 14, 78 8, 98 16 C 112 22, 118 14, 134 11 C 142 9, 146 22, 154 20"></path>
                    <path d="M42 21 C 62 21, 102 23, 138 19" stroke-width="1.1"></path>
                </svg>
            </div>
        `;
    }

    const sigStyle = fields.signature_style || window.USER_SIG_STYLE || 'military';
    let rightSignBlockHtml = '';

    if (sigStyle === 'eoffice') {
        rightSignBlockHtml = `
            <div class="eoffice-dsc-box">
                <div class="paper-sig-quick-actions no-print">
                    <button type="button" class="sig-action-btn" onclick="openSignatureQuickModal()" title="Modify Signatory Credentials">
                        <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
                        <span>Edit</span>
                    </button>
                    <button type="button" class="sig-action-btn" onclick="togglePreviewSigStyle()" title="Switch to Classic Military format">
                        <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="16 3 21 3 21 8"/><line x1="4" y1="20" x2="21" y2="3"/><polyline points="21 16 21 21 16 21"/><line x1="15" y1="15" x2="21" y2="21"/></svg>
                        <span>Switch to Military</span>
                    </button>
                </div>
                <div class="eoffice-dsc-header">SIGNATURE BLOCK</div>
                ${activeSigAsset && activeSigAsset.url ? `<div style="text-align: center; margin: 4px 0;"><img src="${activeSigAsset.url}" style="height: 52px; max-width: 180px; object-fit: contain;" /></div>` : ""}
                <table class="eoffice-dsc-table">
                    <tr>
                        <td class="dsc-label">Prepared by:</td>
                        <td class="dsc-val"><strong>(<span id="docPaperSignName" contenteditable="true" spellcheck="false" class="paper-editable" title="Click to edit">${escapeHtml(fromName || 'Issuing Officer')}</span>)</strong></td>
                    </tr>
                    ${(fromRank || fromApp) ? `
                    <tr>
                        <td class="dsc-label">Role:</td>
                        <td class="dsc-val"><span id="docPaperSignRank" contenteditable="true" spellcheck="false" class="paper-editable" title="Click to edit rank">${escapeHtml(fromRank)}</span><span id="docPaperSignSep">${(fromRank && fromApp) ? ', ' : ''}</span><span id="docPaperSignAppointment" contenteditable="true" spellcheck="false" class="paper-editable" title="Click to edit appointment">${escapeHtml(fromApp)}</span></td>
                    </tr>` : ''}
                    ${fromAuth ? `
                    <tr>
                        <td class="dsc-label">Authority:</td>
                        <td class="dsc-val"><span id="docPaperSignAuthority" contenteditable="true" spellcheck="false" class="paper-editable" title="Click to edit authority">${escapeHtml(fromAuth)}</span></td>
                    </tr>` : ''}
                    <tr>
                        <td class="dsc-label">Location:</td>
                        <td class="dsc-val">${escapeHtml(fields.station || 'CME, Dapodi, Pune')}</td>
                    </tr>
                    <tr>
                        <td class="dsc-label">Date:</td>
                        <td class="dsc-val"><span id="docPaperSignDate">${escapeHtml(dateStr)}</span> IST</td>
                    </tr>
                </table>
            </div>
        `;
    } else {
        // Authentic Indian Army Military Staff Duties Format
        rightSignBlockHtml = `
            <div class="paper-signature-mil">
                <div class="paper-sig-quick-actions no-print">
                    <button type="button" class="sig-action-btn" onclick="openSignatureQuickModal()" title="Modify Signatory Credentials & Style">
                        <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
                        <span>Edit Signatory</span>
                    </button>
                    <button type="button" class="sig-action-btn" onclick="togglePreviewSigStyle()" title="Switch to e-Office signature format">
                        <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="16 3 21 3 21 8"/><line x1="4" y1="20" x2="21" y2="3"/><polyline points="21 16 21 21 16 21"/><line x1="15" y1="15" x2="21" y2="21"/></svg>
                        <span>Switch to e-Office sign-off</span>
                    </button>
                </div>
${sigGraphicHtml}
                <div class="mil-signer-name">
                    (<span id="docPaperSignName" contenteditable="true" spellcheck="false" class="paper-editable" title="Click to edit Signatory Name">${escapeHtml(fromName || 'Issuing Officer')}</span>)
                </div>
                ${(fromRank || fromApp) ? `
                <div class="mil-signer-role">
                    <span id="docPaperSignRank" contenteditable="true" spellcheck="false" class="paper-editable" title="Click to edit Rank">${escapeHtml(fromRank)}</span><span id="docPaperSignSep">${(fromRank && fromApp) ? ', ' : ''}</span><span id="docPaperSignAppointment" contenteditable="true" spellcheck="false" class="paper-editable" title="Click to edit Appointment">${escapeHtml(fromApp)}</span>
                </div>` : ''}
                ${fromAuth ? `
                <div class="mil-signer-auth">
                    <span id="docPaperSignAuthority" contenteditable="true" spellcheck="false" class="paper-editable" title="Click to edit Authority">${escapeHtml(fromAuth)}</span>
                </div>` : ''}
            </div>
        `;
    }

    let signHtml = `
        <div class="paper-signature-block">
            <div class="paper-encl-summary">
                ${fields.enclosures ? `<div class="paper-encl-title">Encl: <span id="docPaperEncl" contenteditable="true" spellcheck="false" class="paper-editable" title="Click to edit enclosures">${escapeHtml(fields.enclosures)}</span></div>` : ''}
                ${(fields.cc || fields.cc_list) ? `<div id="docPaperCcWrapper" style="margin-top: 4px; font-size: 0.76rem; color: #475569;">Copy to: <span id="docPaperCc" contenteditable="true" spellcheck="false" class="paper-editable" title="Click to edit CC list">${escapeHtml(fields.cc || fields.cc_list)}</span></div>` : ''}
            </div>
            ${rightSignBlockHtml}
        </div>
    `;

    const isNoneClass = currentClassification === 'NONE';
    const stampClass = isNoneClass ? '' : `stamp-${currentClassification.toLowerCase()}`;
    const stampStyle = isNoneClass ? ' style="display: none;"' : '';
    const topBadgeHtml = `<span class="paper-classified-badge ${stampClass}" id="docPaperClassTop"${stampStyle}>${isNoneClass ? '' : currentClassification}</span>`;
    const botBadgeHtml = `<span class="paper-classified-badge ${stampClass}" id="docPaperClassBottom"${stampStyle}>${isNoneClass ? '' : currentClassification}</span>`;

    return `
        <div class="paper-sheet">
            <div class="paper-classified-header">
                ${topBadgeHtml}
            </div>
            ${headerHtml}
            ${metaHtml}
            ${recipientHtml}
            ${subjectHtml}
            ${isLetter ? `<div class="paper-salutation"><span id="docPaperSalutation" contenteditable="true" spellcheck="false" class="paper-editable" title="Click to edit Salutation">${escapeHtml(fields.salutation || 'Sir,')}</span></div>` : ''}
            <div class="paper-body" id="paperBodyContent" ${hasContent ? 'contenteditable="true" spellcheck="true" title="Click anywhere to edit text directly"' : ''}>${paragraphsHtml}</div>
            ${signHtml}
            <div class="paper-classified-footer" style="${isNoneClass ? 'margin-top: 8px;' : 'margin-top: 24px;'}">
                ${botBadgeHtml}
            </div>
        </div>
    `;
}

function addDocumentToSidebar(doc) {
    const list = document.getElementById('sidebarDocList');
    if (!list) return;

    const docId = doc.document_id || doc.id;
    if (!docId) return;

    const resolvedDocType = doc.doc_type || doc.document_type || '';
    const existing = list.querySelector(`.doc-sidebar-item[data-doc-id="${docId}"]`);
    if (existing) {
        if (resolvedDocType) existing.setAttribute('data-doc-type', resolvedDocType);
        const titleSpan = existing.querySelector('.doc-item-title');
        const metaSpan = existing.querySelector('.doc-item-meta');
        if (titleSpan) {
            titleSpan.innerHTML = `${escapeHtml(doc.title)} ${doc.is_locked ? '<span class="sidebar-lock-badge">🔒</span>' : ''}`;
        }
        if (metaSpan) {
            metaSpan.textContent = `${doc.file_size} • v${doc.version || 1}${doc.is_locked ? ' • Locked' : ''}`;
        }
        filterSidebarDocuments();
        return;
    }

    const item = document.createElement('div');
    item.id = `doc-item-${docId}`;
    item.className = `doc-sidebar-item ${doc.is_locked ? 'is-locked' : ''}`;
    item.setAttribute('data-doc-id', docId);
    item.setAttribute('data-doc-type', resolvedDocType);
    item.setAttribute('data-locked', doc.is_locked ? 'true' : 'false');
    item.title = doc.is_locked ? `🔒 Locked Document: ${doc.title}` : `Click to preview ${doc.title}`;
    item.onclick = (e) => handleDocItemClick(e, docId, Boolean(doc.is_locked));

    const lockBadge = doc.is_locked ? '<span class="sidebar-lock-badge">🔒</span>' : '';
    item.innerHTML = `
        <span class="doc-item-icon">
            ${doc.is_locked ? 
                `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" class="text-maroon">
                    <rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>
                    <path d="M7 11V7a5 5 0 0 1 10 0v4"></path>
                </svg>` : 
                `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                    <polyline points="14 2 14 8 20 8"></polyline>
                    <line x1="16" y1="13" x2="8" y2="13"></line>
                    <line x1="16" y1="17" x2="8" y2="17"></line>
                </svg>`
            }
        </span>
        <div class="doc-item-info">
            <span class="doc-item-title">${escapeHtml(doc.title)} ${lockBadge}</span>
            <span class="doc-item-meta">${doc.file_size} • v${doc.version || 1}${doc.is_locked ? ' • Locked' : ''}</span>
        </div>
        <div class="doc-item-actions">
            <a href="/documents/${docId}/view/" target="_blank" rel="noopener" class="btn-icon-sm" title="Open in new tab to view / compare" onclick="event.stopPropagation();">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path>
                    <polyline points="15 3 21 3 21 9"></polyline>
                    <line x1="10" y1="14" x2="21" y2="3"></line>
                </svg>
            </a>
            <button type="button" class="btn-icon-sm" title="Clone into a new draft" onclick="cloneDocumentFromId(event, '${docId}')">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                    <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                </svg>
            </button>
            <button type="button" class="btn-icon-sm delete delete-doc-btn" data-id="${docId}" title="Delete document" onclick="startInlineDocDelete(event, '${docId}')">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <polyline points="3 6 5 6 21 6"></polyline>
                    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                </svg>
            </button>
        </div>
    `;

    // Remove "No documents yet" notice if present
    const emptyNotice = list.querySelector('.no-docs-notice');
    if (emptyNotice) {
        emptyNotice.remove();
    }

    list.insertBefore(item, list.firstChild);

    // Update count badge
    const badge = document.getElementById('docCountBadge');
    if (badge) {
        badge.textContent = list.querySelectorAll('.doc-sidebar-item').length;
    }
    filterSidebarDocuments();
}

let _sidebarDocTypeFilter = 'all';

function setSidebarDocTypeFilter(filterKey, btnEl) {
    _sidebarDocTypeFilter = filterKey || 'all';
    document.querySelectorAll('#sidebarDocTypePills .sidebar-doc-filter-btn').forEach(btn => {
        btn.classList.toggle('active', btn === btnEl || btn.getAttribute('data-doc-filter') === _sidebarDocTypeFilter);
    });
    filterSidebarDocuments();
}

function filterSidebarDocuments() {
    const list = document.getElementById('sidebarDocList');
    if (!list) return;
    const searchEl = document.getElementById('sidebarDocSearch');
    const query = searchEl ? String(searchEl.value || '').trim().toLowerCase() : '';
    const letterTypes = ['formal_letter', 'office_memo', 'note_sheet', 'leave_application'];

    let visibleCount = 0;
    const items = list.querySelectorAll('.doc-sidebar-item');
    items.forEach(item => {
        const docType = String(item.getAttribute('data-doc-type') || '');
        const titleEl = item.querySelector('.doc-item-title');
        const metaEl = item.querySelector('.doc-item-meta');
        const haystack = ((titleEl ? titleEl.textContent : '') + ' ' + (metaEl ? metaEl.textContent : '') + ' ' + docType).toLowerCase();

        let typeOk = true;
        if (_sidebarDocTypeFilter === 'weekly_report') {
            typeOk = (docType === 'weekly_report');
        } else if (_sidebarDocTypeFilter === 'letters') {
            typeOk = letterTypes.indexOf(docType) !== -1;
        } else if (_sidebarDocTypeFilter === 'other') {
            typeOk = (docType !== 'weekly_report' && letterTypes.indexOf(docType) === -1);
        }

        const queryOk = !query || haystack.indexOf(query) !== -1;
        const show = typeOk && queryOk;
        item.style.display = show ? '' : 'none';
        if (show) visibleCount += 1;
    });

    const badge = document.getElementById('docCountBadge');
    if (badge) {
        badge.textContent = (query || _sidebarDocTypeFilter !== 'all')
            ? `${visibleCount}/${items.length}`
            : String(items.length);
    }
}

window.setSidebarDocTypeFilter = setSidebarDocTypeFilter;
window.filterSidebarDocuments = filterSidebarDocuments;


/* ==========================================================================
   Document Security Lock & AES-256 Passcode Protection
   ========================================================================== */

function updateStudioLockState(isLocked, encryptExport) {
    currentDocIsLocked = isLocked;
    currentDocEncryptExport = encryptExport;
    const btn = document.getElementById('btnStudioLock');
    const text = document.getElementById('btnStudioLockText');
    const pdfBadge = document.getElementById('pdfEncBadge');
    const pdfBtn = document.getElementById('btnDownloadPdf');

    if (btn && text) {
        if (isLocked) {
            btn.classList.add('is-locked');
            text.textContent = encryptExport ? 'Locked (AES-256) 🔒' : 'PIN Locked 🔒';
            btn.setAttribute('title', 'Document is secured with an Officer PIN. Click to manage.');
        } else {
            btn.classList.remove('is-locked');
            text.textContent = 'Passcode Lock';
            btn.setAttribute('title', 'Set an Officer PIN & AES-256 PDF/DOCX encryption.');
        }
    }

    if (pdfBadge) {
        if (isLocked && encryptExport) {
            pdfBadge.textContent = 'Locked 🔒';
            pdfBadge.classList.add('is-locked');
        } else {
            pdfBadge.textContent = 'A4';
            pdfBadge.classList.remove('is-locked');
        }
    }

    if (pdfBtn) {
        if (isLocked && encryptExport) {
            pdfBtn.classList.add('is-locked');
        } else {
            pdfBtn.classList.remove('is-locked');
        }
    }
}

async function openDocumentSecurityModal() {
    const modal = document.getElementById('docSecurityModal');
    if (!modal) return;

    const activeBanner = document.getElementById('secLockActiveBanner');
    const removeBtn = document.getElementById('btnSecRemoveLock');
    const applyBtnText = document.querySelector('#btnSecApplyLock span');
    const hintInput = document.getElementById('secLockHint');
    const pinInput = document.getElementById('secLockPin');
    const checkEnc = document.getElementById('secCheckEncryptExport');
    const checkArch = document.getElementById('secCheckLockArchive');

    // If already generated, fetch status from server
    if (currentGeneratedDocId) {
        try {
            const resp = await fetch(`/api/documents/${currentGeneratedDocId}/detail/`);
            if (resp.ok) {
                const data = await resp.json();
                const isLocked = Boolean(data.document && data.document.is_locked);
                const hint = (data.document && data.document.lock_hint) || '';
                const encExport = Boolean(data.document && data.document.encrypt_export);

                if (isLocked) {
                    currentDocIsLocked = true;
                    currentDocLockHint = hint;
                    currentDocEncryptExport = encExport;
                }
            }
        } catch (err) {
            console.warn('Could not inspect document lock status:', err);
        }
    }

    if (currentDocIsLocked) {
        if (activeBanner) activeBanner.style.display = 'flex';
        if (removeBtn) removeBtn.style.display = 'block';
        if (applyBtnText) applyBtnText.textContent = 'Update Security Lock 🔒';
        if (hintInput) hintInput.value = currentDocLockHint || '';
        if (checkEnc) checkEnc.checked = currentDocEncryptExport;
    } else {
        if (activeBanner) activeBanner.style.display = 'none';
        if (removeBtn) removeBtn.style.display = 'none';
        if (applyBtnText) applyBtnText.textContent = 'Apply Security Lock 🔒';
        if (hintInput) hintInput.value = '';
        if (checkEnc) checkEnc.checked = true;
        if (checkArch) checkArch.checked = true;
    }

    if (pinInput) pinInput.value = activeSessionPasscode || '';

    const feedback = document.getElementById('secLockFeedback');
    if (feedback) feedback.style.display = 'none';

    modal.style.display = 'flex';
    if (pinInput) pinInput.focus();
}

function closeDocumentSecurityModal() {
    const modal = document.getElementById('docSecurityModal');
    if (modal) modal.style.display = 'none';
}

function togglePasscodeVisibility(inputId) {
    const el = document.getElementById(inputId);
    if (!el) return;
    el.type = el.type === 'password' ? 'text' : 'password';
}

async function handleApplyDocumentLock() {
    const pinInput = document.getElementById('secLockPin');
    const hintInput = document.getElementById('secLockHint');
    const checkEnc = document.getElementById('secCheckEncryptExport');

    const pin = pinInput ? pinInput.value.trim() : '';
    const hint = hintInput ? hintInput.value.trim() : '';
    const encryptExport = checkEnc ? checkEnc.checked : true;

    if (pin.length < 4) {
        showToast('Security PIN / Passcode must be at least 4 characters long.', 'error');
        if (pinInput) pinInput.focus();
        return;
    }

    activeSessionPasscode = pin;
    currentDocIsLocked = true;
    currentDocLockHint = hint;
    currentDocEncryptExport = encryptExport;
    updateStudioLockState(true, encryptExport);

    if (currentGeneratedDocId) {
        try {
            const resp = await fetch(`/api/documents/${currentGeneratedDocId}/lock/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken()
                },
                body: JSON.stringify({
                    action: 'lock',
                    pin: pin,
                    hint: hint,
                    encrypt_export: encryptExport
                })
            });

            const data = await resp.json();
            if (resp.ok && data.status === 'ok') {
                const sidebarItem = document.querySelector(`.doc-sidebar-item[data-doc-id="${currentGeneratedDocId}"]`) || document.querySelector(`.doc-sidebar-item[href*="${currentGeneratedDocId}"]`);
                if (sidebarItem) {
                    sidebarItem.classList.add('is-locked');
                    sidebarItem.setAttribute('data-locked', 'true');
                    const lockTitleEl = sidebarItem.querySelector('.doc-item-title');
                    sidebarItem.title = `🔒 Locked Document: ${(lockTitleEl && lockTitleEl.textContent.trim()) || 'document'}`;
                    sidebarItem.onclick = (e) => handleDocItemClick(e, currentGeneratedDocId, true);
                    const titleEl = sidebarItem.querySelector('.doc-item-title');
                    if (titleEl && !titleEl.innerHTML.includes('sidebar-lock-badge')) {
                        titleEl.innerHTML += ' <span class="sidebar-lock-badge">🔒</span>';
                    }
                    const iconSvg = sidebarItem.querySelector('.doc-item-icon');
                    if (iconSvg) {
                        iconSvg.innerHTML = `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" class="text-maroon">
                            <rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>
                            <path d="M7 11V7a5 5 0 0 1 10 0v4"></path>
                        </svg>`;
                    }
                }
            }
        } catch (err) {
            console.warn('Error saving lock to server:', err);
        }
    }

    closeDocumentSecurityModal();
}

async function handleRemoveDocumentLock() {
    if (!currentGeneratedDocId) {
        activeSessionPasscode = '';
        currentDocIsLocked = false;
        currentDocLockHint = '';
        currentDocEncryptExport = false;
        updateStudioLockState(false, false);
        closeDocumentSecurityModal();
        return;
    }

    const pinInput = document.getElementById('secLockPin');
    const pin = (pinInput && pinInput.value.trim()) ? pinInput.value.trim() : (activeSessionPasscode || '');

    try {
        const resp = await fetch(`/api/documents/${currentGeneratedDocId}/lock/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                action: 'unlock',
                pin: pin
            })
        });

        const data = await resp.json();
        if (resp.ok && data.status === 'ok') {
            activeSessionPasscode = '';
            currentDocIsLocked = false;
            currentDocLockHint = '';
            currentDocEncryptExport = false;
            updateStudioLockState(false, false);

            const sidebarItem = document.querySelector(`.doc-sidebar-item[data-doc-id="${currentGeneratedDocId}"]`) || document.querySelector(`.doc-sidebar-item[href*="${currentGeneratedDocId}"]`);
            if (sidebarItem) {
                sidebarItem.classList.remove('is-locked');
                sidebarItem.setAttribute('data-locked', 'false');
                const unlockTitleEl = sidebarItem.querySelector('.doc-item-title');
                sidebarItem.title = `Click to preview ${(unlockTitleEl && unlockTitleEl.textContent.trim()) || 'document'}`;
                sidebarItem.onclick = (e) => handleDocItemClick(e, currentGeneratedDocId, false);
                const badge = sidebarItem.querySelector('.sidebar-lock-badge');
                if (badge) badge.remove();
                const iconSvg = sidebarItem.querySelector('.doc-item-icon');
                if (iconSvg) {
                    iconSvg.innerHTML = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                        <polyline points="14 2 14 8 20 8"></polyline>
                        <line x1="16" y1="13" x2="8" y2="13"></line>
                        <line x1="16" y1="17" x2="8" y2="17"></line>
                    </svg>`;
                }
            }

            closeDocumentSecurityModal();
            showToast('Security lock removed. Document is now unlocked.', 'success');
        } else {
            showToast('Unlock error: ' + (data.error || 'Incorrect security PIN.'), 'error');
        }
    } catch (err) {
        showToast('Communication error: ' + err.message, 'error');
    }
}

/* ==========================================================================
   Document Archive Access & PIN Verification
   ========================================================================== */

async function handleArchiveDocumentClick(event, docId, isLocked) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    pendingUnlockDocId = docId;

    try {
        const resp = await fetch(`/api/documents/${docId}/detail/`);
        const data = await resp.json();

        if (resp.ok) {
            if (data.status === 'locked') {
                // Show PIN prompt modal
                const modal = document.getElementById('docPinUnlockModal');
                const titleEl = document.getElementById('unlockDocTitle');
                const hintWrap = document.getElementById('unlockDocHintWrap');
                const hintText = document.getElementById('unlockDocHintText');
                const pinInput = document.getElementById('unlockDocPin');
                const errEl = document.getElementById('unlockErrorMessage');

                if (titleEl) titleEl.textContent = data.title;
                if (data.lock_hint) {
                    if (hintWrap) hintWrap.style.display = 'block';
                    if (hintText) hintText.textContent = data.lock_hint;
                } else {
                    if (hintWrap) hintWrap.style.display = 'none';
                }

                if (pinInput) pinInput.value = '';
                if (errEl) errEl.style.display = 'none';

                if (modal) modal.style.display = 'flex';
                if (pinInput) pinInput.focus();
            } else if (data.status === 'ok' && data.document) {
                // Already unlocked in this session: load directly into Studio
                loadDocumentIntoStudio(data.document);
            }
        }
    } catch (err) {
        console.warn('Error fetching locked document detail:', err);
    }
}

function closePinUnlockModal() {
    const modal = document.getElementById('docPinUnlockModal');
    if (modal) modal.style.display = 'none';
}

async function handleVerifyPinSubmit(targetAction) {
    if (!pendingUnlockDocId) return;

    const pinInput = document.getElementById('unlockDocPin');
    const errEl = document.getElementById('unlockErrorMessage');
    const pin = pinInput ? pinInput.value.trim() : '';

    if (!pin) {
        if (errEl) {
            errEl.textContent = 'Please enter your Security PIN.';
            errEl.style.display = 'block';
        }
        return;
    }

    try {
        const resp = await fetch(`/api/documents/${pendingUnlockDocId}/verify-pin/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({ pin: pin })
        });

        const data = await resp.json();
        if (resp.ok && data.status === 'ok') {
            activeSessionPasscode = pin;
            closePinUnlockModal();

            if (targetAction === 'download_pdf') {
                const pdfUrl = data.document.pdf_download_url || `/api/documents/${data.document.document_id}/pdf/?pin=${encodeURIComponent(pin)}&decrypted=1`;
                window.location.href = pdfUrl;
            } else if (targetAction === 'download') {
                const docxUrl = data.document.download_url || `/api/documents/${data.document.document_id}/download/?pin=${encodeURIComponent(pin)}&decrypted=1`;
                window.location.href = docxUrl;
            } else {
                loadDocumentIntoStudio(data.document);
            }
        } else {
            if (errEl) {
                errEl.textContent = data.error || 'Incorrect Security PIN. Unauthorized access denied.';
                errEl.style.display = 'block';
            }
        }
    } catch (err) {
        if (errEl) {
            errEl.textContent = 'Communication error: ' + err.message;
            errEl.style.display = 'block';
        }
    }
}

function loadDocumentIntoStudio(doc) {
    currentGeneratedDocId = doc.document_id || doc.id;
    currentGeneratedDocTitle = doc.title || '';
    currentGeneratedDocContent = doc.generated_content || '';
    currentSuggestedPdfFilename = doc.suggested_pdf_filename || '';
    currentDocIsLocked = Boolean(doc.is_locked);
    currentDocEncryptExport = Boolean(doc.encrypt_export);
    currentDocLockHint = doc.lock_hint || '';
    const previous = document.getElementById('openPreviousVersion');
    const restore = document.getElementById('restorePreviousVersion');
    previous.hidden = restore.hidden = !doc.previous_version_id;
    previous.onclick = event => handleArchiveDocumentClick(event, doc.previous_version_id, false);
    restore.onclick = async () => {
        const confirmed = await showConfirmModal(
            'Save the previous content as a new version of this draft?',
            { title: 'Restore Previous Version', okLabel: 'Restore Version' }
        );
        if (confirmed) {
            handleDocumentRegenerate(true);
        }
    };

    if (!doc.is_locked) {
        activeSessionPasscode = '';
    }

    switchModalDocType(doc.doc_type, true); // preserve current generated doc context!

    // Pre-populate input fields
    if (doc.fields) {
        for (const [key, val] of Object.entries(doc.fields)) {
            const el = document.getElementById(`doc_field_${key}`);
            if (el && val) el.value = val;
        }
        const refInput = document.getElementById('formRefNo');
        const dateInput = document.getElementById('formDate');
        const dateText = document.getElementById('formDateText');

        if (refInput && doc.fields.reference_number) refInput.value = doc.fields.reference_number;
        if (dateInput && doc.fields.date) {
            dateInput.value = doc.fields.date;
            if (dateText) dateText.textContent = doc.fields.date;
            syncDateToPicker(doc.fields.date);
        }
        if (doc.fields.classification) {
            setClassification(doc.fields.classification);
        }
        if (doc.fields.signature_style) {
            currentPreviewSigStyle = doc.fields.signature_style;
        }
        const presetSelect = document.getElementById('doc_field_letterhead_preset');
        if (presetSelect) {
            let matchedPreset = doc.fields.letterhead_preset || '';
            if (!matchedPreset && doc.fields.organization) {
                const orgUpper = String(doc.fields.organization).trim().toUpperCase();
                for (const [key, preset] of Object.entries(LETTERHEAD_PRESETS)) {
                    if (preset.org.toUpperCase() === orgUpper) {
                        matchedPreset = key;
                        break;
                    }
                }
                if (!matchedPreset) matchedPreset = 'custom';
            }
            presetSelect.value = matchedPreset || 'hq_cme';
        }
    }

    // Render live paper preview with actual content
    const container = document.getElementById('docPreviewContainer');
    if (container) {
        container.innerHTML = renderDocumentPaperPreview(doc, doc.fields);
        attachPaperEditListeners();
    }

    const saveStatus = document.getElementById('paperSaveStatus');
    if (saveStatus) {
        saveStatus.textContent = 'Word doc synced';
        saveStatus.classList.remove('dirty');
    }

    const sizeBadge = document.getElementById('downloadFileSizeBadge');
    if (sizeBadge && doc.file_size) sizeBadge.textContent = doc.file_size;

    updateStudioLockState(doc.is_locked, doc.encrypt_export);
    updateFinalizeButtonState(doc.is_final !== undefined ? Boolean(doc.is_final) : true);
    updateRegenerateButtonLabel();

    // Open studio modal
    const overlay = document.getElementById('documentModalOverlay');
    if (overlay) overlay.classList.add('active');
    setTimeout(resetStudioScroll, 50);
}


window.openDocumentSecurityModal = openDocumentSecurityModal;
window.closeDocumentSecurityModal = closeDocumentSecurityModal;
window.togglePasscodeVisibility = togglePasscodeVisibility;
window.handleApplyDocumentLock = handleApplyDocumentLock;
window.handleRemoveDocumentLock = handleRemoveDocumentLock;
window.handleArchiveDocumentClick = handleArchiveDocumentClick;
window.handleHistoryDocumentClick = handleArchiveDocumentClick;

// Delegate document link clicks anywhere in the chat to open studio preview window
document.addEventListener('click', (e) => {
    const link = e.target.closest('a[href*="/api/documents/"]');
    if (link && !link.classList.contains('doc-sidebar-item')) {
        const match = link.href.match(/\/api\/documents\/([0-9a-fA-F-]+)\//);
        if (match && match[1]) {
            e.preventDefault();
            handleArchiveDocumentClick(e, match[1], false);
        }
    }
});
window.closePinUnlockModal = closePinUnlockModal;
window.handleVerifyPinSubmit = handleVerifyPinSubmit;
window.loadDocumentIntoStudio = loadDocumentIntoStudio;
window.handleDocumentPdfDownload = handleDocumentPdfDownload;

/* ==========================================================================
   Officer Profile & Digital Signature Management
   ========================================================================== */

function openProfileSettingsModal(e) {
    if (e && typeof e.stopPropagation === 'function') e.stopPropagation();
    const modal = document.getElementById('profileSettingsModal');
    if (!modal) return;

    const fnInput = document.getElementById('profFirstName');
    const lnInput = document.getElementById('profLastName');
    const rankInput = document.getElementById('profRank');
    const appInput = document.getElementById('profAppointment');
    const authInput = document.getElementById('profAuthority');
    const deptInput = document.getElementById('profDepartment');
    const lhInput = document.getElementById('profLetterhead');
    const unitInput = document.getElementById('profUnitCode');
    const weeklyToInput = document.getElementById('profWeeklyTo');
    const teleInput = document.getElementById('profTele');
    const empInput = document.getElementById('profEmployeeId');
    const msgEl = document.getElementById('profSaveMessage');

    if (fnInput) fnInput.value = window.USER_FIRST_NAME || '';
    if (lnInput) lnInput.value = window.USER_LAST_NAME || '';
    if (rankInput) rankInput.value = window.USER_RANK || '';
    if (appInput) appInput.value = window.USER_APPOINTMENT || '';
    if (authInput) authInput.value = window.USER_AUTHORITY || '';
    if (deptInput) deptInput.value = window.USER_DEPT || 'Combat Engineering Wing';
    if (lhInput) lhInput.value = window.USER_LETTERHEAD || '';
    if (unitInput) unitInput.value = window.USER_UNIT_CODE || '';
    if (weeklyToInput) weeklyToInput.value = window.USER_WEEKLY_TO || '';
    if (teleInput) teleInput.value = window.USER_TELE || '';
    if (empInput) empInput.value = window.USER_EMP_ID || '';
    if (msgEl) msgEl.style.display = 'none';

    const sigStyle = window.USER_SIG_STYLE || 'military';
    const radios = document.querySelectorAll('input[name="profSigStyle"]');
    radios.forEach(r => {
        r.checked = (r.value === sigStyle);
    });

    modal.style.display = 'flex';
}

function closeProfileSettingsModal() {
    const modal = document.getElementById('profileSettingsModal');
    if (modal) modal.style.display = 'none';
}

async function handleSaveProfileSettings() {
    const fnInput = document.getElementById('profFirstName');
    const lnInput = document.getElementById('profLastName');
    const rankInput = document.getElementById('profRank');
    const appInput = document.getElementById('profAppointment');
    const authInput = document.getElementById('profAuthority');
    const deptInput = document.getElementById('profDepartment');
    const lhInput = document.getElementById('profLetterhead');
    const unitInput = document.getElementById('profUnitCode');
    const weeklyToInput = document.getElementById('profWeeklyTo');
    const teleInput = document.getElementById('profTele');
    const empInput = document.getElementById('profEmployeeId');
    const sigRadio = document.querySelector('input[name="profSigStyle"]:checked');
    const msgEl = document.getElementById('profSaveMessage');
    const btnSave = document.getElementById('btnSaveProfile');

    const payload = {
        first_name: fnInput ? fnInput.value.trim() : '',
        last_name: lnInput ? lnInput.value.trim() : '',
        rank: rankInput ? rankInput.value.trim() : '',
        appointment: appInput ? appInput.value.trim() : '',
        authority: authInput ? authInput.value.trim() : '',
        department: deptInput ? deptInput.value.trim() : 'Combat Engineering Wing',
        default_letterhead: lhInput ? lhInput.value.trim() : '',
        default_unit_code: unitInput ? unitInput.value.trim() : '',
        default_weekly_to: weeklyToInput ? weeklyToInput.value.trim() : '',
        default_tele: teleInput ? teleInput.value.trim() : '',
        employee_id: empInput ? empInput.value.trim() : '',
        signature_style: sigRadio ? sigRadio.value : 'military'
    };

    if (btnSave) btnSave.disabled = true;

    try {
        const resp = await fetch('/api/profile/update/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify(payload)
        });

        const data = await resp.json();
        if (resp.ok && data.status === 'ok') {
            const prof = data.profile;
            window.USER_NAME = prof.display_name;
            window.USER_FIRST_NAME = prof.first_name;
            window.USER_LAST_NAME = prof.last_name;
            window.USER_RANK = prof.rank;
            window.USER_APPOINTMENT = prof.appointment;
            window.USER_AUTHORITY = prof.authority;
            window.USER_DEPT = prof.department;
            window.USER_LETTERHEAD = prof.default_letterhead || '';
            window.USER_UNIT_CODE = prof.default_unit_code || '';
            window.USER_WEEKLY_TO = prof.default_weekly_to || '';
            window.USER_TELE = prof.default_tele || '';
            window.USER_EMP_ID = prof.employee_id;
            window.USER_SIG_STYLE = prof.signature_style;
            currentPreviewSigStyle = prof.signature_style || 'military';

            // Update sidebar footer
            const sName = document.getElementById('sidebarUserName');
            const sSub = document.getElementById('sidebarUserSub');
            const sAvatar = document.getElementById('sidebarUserAvatar');
            if (sName) sName.textContent = prof.display_name;
            if (sSub) {
                const parts = [];
                if (prof.rank) parts.push(prof.rank);
                if (prof.department) parts.push(prof.department);
                sSub.textContent = parts.join(' • ') || `ID: ${prof.employee_id || 'User'}`;
            }
            if (sAvatar && prof.display_name) {
                sAvatar.textContent = prof.display_name.charAt(0).toUpperCase();
            }

            // Sync studio left-pane signatory inputs if present
            const inName = document.getElementById('doc_field_from_name');
            const inRank = document.getElementById('doc_field_from_rank');
            const inApp = document.getElementById('doc_field_from_appointment');
            const inAuth = document.getElementById('doc_field_from_authority');
            const inDept = document.getElementById('doc_field_from_department');
            if (inName && !inName.value) inName.value = prof.display_name;
            if (inRank && !inRank.value) inRank.value = prof.rank;
            if (inApp && !inApp.value) inApp.value = prof.appointment;
            if (inAuth && !inAuth.value) inAuth.value = prof.authority;
            if (inDept && !inDept.value) inDept.value = prof.department;

            if (msgEl) {
                msgEl.textContent = 'Officer credentials updated successfully!';
                msgEl.style.color = '#15803d';
                msgEl.style.background = '#dcfce7';
                msgEl.style.display = 'block';
            }

            setTimeout(() => {
                closeProfileSettingsModal();
            }, 600);
        } else {
            if (msgEl) {
                msgEl.textContent = data.error || 'Failed to update profile';
                msgEl.style.color = '#b91c1c';
                msgEl.style.background = '#fee2e2';
                msgEl.style.display = 'block';
            }
        }
    } catch (err) {
        if (msgEl) {
            msgEl.textContent = 'Communication error: ' + err.message;
            msgEl.style.color = '#b91c1c';
            msgEl.style.background = '#fee2e2';
            msgEl.style.display = 'block';
        }
    } finally {
        if (btnSave) btnSave.disabled = false;
    }
}

/* In-Studio Quick Signature Editor */

function openSignatureQuickModal(e) {
    if (e && typeof e.stopPropagation === 'function') e.stopPropagation();
    const modal = document.getElementById('signatureQuickModal');
    if (!modal) return;

    const nameEl = document.getElementById('docPaperSignName');
    const rankEl = document.getElementById('docPaperSignRank');
    const appEl = document.getElementById('docPaperSignAppointment');
    const authEl = document.getElementById('docPaperSignAuthority');

    const qName = document.getElementById('quickSignName');
    const qRank = document.getElementById('quickSignRank');
    const qApp = document.getElementById('quickSignApp');
    const qAuth = document.getElementById('quickSignAuth');

    if (qName) qName.value = nameEl ? nameEl.textContent.replace(/[()]/g, '').trim() : (window.USER_NAME || '');
    if (qRank) qRank.value = rankEl ? rankEl.textContent.trim() : (window.USER_RANK || '');
    if (qApp) qApp.value = appEl ? appEl.textContent.trim() : (window.USER_APPOINTMENT || '');
    if (qAuth) qAuth.value = authEl ? authEl.textContent.trim() : (window.USER_AUTHORITY || '');

    const radios = document.querySelectorAll('input[name="quickSigStyle"]');
    radios.forEach(r => {
        r.checked = (r.value === currentPreviewSigStyle);
    });

    modal.style.display = 'flex';
}

function closeSignatureQuickModal() {
    const modal = document.getElementById('signatureQuickModal');
    if (modal) modal.style.display = 'none';
}

function handleSaveQuickSignature() {
    const qName = document.getElementById('quickSignName');
    const qRank = document.getElementById('quickSignRank');
    const qApp = document.getElementById('quickSignApp');
    const qAuth = document.getElementById('quickSignAuth');
    const qStyle = document.querySelector('input[name="quickSigStyle"]:checked');

    const nameVal = qName ? qName.value.trim() : '';
    const rankVal = qRank ? qRank.value.trim() : '';
    const appVal = qApp ? qApp.value.trim() : '';
    const authVal = qAuth ? qAuth.value.trim() : '';
    if (qStyle) currentPreviewSigStyle = qStyle.value;

    // Update left-pane form fields
    const inName = document.getElementById('doc_field_from_name');
    const inRank = document.getElementById('doc_field_from_rank');
    const inApp = document.getElementById('doc_field_from_appointment');
    const inAuth = document.getElementById('doc_field_from_authority');
    if (inName) inName.value = nameVal;
    if (inRank) inRank.value = rankVal;
    if (inApp) inApp.value = appVal;
    if (inAuth) inAuth.value = authVal;

    // Re-render paper preview with updated fields and style
    const fields = extractPaperAllFields();
    fields.from_name = nameVal;
    fields.from_rank = rankVal;
    fields.from_appointment = appVal;
    fields.from_authority = authVal;
    fields.signature_style = currentPreviewSigStyle;

    const container = document.getElementById('docPreviewContainer');
    if (container) {
        const dummyDoc = {
            doc_type: currentDocType,
            generated_content: extractPaperBodyText()
        };
        container.innerHTML = renderDocumentPaperPreview(dummyDoc, fields);
        attachPaperEditListeners();
    }

    closeSignatureQuickModal();
    saveDocumentContentChanges();
}

function togglePreviewSigStyle() {
    currentPreviewSigStyle = (currentPreviewSigStyle === 'eoffice') ? 'military' : 'eoffice';
    const fields = extractPaperAllFields();
    fields.signature_style = currentPreviewSigStyle;

    const container = document.getElementById('docPreviewContainer');
    if (container) {
        const dummyDoc = {
            doc_type: currentDocType,
            generated_content: extractPaperBodyText()
        };
        container.innerHTML = renderDocumentPaperPreview(dummyDoc, fields);
        attachPaperEditListeners();
    }
    saveDocumentContentChanges();
}

window.openProfileSettingsModal = openProfileSettingsModal;
window.closeProfileSettingsModal = closeProfileSettingsModal;
window.handleSaveProfileSettings = handleSaveProfileSettings;
window.openSignatureQuickModal = openSignatureQuickModal;
window.closeSignatureQuickModal = closeSignatureQuickModal;
window.handleSaveQuickSignature = handleSaveQuickSignature;
window.togglePreviewSigStyle = togglePreviewSigStyle;


// ==============================================================================
// V3.8 Enhancements: Toast, Signature Asset Bank, PDF Preview, Finalize & Shortcuts
// ==============================================================================

function showToast(message, type = 'success') {
    const existing = document.getElementById('sarvatraToast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.id = 'sarvatraToast';
    toast.className = `toast-${type}`;

    let icon = '✓';
    if (type === 'error') icon = '⚠';
    else if (type === 'info') icon = 'ℹ';

    toast.innerHTML = `<span style="font-weight:700;">${icon}</span> <span>${escapeHtml(message)}</span>`;
    document.body.appendChild(toast);

    setTimeout(() => {
        if (toast && toast.parentNode) {
            toast.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
            toast.style.opacity = '0';
            toast.style.transform = 'translateY(8px)';
            setTimeout(() => toast.remove(), 320);
        }
    }, 2800);
}

let userSignatureAssets = [];
let activeSignatureAssetId = '';

async function loadSignatureAssets() {
    try {
        const resp = await fetch('/api/signatures/');
        if (!resp.ok) return;
        const data = await resp.json();
        userSignatureAssets = data.signatures || [];
        renderSignatureAssetsList(userSignatureAssets);
        populateSignatureAssetDropdown(userSignatureAssets);
    } catch (err) {
        console.warn('Could not fetch signature assets:', err);
    }
}

function renderSignatureAssetsList(sigs) {
    const listEl = document.getElementById('sigAssetList');
    if (!listEl) return;

    if (!sigs.length) {
        listEl.innerHTML = '<div style="font-size: 0.74rem; color: #64748b; padding: 6px 0;">No signature images uploaded yet. Upload a PNG file below.</div>';
        return;
    }

    listEl.innerHTML = sigs.map(s => `
        <div class="sig-asset-card ${s.is_default ? 'sig-asset-default' : ''}" data-id="${s.id}">
            <img src="${s.url}" alt="${escapeHtml(s.label)}" class="sig-asset-img" />
            <div class="sig-asset-label" title="${escapeHtml(s.label)}">${escapeHtml(s.label)}</div>
            <div class="sig-asset-actions">
                ${!s.is_default ? `<button type="button" class="btn-sig-action" onclick="setDefaultSig('${s.id}')" title="Set as default">Default</button>` : '<span style="font-size:0.68rem; color:#22c55e; font-weight:700;">✓ Default</span>'}
                <button type="button" class="btn-sig-action btn-sig-delete" onclick="deleteSig('${s.id}')" title="Delete">Del</button>
            </div>
        </div>
    `).join('');
}

function populateSignatureAssetDropdown(sigs) {
    const sel = document.getElementById('doc_field_signature_asset');
    if (!sel) return;

    const currentVal = sel.value;
    let opts = `
        <option value="">Default Signature (From Profile)</option>
        <option value="none">No Signature (Leave Blank for Physical Signing)</option>
    `;

    sigs.forEach(s => {
        opts += `<option value="${s.id}">${escapeHtml(s.label)}${s.is_default ? ' (Default)' : ''}</option>`;
    });

    sel.innerHTML = opts;
    if (activeSignatureAssetId) {
        sel.value = activeSignatureAssetId;
    } else if (currentVal) {
        sel.value = currentVal;
    }
}

async function handleSignatureFileUpload(event) {
    const file = event.target.files && event.target.files[0];
    if (!file) return;

    const labelInput = document.getElementById('sigAssetLabelInput');
    const label = (labelInput && labelInput.value.trim()) ? labelInput.value.trim() : 'Official Signature';

    const fd = new FormData();
    fd.append('signature_image', file);
    fd.append('label', label);

    try {
        const resp = await fetch('/api/signatures/upload/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCsrfToken()
            },
            body: fd
        });
        const data = await resp.json();
        if (resp.ok && data.status === 'ok') {
            showToast('Signature image uploaded successfully', 'success');
            if (labelInput) labelInput.value = '';
            event.target.value = '';
            loadSignatureAssets();
        } else {
            showToast(data.error || 'Signature upload failed', 'error');
        }
    } catch (e) {
        showToast('Signature upload error', 'error');
    }
}

async function setDefaultSig(id) {
    try {
        const resp = await fetch(`/api/signatures/${id}/set-default/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCsrfToken()
            }
        });
        const data = await resp.json();
        if (resp.ok && data.status === 'ok') {
            showToast('Default signature updated', 'success');
            loadSignatureAssets();
        }
    } catch (e) {
        showToast('Failed to set default signature', 'error');
    }
}

async function deleteSig(id) {
    const confirmed = await showConfirmModal(
        'Are you sure you want to remove this signature file?',
        { title: 'Remove Signature Asset', okLabel: 'Remove', danger: true }
    );
    if (!confirmed) return;
    try {
        const resp = await fetch(`/api/signatures/${id}/delete/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCsrfToken()
            }
        });
        const data = await resp.json();
        if (resp.ok && data.status === 'ok') {
            showToast('Signature removed', 'info');
            loadSignatureAssets();
        }
    } catch (e) {
        showToast('Failed to delete signature', 'error');
    }
}

function onSignatureAssetChanged(val) {
    activeSignatureAssetId = val;
    const fields = extractPaperAllFields();
    if (val === 'none') {
        fields._signature_asset_id = 'none';
        fields._no_signature = true;
    } else {
        fields._signature_asset_id = val;
        fields._no_signature = false;
    }

    const container = document.getElementById('docPreviewContainer');
    if (container) {
        const dummyDoc = {
            doc_type: currentDocType,
            generated_content: extractPaperBodyText()
        };
        container.innerHTML = renderDocumentPaperPreview(dummyDoc, fields);
        attachPaperEditListeners();
    }
    saveDocumentContentChanges();
}

// Document Finalize Toggle (DRAFT watermark remover)
async function handleToggleFinalDoc() {
    if (!currentGeneratedDocId) {
        showToast('Generate a document first', 'info');
        return;
    }

    try {
        const resp = await fetch(`/api/documents/${currentGeneratedDocId}/toggle-final/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({})
        });
        const data = await resp.json();
        if (resp.ok && data.status === 'ok') {
            updateFinalizeButtonState(data.is_final);
            showToast(data.message, 'success');
        } else {
            showToast(data.error || 'Could not toggle document status', 'error');
        }
    } catch (e) {
        showToast('Error toggling document status', 'error');
    }
}

function updateFinalizeButtonState(isFinal) {
    const btn = document.getElementById('btnStudioFinal');
    const txt = document.getElementById('btnStudioFinalText');
    const icon = document.getElementById('btnStudioFinalIcon');
    if (!btn) return;

    if (isFinal) {
        btn.classList.add('is-finalized');
        if (txt) txt.textContent = 'Finalized';
        if (icon) icon.textContent = '✓';
        btn.title = 'Document is marked FINAL (No DRAFT watermark). Click to revert to Draft.';
    } else {
        btn.classList.remove('is-finalized');
        if (txt) txt.textContent = 'Mark as Final';
        if (icon) icon.textContent = '📝';
        btn.title = 'Click to finalize document and remove DRAFT watermark on PDF.';
    }
}

// Military PDF Preview Modal
function openPdfPreview(pdfUrl, title = 'Military Document Preview') {
    const modal = document.getElementById('pdfPreviewModal');
    const frame = document.getElementById('pdfPreviewFrame');
    const titleEl = document.getElementById('pdfPreviewTitle');
    if (!modal || !frame) return;

    if (titleEl) titleEl.textContent = title;
    const separator = pdfUrl.includes('?') ? '&' : '?';
    frame.src = `${pdfUrl}${separator}preview=1`;
    modal.style.display = 'flex';
}

function closePdfPreview(e) {
    if (e && e.target && e.target.id !== 'pdfPreviewModal' && !e.target.classList.contains('sec-modal-close')) {
        return;
    }
    const modal = document.getElementById('pdfPreviewModal');
    const frame = document.getElementById('pdfPreviewFrame');
    if (modal) modal.style.display = 'none';
    if (frame) frame.src = '';
}

function openActivePdfPreview() {
    if (!currentGeneratedDocId) {
        showToast('Please formulate or generate a document first', 'info');
        return;
    }
    const titleEl = document.getElementById('docPaperSubjectText') || document.getElementById('docPaperSubj');
    const docTitle = titleEl ? titleEl.textContent.trim() : 'Official Document';
    openPdfPreview(`/api/documents/${currentGeneratedDocId}/pdf/`, docTitle);
}

function printPdfFrame() {
    const frame = document.getElementById('pdfPreviewFrame');
    if (!frame || !frame.src) return;
    try {
        if (frame.contentWindow) {
            frame.contentWindow.focus();
            frame.contentWindow.print();
            return;
        }
    } catch (_) {}
    window.open(frame.src, '_blank');
}

function openPdfInNewTab() {
    const frame = document.getElementById('pdfPreviewFrame');
    if (frame && frame.src) {
        window.open(frame.src, '_blank');
    }
}
window.openPdfInNewTab = openPdfInNewTab;

function _triggerPdfPrint(pdfUrl) {
    const printWin = window.open(pdfUrl, '_blank');
    if (printWin) {
        printWin.focus();
        try {
            printWin.addEventListener('load', () => {
                try { printWin.print(); } catch (_) {}
            }, { once: true });
        } catch (_) {}
    } else {
        openPdfPreview(pdfUrl);
    }
}

async function handleStudioPrint() {
    if (!currentGeneratedDocId) {
        await submitGenerateDocument();
        if (!currentGeneratedDocId) {
            return;
        }
    }

    if (isDocumentDirty) {
        await saveDocumentContentChanges();
    }

    let pdfUrl = `/api/documents/${currentGeneratedDocId}/pdf/?preview=1`;
    if (currentDocIsLocked && currentDocEncryptExport && activeSessionPasscode) {
        pdfUrl += `&passcode=${encodeURIComponent(activeSessionPasscode)}`;
    } else {
        pdfUrl += `&decrypted=1`;
    }
    _triggerPdfPrint(pdfUrl);
}
window.handleStudioPrint = handleStudioPrint;

// Global Keyboard Shortcuts
document.addEventListener('keydown', function(e) {
    // 1. Ctrl+Enter or Cmd+Enter -> Send message in chat or confirm in studio
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        const chatInput = document.getElementById('chatTextarea') || document.getElementById('chatInput');
        if (document.activeElement === chatInput) {
            e.preventDefault();
            const sendBtn = document.getElementById('btnSend') || document.getElementById('sendBtn');
            if (sendBtn) sendBtn.click();
            return;
        }
        const studioOverlay = document.getElementById('documentModalOverlay');
        if (studioOverlay && studioOverlay.classList.contains('active')) {
            const studioRegen = document.getElementById('docRegenerateComment');
            if (document.activeElement === studioRegen) {
                e.preventDefault();
                handleDocumentRegenerate();
                return;
            }
            if (document.activeElement && studioOverlay.contains(document.activeElement)) {
                e.preventDefault();
                handleDocumentRegenerate();
                return;
            }
        }
    }

    // 2. Ctrl+D or Cmd+D -> Toggle Document Studio
    if ((e.ctrlKey || e.metaKey) && (e.key === 'd' || e.key === 'D')) {
        // Prevent browser bookmark shortcut
        e.preventDefault();
        const studioOverlay = document.getElementById('documentModalOverlay');
        if (studioOverlay && studioOverlay.classList.contains('active')) {
            closeDocumentModal();
        } else {
            openDocumentPickerModal();
        }
        return;
    }

    // 3. Escape -> Close highest active modal
    if (e.key === 'Escape') {
        const confirmModal = document.getElementById('sarvatraConfirmModal');
        if (confirmModal && confirmModal.style.display === 'flex') {
            resolveConfirmModal(false);
            return;
        }

        const openCombo = document.querySelector('.smart-combo-menu.is-open');
        if (openCombo) {
            closeAllSmartCombos();
            return;
        }

        const saveAsModal = document.getElementById('pdfSaveAsModal');
        if (saveAsModal && saveAsModal.style.display === 'flex') {
            closePdfSaveAsModal();
            return;
        }

        const previewModal = document.getElementById('pdfPreviewModal');
        if (previewModal && previewModal.style.display === 'flex') {
            closePdfPreview();
            return;
        }

        const secModal = document.getElementById('docSecurityModal');
        if (secModal && secModal.style.display === 'flex') {
            closeDocumentSecurityModal();
            return;
        }

        const pinModal = document.getElementById('docPinUnlockModal');
        if (pinModal && pinModal.style.display === 'flex') {
            closePinUnlockModal();
            return;
        }

        const quickModal = document.getElementById('signatureQuickModal');
        if (quickModal && quickModal.style.display === 'flex') {
            closeSignatureQuickModal();
            return;
        }

        const profModal = document.getElementById('profileSettingsModal');
        if (profModal && profModal.style.display === 'flex') {
            closeProfileSettingsModal();
            return;
        }

        const studioOverlay = document.getElementById('documentModalOverlay');
        if (studioOverlay && studioOverlay.classList.contains('active')) {
            closeDocumentModal();
            return;
        }
    }
});

// Hook signature & suggestions loading into profile open
const _origOpenProfModal = openProfileSettingsModal;
openProfileSettingsModal = function(e) {
    _origOpenProfModal(e);
    switchProfileModalTab('credentials');
    loadSignatureAssets();
    loadFieldSuggestions(currentDocType || '');
};


window.showToast = showToast;
window.loadSignatureAssets = loadSignatureAssets;
window.handleSignatureFileUpload = handleSignatureFileUpload;
window.setDefaultSig = setDefaultSig;
window.deleteSig = deleteSig;
window.onSignatureAssetChanged = onSignatureAssetChanged;
window.handleToggleFinalDoc = handleToggleFinalDoc;
window.openPdfPreview = openPdfPreview;
window.closePdfPreview = closePdfPreview;
window.openActivePdfPreview = openActivePdfPreview;
window.printPdfFrame = printPdfFrame;

/* =========================================================================
   SMART PROFILE-ISOLATED FIELD SUGGESTIONS & AUTOCOMPLETE COMBOBOX
   ========================================================================= */

let fieldSuggestionsCache = {};
let suggestionGroupsMeta = [
    { key: 'routing', label: 'Addressees & Routing' },
    { key: 'content', label: 'Content & Subject' },
    { key: 'officer', label: 'Officer & Signatory' },
    { key: 'meetings_leave', label: 'Meetings & Leave' }
];
let suggestionCategoriesMeta = [
    { key: 'recipient', label: 'Recipients (To)', multi: false, group: 'routing' },
    { key: 'cc_distribution', label: 'CC / Distribution / Attendees', multi: true, group: 'routing' },
    { key: 'authority', label: 'Authorities', multi: false, group: 'routing' },
    { key: 'references', label: 'References', multi: false, group: 'routing' },
    { key: 'subject', label: 'Subjects & Titles', multi: false, group: 'content' },
    { key: 'report_category', label: 'Weekly Focus / Categories', multi: false, group: 'content' },
    { key: 'action_required', label: 'Action Required', multi: false, group: 'content' },
    { key: 'enclosures', label: 'Enclosures', multi: false, group: 'content' },
    { key: 'from_name', label: 'Signatory Names', multi: false, group: 'officer' },
    { key: 'from_rank', label: 'Ranks', multi: false, group: 'officer' },
    { key: 'from_appointment', label: 'Appointments / Roles', multi: false, group: 'officer' },
    { key: 'from_authority', label: 'Signing Authorities (For)', multi: false, group: 'officer' },
    { key: 'from_department', label: 'Departments / Wings', multi: false, group: 'officer' },
    { key: 'station', label: 'Stations / Locations', multi: false, group: 'officer' },
    { key: 'venue', label: 'Venues', multi: false, group: 'meetings_leave' },
    { key: 'chairperson', label: 'Chairpersons', multi: false, group: 'meetings_leave' },
    { key: 'leave_type', label: 'Leave Types', multi: false, group: 'meetings_leave' },
    { key: 'station_address', label: 'Leave / Contact Addresses', multi: false, group: 'meetings_leave' },
    { key: 'relieving_officer', label: 'Relieving Officers', multi: false, group: 'meetings_leave' }
];
let _activeSuggGroup = 'routing';
let _activeSuggScope = 'all';
let _carryDocsList = [];
let _carryDocsMap = {};
let suggestionFieldMap = {
    to_name: 'recipient',
    to: 'recipient',
    cc_list: 'cc_distribution',
    cc: 'cc_distribution',
    distribution: 'cc_distribution',
    attendees: 'cc_distribution',
    subject: 'subject',
    title: 'subject',
    meeting_title: 'subject',
    report_category: 'report_category',
    venue: 'venue',
    chairperson: 'chairperson',
    authority: 'authority',
    leave_type: 'leave_type',
    station_address: 'station_address',
    relieving_officer: 'relieving_officer',
    enclosures: 'enclosures',
    action_required: 'action_required',
    references: 'references',
    from_name: 'from_name',
    from_rank: 'from_rank',
    from_appointment: 'from_appointment',
    from_authority: 'from_authority',
    from_department: 'from_department',
    station: 'station'
};
const MULTI_VALUE_COMBO_FIELDS = {
    cc_list: true,
    cc: true,
    distribution: true,
    attendees: true
};
let _comboDocClickBound = false;
let _suggEditingId = null;

function _escapeComboHtml(str) {
    return String(str || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function _getFieldCategory(fieldName) {
    if (!fieldName) return '';
    return suggestionFieldMap[fieldName] || '';
}

function _isMultiValueField(fieldName) {
    return Boolean(MULTI_VALUE_COMBO_FIELDS[fieldName]);
}

function _getQueryTokenForInput(input, isMulti) {
    const val = String(input && input.value ? input.value : '');
    if (!isMulti) return val.trim();
    const parts = val.split(',');
    return (parts[parts.length - 1] || '').trim();
}

function _applyValueToInput(input, chosenValue, isMulti) {
    const picked = String(chosenValue || '').trim();
    if (!input || !picked) return;
    if (!isMulti) {
        input.value = picked;
    } else {
        const raw = String(input.value || '');
        const lastComma = raw.lastIndexOf(',');
        const prefixParts = lastComma >= 0
            ? raw.slice(0, lastComma).split(',').map(s => s.trim()).filter(Boolean)
            : [];
        const pickedLower = picked.toLowerCase();
        const exists = prefixParts.some(p => p.toLowerCase() === pickedLower);
        if (!exists) {
            prefixParts.push(picked);
        }
        input.value = prefixParts.join(', ');
    }
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
}

function _highlightMatchHtml(text, query) {
    const safeFull = _escapeComboHtml(text);
    if (!query) return safeFull;
    const lowerText = String(text || '').toLowerCase();
    const lowerQuery = query.toLowerCase();
    const idx = lowerText.indexOf(lowerQuery);
    if (idx === -1) return safeFull;
    const before = _escapeComboHtml(text.slice(0, idx));
    const match = _escapeComboHtml(text.slice(idx, idx + query.length));
    const after = _escapeComboHtml(text.slice(idx + query.length));
    return `${before}<span class="smart-combo-match">${match}</span>${after}`;
}

const COMBO_SHORTHAND_ALIASES = {
    hod: ['head of faculty', 'head of department', 'hod', 'faculty head'],
    hof: ['head of faculty', 'faculty head', 'hod'],
    comdt: ['the commandant', 'commandant'],
    adjt: ['adjutant'],
    qm: ['quartermaster'],
    oc: ['officer commanding'],
    trg: ['trg coord', 'trg bn', 'training'],
    cl: ['casual leave'],
    al: ['annual leave'],
    el: ['earned leave'],
    sl: ['sick leave', 'station leave'],
    ci: ['chief instructor'],
    mech: ['feme', 'elec & mech', 'mechanical'],
    elec: ['feme', 'elec & mech', 'electrical'],
    cmeit: ['cme-it', 'information technology'],
    it: ['cme-it', 'it cell', 'information technology']
};

function _tokenMatchesSuggestion(lowerVal, tok) {
    if (lowerVal.indexOf(tok) !== -1) return true;
    const aliases = COMBO_SHORTHAND_ALIASES[tok];
    if (!aliases) return false;
    for (let i = 0; i < aliases.length; i++) {
        if (lowerVal.indexOf(aliases[i]) !== -1) return true;
    }
    return false;
}

function _filterAndRankSuggestions(category, query) {
    const items = Array.isArray(fieldSuggestionsCache[category]) ? fieldSuggestionsCache[category] : [];
    const q = String(query || '').trim().toLowerCase();
    if (!q) {
        return items.slice(0, 14);
    }
    const tokens = q.split(/\s+/).filter(Boolean);
    const matches = [];
    for (let i = 0; i < items.length; i++) {
        const item = items[i];
        const lowerVal = String(item.value || '').toLowerCase();
        let allHit = true;
        for (let t = 0; t < tokens.length; t++) {
            if (!_tokenMatchesSuggestion(lowerVal, tokens[t])) {
                allHit = false;
                break;
            }
        }
        if (!allHit) continue;
        // Browser-bar style boost: prefix match first, then word-start match, preserving frecency order
        let matchBonus = 0;
        if (lowerVal.indexOf(q) === 0) {
            matchBonus = 200;
        } else if (lowerVal.indexOf(' ' + q) !== -1 || lowerVal.indexOf('/' + q) !== -1) {
            matchBonus = 100;
        }
        matches.push({ item: item, rankScore: matchBonus + Number(item.score || 0) });
    }
    matches.sort((a, b) => b.rankScore - a.rankScore);
    return matches.slice(0, 14).map(m => m.item);
}

function closeAllSmartCombos(exceptMenu) {
    document.querySelectorAll('.smart-combo-menu.is-open').forEach(menu => {
        if (exceptMenu && menu === exceptMenu) return;
        menu.classList.remove('is-open');
        const wrap = menu.parentElement;
        if (wrap) {
            const btn = wrap.querySelector('.smart-combo-toggle');
            if (btn) btn.classList.remove('is-open');
        }
    });
}

function _bindComboGlobalClose() {
    if (_comboDocClickBound) return;
    _comboDocClickBound = true;
    const closeIfOutside = (e) => {
        if (!e.target || !e.target.closest || !e.target.closest('.smart-combo-wrap')) {
            closeAllSmartCombos();
        }
    };
    document.addEventListener('pointerdown', closeIfOutside, true);
    document.addEventListener('mousedown', closeIfOutside, true);
    document.addEventListener('click', closeIfOutside, true);
}

function attachSmartCombobox(input, fieldName) {
    if (!input || input.dataset.smartComboAttached === '1') return;
    const category = _getFieldCategory(fieldName);
    if (!category) return;

    _bindComboGlobalClose();
    input.dataset.smartComboAttached = '1';
    input.setAttribute('autocomplete', 'off');
    input.removeAttribute('list');

    const parent = input.parentElement;
    if (!parent) return;

    const wrap = document.createElement('div');
    wrap.className = 'smart-combo-wrap';
    if (input.tagName && input.tagName.toLowerCase() === 'textarea') {
        wrap.className += ' smart-combo-wrap--textarea';
    }
    parent.insertBefore(wrap, input);
    wrap.appendChild(input);

    const toggleBtn = document.createElement('button');
    toggleBtn.type = 'button';
    toggleBtn.className = 'smart-combo-toggle';
    toggleBtn.tabIndex = -1;
    toggleBtn.title = 'Show smart suggestions';
    toggleBtn.setAttribute('aria-label', 'Show suggestions');
    toggleBtn.innerHTML = '&#9662;';
    wrap.appendChild(toggleBtn);

    const menu = document.createElement('div');
    menu.className = 'smart-combo-menu';
    menu.setAttribute('role', 'listbox');
    wrap.appendChild(menu);

    const isMulti = _isMultiValueField(fieldName);
    let activeIdx = -1;
    let currentItems = [];
    let stashedTypedValue = '';
    let _suppressInputOpen = false;

    function closeMenu() {
        activeIdx = -1;
        menu.classList.remove('is-open');
        toggleBtn.classList.remove('is-open');
    }

    function setRawInputValue(val) {
        _suppressInputOpen = true;
        try {
            input.value = val;
            input.dispatchEvent(new Event('input', { bubbles: true }));
            input.dispatchEvent(new Event('change', { bubbles: true }));
        } finally {
            _suppressInputOpen = false;
        }
    }

    function commitSuggestion(chosenValue) {
        _suppressInputOpen = true;
        try {
            _applyValueToInput(input, chosenValue, isMulti);
            stashedTypedValue = input.value;
        } finally {
            _suppressInputOpen = false;
        }
        if (typeof input.setSelectionRange === 'function') {
            const len = String(input.value || '').length;
            try {
                input.setSelectionRange(len, len);
            } catch (err) {
                // ignore non-text inputs
            }
        }
    }

    function renderMenu(showAll) {
        const cat = _getFieldCategory(fieldName);
        const query = showAll ? '' : _getQueryTokenForInput(input, isMulti);
        currentItems = _filterAndRankSuggestions(cat, query);
        activeIdx = -1;

        menu.innerHTML = '';
        if (currentItems.length === 0) {
            if (!showAll) {
                return false;
            }
            const empty = document.createElement('div');
            empty.className = 'smart-combo-empty';
            empty.textContent = 'No saved options yet';
            menu.appendChild(empty);
            return true;
        }

        currentItems.forEach((item) => {
            const row = document.createElement('div');
            row.className = 'smart-combo-item';
            row.setAttribute('role', 'option');

            const main = document.createElement('div');
            main.className = 'smart-combo-item-main';
            main.title = item.value;
            main.innerHTML = _highlightMatchHtml(item.value, query);

            const badges = document.createElement('div');
            badges.className = 'smart-combo-badges';

            if (item.is_pinned) {
                const b = document.createElement('span');
                b.className = 'smart-combo-badge smart-combo-badge--pin';
                b.textContent = 'Pinned';
                badges.appendChild(b);
            }
            if (item.is_global) {
                const b = document.createElement('span');
                b.className = 'smart-combo-badge smart-combo-badge--global';
                b.textContent = 'Default';
                badges.appendChild(b);
            }
            if (item.use_count > 0) {
                const b = document.createElement('span');
                b.className = 'smart-combo-badge';
                b.textContent = `${item.use_count}x`;
                badges.appendChild(b);
            }

            const canDelete = !item.is_global || Boolean(window.IS_ADMIN);
            if (canDelete) {
                const delBtn = document.createElement('button');
                delBtn.type = 'button';
                delBtn.className = 'smart-combo-del';
                delBtn.title = 'Remove option';
                delBtn.innerHTML = '&times;';
                delBtn.addEventListener('mousedown', (ev) => {
                    ev.preventDefault();
                    ev.stopPropagation();
                });
                delBtn.addEventListener('click', async (ev) => {
                    ev.preventDefault();
                    ev.stopPropagation();
                    await deleteFieldSuggestion(item.id, true);
                    if (!renderMenu(showAll)) {
                        closeMenu();
                    }
                });
                badges.appendChild(delBtn);
            }

            row.appendChild(main);
            row.appendChild(badges);

            row.addEventListener('mousedown', (ev) => {
                if (ev.target && ev.target.closest && ev.target.closest('.smart-combo-del')) return;
                ev.preventDefault();
                commitSuggestion(item.value);
                closeAllSmartCombos();
            });

            menu.appendChild(row);
        });
        return true;
    }

    function openMenu(showAll) {
        closeAllSmartCombos(menu);
        const hasContent = renderMenu(showAll);
        if (!hasContent) {
            closeMenu();
            return;
        }
        menu.classList.add('is-open');
        toggleBtn.classList.add('is-open');
    }

    function updateActiveRow(previewIntoInput) {
        const rows = menu.querySelectorAll('.smart-combo-item');
        rows.forEach((r, idx) => {
            if (idx === activeIdx) {
                r.classList.add('is-active');
                if (typeof r.scrollIntoView === 'function') {
                    r.scrollIntoView({ block: 'nearest' });
                }
            } else {
                r.classList.remove('is-active');
            }
        });
        if (previewIntoInput) {
            if (activeIdx >= 0 && currentItems[activeIdx]) {
                _suppressInputOpen = true;
                try {
                    _applyValueToInput(input, currentItems[activeIdx].value, isMulti);
                } finally {
                    _suppressInputOpen = false;
                }
            } else if (activeIdx === -1) {
                setRawInputValue(stashedTypedValue);
            }
        }
    }

    toggleBtn.addEventListener('mousedown', (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
    });

    toggleBtn.addEventListener('click', (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        if (menu.classList.contains('is-open')) {
            closeMenu();
        } else {
            stashedTypedValue = String(input.value || '');
            input.focus();
            openMenu(true);
        }
    });

    input.addEventListener('input', () => {
        if (_suppressInputOpen) return;
        stashedTypedValue = String(input.value || '');
        const q = _getQueryTokenForInput(input, isMulti);
        if (q.length > 0 || menu.classList.contains('is-open')) {
            openMenu(false);
        }
    });

    input.addEventListener('focus', () => {
        stashedTypedValue = String(input.value || '');
        const items = fieldSuggestionsCache[_getFieldCategory(fieldName)] || [];
        if (items.length > 0 && !stashedTypedValue.trim()) {
            openMenu(true);
        }
    });

    input.addEventListener('blur', (ev) => {
        if (ev && ev.relatedTarget && wrap.contains(ev.relatedTarget)) {
            return;
        }
        setTimeout(() => {
            if (!wrap.contains(document.activeElement)) {
                closeMenu();
            }
        }, 80);
    });

    input.addEventListener('keydown', (ev) => {
        const isOpen = menu.classList.contains('is-open');
        if (ev.key === 'ArrowDown') {
            ev.preventDefault();
            if (!isOpen) {
                stashedTypedValue = String(input.value || '');
                openMenu(!stashedTypedValue.trim());
            }
            if (currentItems.length > 0) {
                if (activeIdx === -1) {
                    stashedTypedValue = String(input.value || '');
                    activeIdx = 0;
                } else if (activeIdx >= currentItems.length - 1) {
                    activeIdx = -1;
                } else {
                    activeIdx += 1;
                }
                updateActiveRow(true);
            }
        } else if (ev.key === 'ArrowUp') {
            if (!isOpen) {
                stashedTypedValue = String(input.value || '');
                openMenu(!stashedTypedValue.trim());
            }
            if (currentItems.length > 0) {
                ev.preventDefault();
                if (activeIdx === -1) {
                    stashedTypedValue = String(input.value || '');
                    activeIdx = currentItems.length - 1;
                } else if (activeIdx <= 0) {
                    activeIdx = -1;
                } else {
                    activeIdx -= 1;
                }
                updateActiveRow(true);
            }
        } else if (ev.key === 'Tab') {
            if (isOpen && activeIdx >= 0 && currentItems[activeIdx]) {
                ev.preventDefault();
                commitSuggestion(currentItems[activeIdx].value);
                closeMenu();
            } else {
                closeMenu();
            }
        } else if (ev.key === 'Enter') {
            if (isOpen && activeIdx >= 0 && currentItems[activeIdx]) {
                ev.preventDefault();
                commitSuggestion(currentItems[activeIdx].value);
                closeMenu();
            } else if (isOpen) {
                closeMenu();
            }
        } else if (ev.key === 'Escape') {
            if (isOpen) {
                ev.preventDefault();
                ev.stopPropagation();
                if (activeIdx >= 0) {
                    setRawInputValue(stashedTypedValue);
                }
                closeMenu();
            }
        }
    });
}

function _insertWeeklySnippetText(rawText) {
    const snippetText = String(rawText || '').trim();
    if (!snippetText) return;
    const kp = document.getElementById('doc_field_key_points');
    if (kp) {
        const existing = kp.value.trim();
        kp.value = existing ? `${existing}\n${snippetText}` : snippetText;
        autoExpandTextarea(kp);
        kp.dispatchEvent(new Event('input', { bubbles: true }));
        kp.focus();
    }
}

async function _saveCustomSectionSnippet(rawText) {
    const snippetText = String(rawText || '').trim();
    if (!snippetText) return;
    _insertWeeklySnippetText(snippetText);
    try {
        const resp = await fetch('/api/field-suggestions/add/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                category: 'section_snippet',
                value: snippetText,
                is_pinned: false,
                is_global: false
            })
        });
        const data = await resp.json();
        if (resp.ok && data.status === 'ok') {
            if (!Array.isArray(fieldSuggestionsCache.section_snippet)) {
                fieldSuggestionsCache.section_snippet = [];
            }
            const exists = fieldSuggestionsCache.section_snippet.some(s => String(s.value || '').toLowerCase() === snippetText.toLowerCase());
            if (!exists && data.item) {
                fieldSuggestionsCache.section_snippet.unshift(data.item);
            }
            showToast('Saved snippet to Quick-Insert Section', 'success');
        }
    } catch (err) {
        console.warn('Could not persist custom snippet:', err);
    }
}

function _buildMergedSectionSnippets(baseOpts) {
    const merged = (Array.isArray(baseOpts) ? baseOpts : []).slice();
    const seen = new Set(merged.map(o => o.template.toLowerCase()));
    const saved = Array.isArray(fieldSuggestionsCache.section_snippet) ? fieldSuggestionsCache.section_snippet : [];
    saved.forEach(item => {
        const val = String(item.value || '').trim();
        if (!val || seen.has(val.toLowerCase())) return;
        seen.add(val.toLowerCase());
        const dotIdx = val.indexOf('.');
        const colonIdx = val.indexOf(':');
        let cut = -1;
        if (dotIdx > 3 && dotIdx <= 48) cut = dotIdx;
        else if (colonIdx > 3 && colonIdx <= 48) cut = colonIdx;
        const lbl = cut > 0 ? val.slice(0, cut) : (val.length > 44 ? val.slice(0, 44) + '...' : val);
        merged.push({ label: `${lbl} (Saved)`, template: val, isSaved: true });
    });
    return merged;
}

function _attachSnippetCombobox(input, options) {
    if (!input || input.dataset.snippetComboAttached === '1') return;
    _bindComboGlobalClose();
    input.dataset.snippetComboAttached = '1';
    input.setAttribute('autocomplete', 'off');

    const parent = input.parentElement;
    if (!parent) return;

    const wrap = document.createElement('div');
    wrap.className = 'smart-combo-wrap';
    parent.insertBefore(wrap, input);
    wrap.appendChild(input);

    const toggleBtn = document.createElement('button');
    toggleBtn.type = 'button';
    toggleBtn.className = 'smart-combo-toggle';
    toggleBtn.tabIndex = -1;
    toggleBtn.title = 'Show section templates';
    toggleBtn.setAttribute('aria-label', 'Show section templates');
    toggleBtn.innerHTML = '&#9662;';
    wrap.appendChild(toggleBtn);

    const menu = document.createElement('div');
    menu.className = 'smart-combo-menu';
    menu.setAttribute('role', 'listbox');
    wrap.appendChild(menu);

    const normalizedOpts = (Array.isArray(options) ? options : []).map(opt => {
        if (opt && typeof opt === 'object') {
            return {
                label: String(opt.label || opt.id || ''),
                template: String(opt.template || opt.value || '')
            };
        }
        return { label: String(opt || ''), template: String(opt || '') };
    }).filter(o => o.template);

    let activeIdx = -1;
    let filtered = [];

    function closeMenu() {
        activeIdx = -1;
        menu.classList.remove('is-open');
        toggleBtn.classList.remove('is-open');
    }

    function renderList() {
        const rawTyped = String(input.value || '').trim();
        const q = rawTyped.toLowerCase();
        const combinedOpts = _buildMergedSectionSnippets(normalizedOpts);
        filtered = q
            ? combinedOpts.filter(o =>
                o.label.toLowerCase().indexOf(q) !== -1 ||
                o.template.toLowerCase().indexOf(q) !== -1)
            : combinedOpts.slice();

        menu.innerHTML = '';
        if (filtered.length === 0) {
            const hint = document.createElement('div');
            hint.className = 'smart-combo-empty';
            hint.textContent = q
                ? 'Press Enter to insert into Weekly Updates'
                : 'No section templates available';
            menu.appendChild(hint);
        }

        filtered.forEach((opt, idx) => {
            const row = document.createElement('div');
            row.className = 'smart-combo-item' + (idx === activeIdx ? ' is-active' : '');
            row.setAttribute('role', 'option');

            const textCol = document.createElement('div');
            textCol.style.display = 'flex';
            textCol.style.flexDirection = 'column';
            textCol.style.gap = '2px';
            textCol.style.minWidth = '0';

            const lbl = document.createElement('span');
            lbl.className = 'smart-combo-text';
            lbl.style.fontWeight = '600';
            lbl.innerHTML = _highlightMatchHtml(opt.label, q);

            const prev = document.createElement('span');
            prev.style.fontSize = '0.7rem';
            prev.style.color = '#94a3b8';
            prev.style.whiteSpace = 'nowrap';
            prev.style.overflow = 'hidden';
            prev.style.textOverflow = 'ellipsis';
            prev.textContent = opt.template.replace(/\n+/g, ' ');

            textCol.appendChild(lbl);
            textCol.appendChild(prev);
            row.appendChild(textCol);

            row.addEventListener('mousedown', (ev) => {
                ev.preventDefault();
                _insertWeeklySnippetText(opt.template);
                input.value = '';
                closeMenu();
            });
            menu.appendChild(row);
        });

        const exactSaved = combinedOpts.some(o => o.template.toLowerCase() === q);
        if (rawTyped.length >= 6 && !exactSaved) {
            const saveFooter = document.createElement('button');
            saveFooter.type = 'button';
            saveFooter.className = 'smart-combo-save-footer';
            saveFooter.textContent = '+ Insert & save typed text as reusable snippet';
            saveFooter.addEventListener('mousedown', (ev) => {
                ev.preventDefault();
                _saveCustomSectionSnippet(rawTyped);
                input.value = '';
                closeMenu();
            });
            menu.appendChild(saveFooter);
        }
    }

    function openMenu() {
        closeAllSmartCombos(menu);
        renderList();
        menu.classList.add('is-open');
        toggleBtn.classList.add('is-open');
    }

    input.addEventListener('focus', openMenu);
    input.addEventListener('click', openMenu);
    input.addEventListener('input', () => {
        activeIdx = -1;
        openMenu();
    });
    toggleBtn.addEventListener('mousedown', (ev) => {
        ev.preventDefault();
        if (menu.classList.contains('is-open')) {
            closeMenu();
        } else {
            openMenu();
            input.focus();
        }
    });
    input.addEventListener('keydown', (ev) => {
        const isOpen = menu.classList.contains('is-open');
        if (ev.key === 'ArrowDown') {
            ev.preventDefault();
            if (!isOpen) openMenu();
            if (filtered.length > 0) {
                activeIdx = (activeIdx + 1) % filtered.length;
                renderList();
            }
        } else if (ev.key === 'ArrowUp') {
            ev.preventDefault();
            if (!isOpen) openMenu();
            if (filtered.length > 0) {
                activeIdx = activeIdx <= 0 ? filtered.length - 1 : activeIdx - 1;
                renderList();
            }
        } else if (ev.key === 'Enter') {
            ev.preventDefault();
            if (isOpen && activeIdx >= 0 && filtered[activeIdx]) {
                _insertWeeklySnippetText(filtered[activeIdx].template);
                input.value = '';
                closeMenu();
            } else if (input.value.trim()) {
                _insertWeeklySnippetText(input.value.trim());
                input.value = '';
                closeMenu();
            }
        } else if (ev.key === 'Escape') {
            if (isOpen) {
                ev.preventDefault();
                closeMenu();
            }
        }
    });
}

function attachStaticStudioComboboxes() {
    const staticFields = [
        'from_name',
        'from_rank',
        'from_appointment',
        'from_authority',
        'from_department',
        'station'
    ];
    staticFields.forEach(fname => {
        const el = document.getElementById(`doc_field_${fname}`);
        if (el) attachSmartCombobox(el, fname);
    });
}

async function loadFieldSuggestions(docType) {
    try {
        const qs = docType ? `?doc_type=${encodeURIComponent(docType)}` : '';
        const resp = await fetch(`/api/field-suggestions/${qs}`, { cache: 'no-store' });
        if (!resp.ok) return;
        const data = await resp.json();
        if (data.suggestions) fieldSuggestionsCache = data.suggestions;
        if ((!Array.isArray(fieldSuggestionsCache.report_category) || fieldSuggestionsCache.report_category.length === 0) && SARVATRA_PRESETS && Array.isArray(SARVATRA_PRESETS.weekly_categories)) {
            fieldSuggestionsCache.report_category = SARVATRA_PRESETS.weekly_categories.map((val, idx) => ({
                id: `preset_rc_${idx}`,
                category: 'report_category',
                value: val,
                is_default: true,
                is_global: false,
                is_pinned: false,
                use_count: 0
            }));
        }
        if (Array.isArray(data.groups) && data.groups.length > 0) {
            suggestionGroupsMeta = data.groups;
        }
        if (Array.isArray(data.categories) && data.categories.length > 0) {
            suggestionCategoriesMeta = data.categories;
        }
        if (data.field_map) suggestionFieldMap = data.field_map;
        if (typeof data.is_admin === 'boolean') window.IS_ADMIN = data.is_admin;
        _populateSuggestionCategorySelect();
        renderSuggestionManagerList();
    } catch (err) {
        console.warn('Could not load field suggestions:', err);
    }
}

function _getCategoryCount(catKey) {
    const arr = fieldSuggestionsCache[catKey];
    return Array.isArray(arr) ? arr.length : 0;
}

function _getGroupCount(groupKey) {
    let total = 0;
    suggestionCategoriesMeta.forEach(cat => {
        if ((cat.group || 'routing') === groupKey) {
            total += _getCategoryCount(cat.key);
        }
    });
    return total;
}

function selectSuggestionGroup(groupKey) {
    _activeSuggGroup = groupKey;
    const catSel = document.getElementById('suggCategorySelect');
    const inGroup = suggestionCategoriesMeta.filter(c => (c.group || 'routing') === groupKey);
    if (catSel && inGroup.length > 0 && !inGroup.some(c => c.key === catSel.value)) {
        catSel.value = inGroup[0].key;
    }
    _populateSuggestionCategorySelect();
    renderSuggestionManagerList();
}

function selectSuggestionCategory(catKey) {
    const catSel = document.getElementById('suggCategorySelect');
    if (catSel) catSel.value = catKey;
    const found = suggestionCategoriesMeta.find(c => c.key === catKey);
    if (found && found.group) _activeSuggGroup = found.group;
    _populateSuggestionCategorySelect();
    renderSuggestionManagerList();
}

function setSuggestionScopeFilter(scope) {
    _activeSuggScope = scope || 'all';
    document.querySelectorAll('#suggScopePills .sugg-scope-btn').forEach(btn => {
        btn.classList.toggle('active', btn.getAttribute('data-scope') === _activeSuggScope);
    });
    renderSuggestionManagerList();
}

function _populateSuggestionCategorySelect() {
    const sel = document.getElementById('suggCategorySelect');
    const rail = document.getElementById('suggCategoryRail');
    const activeGroupLabel = document.getElementById('suggActiveGroupLabel');
    const activeCatLabel = document.getElementById('suggActiveCatLabel');
    if (!sel) return;

    let currentCat = sel.value;
    if (!currentCat || !suggestionCategoriesMeta.some(c => c.key === currentCat)) {
        currentCat = suggestionCategoriesMeta[0] ? suggestionCategoriesMeta[0].key : 'recipient';
        sel.value = currentCat;
    }
    const currentObj = suggestionCategoriesMeta.find(c => c.key === currentCat);
    if (currentObj && currentObj.group) {
        _activeSuggGroup = currentObj.group;
    }
    const grpObj = suggestionGroupsMeta.find(g => g.key === _activeSuggGroup);
    if (activeGroupLabel && grpObj) {
        activeGroupLabel.textContent = grpObj.label;
    }
    if (activeCatLabel && currentObj) {
        activeCatLabel.textContent = currentObj.label;
    }

    if (rail) {
        rail.innerHTML = '';
        suggestionGroupsMeta.forEach(grp => {
            const grpCats = suggestionCategoriesMeta.filter(c => (c.group || 'routing') === grp.key);
            if (grpCats.length === 0) return;

            const section = document.createElement('div');
            section.className = 'sugg-rail-section';

            const heading = document.createElement('div');
            heading.className = 'sugg-rail-heading';
            heading.textContent = grp.label;
            section.appendChild(heading);

            grpCats.forEach(cat => {
                const btn = document.createElement('button');
                btn.type = 'button';
                btn.className = 'sugg-rail-item' + (cat.key === currentCat ? ' active' : '');

                const labelSpan = document.createElement('span');
                labelSpan.className = 'sugg-rail-label';
                labelSpan.textContent = cat.label;

                const cntSpan = document.createElement('span');
                cntSpan.className = 'sugg-rail-count';
                cntSpan.textContent = String(_getCategoryCount(cat.key));

                btn.appendChild(labelSpan);
                btn.appendChild(cntSpan);
                btn.onclick = () => selectSuggestionCategory(cat.key);
                section.appendChild(btn);
            });

            rail.appendChild(section);
        });
    }
}

function switchProfileModalTab(tabName) {
    const target = tabName === 'dropdowns' ? 'dropdowns' : 'credentials';
    const btnCreds = document.getElementById('profTabBtnCreds');
    const btnDrop = document.getElementById('profTabBtnDropdowns');
    const panelCreds = document.getElementById('profileSettingsForm');
    const panelDrop = document.getElementById('profileDropdownManager');

    if (btnCreds) btnCreds.classList.toggle('active', target === 'credentials');
    if (btnDrop) btnDrop.classList.toggle('active', target === 'dropdowns');
    if (panelCreds) panelCreds.classList.toggle('active', target === 'credentials');
    if (panelDrop) panelDrop.classList.toggle('active', target === 'dropdowns');

    if (target === 'dropdowns') {
        _populateSuggestionCategorySelect();
        renderSuggestionManagerList();
    }
}

function _setSuggestionFeedback(text, isError) {
    const el = document.getElementById('suggMgrFeedback');
    if (!el) return;
    if (!text) {
        el.style.display = 'none';
        el.textContent = '';
        return;
    }
    el.style.display = 'block';
    el.textContent = text;
    el.style.color = isError ? '#f87171' : '#34d399';
}

function renderSuggestionManagerList() {
    const listEl = document.getElementById('suggManagerList');
    const catSel = document.getElementById('suggCategorySelect');
    const searchEl = document.getElementById('suggSearchInput');
    if (!listEl || !catSel) return;

    const category = catSel.value || (suggestionCategoriesMeta[0] ? suggestionCategoriesMeta[0].key : 'recipient');
    const query = searchEl ? searchEl.value.trim().toLowerCase() : '';
    const rawItems = Array.isArray(fieldSuggestionsCache[category]) ? fieldSuggestionsCache[category] : [];
    const items = rawItems.filter(it => {
        if (query && String(it.value || '').toLowerCase().indexOf(query) === -1) {
            return false;
        }
        if (_activeSuggScope === 'personal' && it.is_global) return false;
        if (_activeSuggScope === 'shared' && !it.is_global) return false;
        if (_activeSuggScope === 'pinned' && !it.is_pinned) return false;
        return true;
    });

    listEl.innerHTML = '';
    if (items.length === 0) {
        const empty = document.createElement('div');
        empty.className = 'smart-combo-empty';
        empty.textContent = query ? 'No saved options match your filter.' : 'No saved options in this category yet.';
        listEl.appendChild(empty);
        return;
    }

    items.forEach(item => {
        const row = document.createElement('div');
        row.className = 'sugg-mgr-item';

        const info = document.createElement('div');
        info.className = 'sugg-mgr-item-info';

        if (_suggEditingId === item.id) {
            const editRow = document.createElement('div');
            editRow.className = 'sugg-add-row';
            const editInput = document.createElement('input');
            editInput.type = 'text';
            editInput.className = 'sec-input sugg-edit-input';
            editInput.id = `suggEditInput_${item.id}`;
            editInput.value = item.value;
            editInput.maxLength = 255;
            editInput.addEventListener('keydown', (ev) => {
                if (ev.key === 'Enter') {
                    ev.preventDefault();
                    saveEditFieldSuggestion(item.id);
                } else if (ev.key === 'Escape') {
                    ev.preventDefault();
                    _suggEditingId = null;
                    renderSuggestionManagerList();
                }
            });
            editRow.appendChild(editInput);
            info.appendChild(editRow);
        } else {
            const valDiv = document.createElement('div');
            valDiv.className = 'sugg-mgr-value';
            valDiv.textContent = item.value;
            info.appendChild(valDiv);
        }

        const meta = document.createElement('div');
        meta.className = 'sugg-mgr-meta';
        if (item.is_global) {
            meta.innerHTML += '<span class="smart-combo-badge smart-combo-badge--global">Shared</span>';
        }
        if (item.is_pinned) {
            meta.innerHTML += '<span class="smart-combo-badge smart-combo-badge--pin">Pinned</span>';
        }
        const usesSpan = document.createElement('span');
        usesSpan.textContent = `${item.use_count || 0}×`;
        meta.appendChild(usesSpan);
        info.appendChild(meta);

        const actions = document.createElement('div');
        actions.className = 'sugg-mgr-actions';

        const canModify = !item.is_global || Boolean(window.IS_ADMIN);
        if (!canModify) {
            const ro = document.createElement('span');
            ro.className = 'smart-combo-badge';
            ro.textContent = 'Admin-managed';
            actions.appendChild(ro);
        } else if (_suggEditingId === item.id) {
            const saveBtn = document.createElement('button');
            saveBtn.type = 'button';
            saveBtn.className = 'sugg-act-btn';
            saveBtn.textContent = 'Save';
            saveBtn.onclick = () => saveEditFieldSuggestion(item.id);

            const cancelBtn = document.createElement('button');
            cancelBtn.type = 'button';
            cancelBtn.className = 'sugg-act-btn';
            cancelBtn.textContent = 'Cancel';
            cancelBtn.onclick = () => {
                _suggEditingId = null;
                renderSuggestionManagerList();
            };
            actions.appendChild(saveBtn);
            actions.appendChild(cancelBtn);
        } else {
            const pinBtn = document.createElement('button');
            pinBtn.type = 'button';
            pinBtn.className = 'sugg-act-btn' + (item.is_pinned ? ' is-pinned' : '');
            pinBtn.textContent = item.is_pinned ? 'Unpin' : 'Pin';
            pinBtn.onclick = () => togglePinFieldSuggestion(item.id, !item.is_pinned);

            const editBtn = document.createElement('button');
            editBtn.type = 'button';
            editBtn.className = 'sugg-act-btn';
            editBtn.textContent = 'Edit';
            editBtn.onclick = () => startEditFieldSuggestion(item.id);

            const delBtn = document.createElement('button');
            delBtn.type = 'button';
            delBtn.className = 'sugg-act-btn sugg-act-btn--danger';
            delBtn.textContent = 'Delete';
            delBtn.onclick = () => deleteFieldSuggestion(item.id, false);

            actions.appendChild(pinBtn);
            actions.appendChild(editBtn);
            actions.appendChild(delBtn);
        }

        row.appendChild(info);
        row.appendChild(actions);
        listEl.appendChild(row);
    });
}

async function handleAddFieldSuggestion() {
    const catSel = document.getElementById('suggCategorySelect');
    const valInput = document.getElementById('suggNewValueInput');
    const pinChk = document.getElementById('suggNewPinned');
    const globalChk = document.getElementById('suggNewGlobal');
    if (!catSel || !valInput) return;

    const value = valInput.value.trim();
    if (!value) {
        _setSuggestionFeedback('Enter a value to add.', true);
        valInput.focus();
        return;
    }

    const payload = {
        category: catSel.value,
        value: value,
        is_pinned: Boolean(pinChk && pinChk.checked),
        is_global: Boolean(window.IS_ADMIN && globalChk && globalChk.checked)
    };

    try {
        const resp = await fetch('/api/field-suggestions/add/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify(payload)
        });
        const data = await resp.json();
        if (!resp.ok || data.status !== 'ok') {
            _setSuggestionFeedback(data.error || 'Could not add option.', true);
            return;
        }
        valInput.value = '';
        if (pinChk) pinChk.checked = false;
        if (globalChk) globalChk.checked = false;
        _setSuggestionFeedback('Option saved to dropdown.', false);
        await loadFieldSuggestions(currentDocType || '');
    } catch (err) {
        _setSuggestionFeedback('Error saving option: ' + err.message, true);
    }
}

function startEditFieldSuggestion(id) {
    _suggEditingId = id;
    renderSuggestionManagerList();
    const inp = document.getElementById(`suggEditInput_${id}`);
    if (inp) {
        inp.focus();
        inp.select();
    }
}

async function saveEditFieldSuggestion(id) {
    const inp = document.getElementById(`suggEditInput_${id}`);
    if (!inp) return;
    const newValue = inp.value.trim();
    if (!newValue) {
        _setSuggestionFeedback('Value cannot be empty.', true);
        return;
    }
    try {
        const resp = await fetch(`/api/field-suggestions/${id}/update/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({ value: newValue })
        });
        const data = await resp.json();
        if (!resp.ok || data.status !== 'ok') {
            _setSuggestionFeedback(data.error || 'Failed to update option.', true);
            return;
        }
        _suggEditingId = null;
        _setSuggestionFeedback('Option updated.', false);
        await loadFieldSuggestions(currentDocType || '');
    } catch (err) {
        _setSuggestionFeedback('Update failed: ' + err.message, true);
    }
}

async function togglePinFieldSuggestion(id, newPinnedState) {
    try {
        const resp = await fetch(`/api/field-suggestions/${id}/update/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({ is_pinned: newPinnedState })
        });
        const data = await resp.json();
        if (!resp.ok || data.status !== 'ok') {
            _setSuggestionFeedback(data.error || 'Failed to update pin status.', true);
            return;
        }
        _setSuggestionFeedback(newPinnedState ? 'Pinned to top.' : 'Unpinned.', false);
        await loadFieldSuggestions(currentDocType || '');
    } catch (err) {
        _setSuggestionFeedback('Pin toggle failed: ' + err.message, true);
    }
}

async function deleteFieldSuggestion(id, silent) {
    try {
        const resp = await fetch(`/api/field-suggestions/${id}/delete/`, {
            method: 'POST',
            headers: { 'X-CSRFToken': getCsrfToken() }
        });
        const data = await resp.json();
        if (!resp.ok || data.status !== 'ok') {
            if (!silent) _setSuggestionFeedback(data.error || 'Could not remove option.', true);
            return;
        }
        if (!silent) {
            _setSuggestionFeedback('Option removed.', false);
        } else {
            showToast('Removed suggestion from dropdown', 'info');
        }
        await loadFieldSuggestions(currentDocType || '');
    } catch (err) {
        if (!silent) _setSuggestionFeedback('Delete failed: ' + err.message, true);
    }
}

async function handleClearLearnedSuggestions() {
    const catSel = document.getElementById('suggCategorySelect');
    const activeCat = catSel ? catSel.value : '';
    const catLabel = (suggestionCategoriesMeta.find(c => c.key === activeCat) || {}).label || 'all personal dropdowns';
    const confirmed = await showConfirmModal(
        `Remove all non-default personal learned entries in "${catLabel}"? Built-in Shared CME Defaults will stay untouched.`,
        { title: 'Clear Learned Dropdown Entries', okLabel: 'Clear Learned', danger: true }
    );
    if (!confirmed) return;

    try {
        const resp = await fetch('/api/field-suggestions/clear/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({ category: activeCat })
        });
        const data = await resp.json();
        if (!resp.ok || data.status !== 'ok') {
            _setSuggestionFeedback(data.error || 'Could not clear learned entries.', true);
            return;
        }
        const count = Number(data.deleted || 0);
        _setSuggestionFeedback(count > 0 ? `Cleared ${count} personal learned entry(s).` : 'No personal learned entries to clear in this category.', false);
        showToast(count > 0 ? `Cleared ${count} learned entry(s)` : 'Already clean', count > 0 ? 'success' : 'info');
        await loadFieldSuggestions(currentDocType || '');
    } catch (err) {
        _setSuggestionFeedback('Clear failed: ' + err.message, true);
    }
}

window.loadFieldSuggestions = loadFieldSuggestions;
window.handleClearLearnedSuggestions = handleClearLearnedSuggestions;
window.switchProfileModalTab = switchProfileModalTab;
window.selectSuggestionGroup = selectSuggestionGroup;
window.selectSuggestionCategory = selectSuggestionCategory;
window.setSuggestionScopeFilter = setSuggestionScopeFilter;
window.renderSuggestionManagerList = renderSuggestionManagerList;
window.handleAddFieldSuggestion = handleAddFieldSuggestion;
window.startEditFieldSuggestion = startEditFieldSuggestion;
window.saveEditFieldSuggestion = saveEditFieldSuggestion;
window.togglePinFieldSuggestion = togglePinFieldSuggestion;
window.deleteFieldSuggestion = deleteFieldSuggestion;
window.closeAllSmartCombos = closeAllSmartCombos;

/* =========================================================================
   COLLAPSIBLE & RESIZABLE DOCUMENT STUDIO FORMULATION SIDEBAR
   ========================================================================= */

const STUDIO_FORM_WIDTH_KEY = 'sarvatra_studio_form_width';
const STUDIO_FORM_COLLAPSED_KEY = 'sarvatra_studio_form_collapsed';

function _applyStudioSidebarWidth(pxWidth) {
    const grid = document.getElementById('studioGrid');
    if (!grid) return;
    const clamped = Math.max(250, Math.min(640, Math.round(pxWidth)));
    grid.style.setProperty('--studio-form-width', `${clamped}px`);
    return clamped;
}

function toggleStudioFormSidebar(forceCollapsed) {
    const grid = document.getElementById('studioGrid');
    if (!grid) return;
    const shouldCollapse = typeof forceCollapsed === 'boolean'
        ? forceCollapsed
        : !grid.classList.contains('is-sidebar-collapsed');
    grid.classList.toggle('is-sidebar-collapsed', shouldCollapse);
    try {
        localStorage.setItem(STUDIO_FORM_COLLAPSED_KEY, shouldCollapse ? '1' : '0');
    } catch (err) {
        // ignore storage restrictions
    }
}

function resetStudioFormSidebarWidth() {
    const applied = _applyStudioSidebarWidth(350);
    try {
        localStorage.removeItem(STUDIO_FORM_WIDTH_KEY);
    } catch (err) {
        // ignore
    }
    return applied;
}

function initStudioSidebarLayout() {
    const grid = document.getElementById('studioGrid');
    const resizer = document.getElementById('studioSidebarResizer');
    if (!grid) return;

    try {
        const savedWidth = parseInt(localStorage.getItem(STUDIO_FORM_WIDTH_KEY) || '', 10);
        if (!isNaN(savedWidth) && savedWidth >= 250 && savedWidth <= 640) {
            _applyStudioSidebarWidth(savedWidth);
        }
        const savedCollapsed = localStorage.getItem(STUDIO_FORM_COLLAPSED_KEY) === '1';
        if (savedCollapsed) {
            grid.classList.add('is-sidebar-collapsed');
        }
    } catch (err) {
        // ignore storage errors
    }

    if (!resizer || resizer.dataset.resizeBound === '1') return;
    resizer.dataset.resizeBound = '1';

    let isDragging = false;

    const onMove = (clientX) => {
        if (!isDragging) return;
        const rect = grid.getBoundingClientRect();
        const maxAllowed = Math.max(280, Math.min(640, rect.width - 340));
        const nextWidth = Math.max(250, Math.min(maxAllowed, clientX - rect.left));
        _applyStudioSidebarWidth(nextWidth);
    };

    const stopDrag = () => {
        if (!isDragging) return;
        isDragging = false;
        resizer.classList.remove('is-dragging');
        document.body.style.userSelect = '';
        document.body.style.cursor = '';
        const computed = parseInt(grid.style.getPropertyValue('--studio-form-width'), 10);
        if (!isNaN(computed)) {
            try {
                localStorage.setItem(STUDIO_FORM_WIDTH_KEY, String(computed));
            } catch (err) {
                // ignore
            }
        }
    };

    resizer.addEventListener('mousedown', (ev) => {
        ev.preventDefault();
        isDragging = true;
        resizer.classList.add('is-dragging');
        document.body.style.userSelect = 'none';
        document.body.style.cursor = 'col-resize';
    });

    document.addEventListener('mousemove', (ev) => {
        if (isDragging) onMove(ev.clientX);
    });
    document.addEventListener('mouseup', stopDrag);

    resizer.addEventListener('touchstart', (ev) => {
        if (ev.touches && ev.touches[0]) {
            isDragging = true;
            resizer.classList.add('is-dragging');
        }
    }, { passive: true });
    document.addEventListener('touchmove', (ev) => {
        if (isDragging && ev.touches && ev.touches[0]) {
            onMove(ev.touches[0].clientX);
        }
    }, { passive: true });
    document.addEventListener('touchend', stopDrag);
}

window.toggleStudioFormSidebar = toggleStudioFormSidebar;
window.resetStudioFormSidebarWidth = resetStudioFormSidebarWidth;
window.autoResizeStudioPromptBar = autoResizeStudioPromptBar;

/* =========================================================================
   CARRY FORWARD PREVIOUS REPORTS, CLONE DRAFT & OPEN IN NEW TAB
   ========================================================================= */

function _parseCarryParagraphs(rawText) {
    const lines = String(rawText || '').split(/\r?\n/).map(l => l.trim()).filter(Boolean);
    const items = [];
    lines.forEach(line => {
        const lower = line.toLowerCase();
        const isIntro = /^\d+\.\s*weekly\s+update\s+of\b/.test(lower) && lower.indexOf('succeeding para') !== -1;
        const isClosing = /^\d+\.\s*(?:for\s+your\s+(?:info|necessary\s+action)|submitted\s+for\s+perusal)/.test(lower);
        items.push({
            text: line,
            isBoilerplate: isIntro || isClosing,
            checked: !(isIntro || isClosing)
        });
    });
    return items;
}

function _renderCarryItemsList(doc) {
    const listEl = document.getElementById('carryItemsList');
    const syncWrap = document.getElementById('carrySyncPeriodWrap');
    if (!listEl) return;
    listEl.innerHTML = '';

    if (syncWrap) {
        const hasToDate = Boolean(doc && doc.fields && doc.fields.to_date);
        syncWrap.style.display = (currentDocType === 'weekly_report' && hasToDate) ? 'inline-flex' : 'none';
    }

    const rawText = (doc && (doc.generated_content || (doc.fields && (doc.fields.key_points || doc.fields.agenda_items)))) || '';
    const parsed = _parseCarryParagraphs(rawText);
    if (parsed.length === 0) {
        const empty = document.createElement('div');
        empty.style.fontSize = '0.73rem';
        empty.style.color = '#94a3b8';
        empty.style.padding = '4px';
        empty.textContent = 'No body paragraphs found in this saved draft. Click Clone to copy its fields.';
        listEl.appendChild(empty);
        return;
    }

    parsed.forEach((item, idx) => {
        const row = document.createElement('label');
        row.className = 'studio-carry-item-row';

        const chk = document.createElement('input');
        chk.type = 'checkbox';
        chk.className = 'carry-item-chk';
        chk.checked = item.checked;
        chk.setAttribute('data-idx', String(idx));

        const span = document.createElement('span');
        span.textContent = item.text + (item.isBoilerplate ? ' (auto-generated)' : '');
        if (item.isBoilerplate) span.style.opacity = '0.65';

        row.appendChild(chk);
        row.appendChild(span);
        listEl.appendChild(row);
    });
}

async function loadCarryForwardDocuments(docType, preserveDoc) {
    const box = document.getElementById('studioCarryBox');
    const sel = document.getElementById('carryPrevDocSelect');
    const countEl = document.getElementById('studioCarryCount');
    const drawer = document.getElementById('carryItemsDrawer');
    const content = document.getElementById('studioCarryContent');
    const icon = document.getElementById('carryAccordionIcon');
    if (!box || !sel) return;

    if (drawer) drawer.style.display = 'none';
    if (content) content.style.display = 'none';
    if (icon) icon.textContent = '▼';
    if (preserveDoc) {
        box.style.display = 'none';
        return;
    }

    try {
        const qs = docType ? `?doc_type=${encodeURIComponent(docType)}&include_content=1` : '?include_content=1';
        const resp = await fetch(`/api/documents/${qs}`, { cache: 'no-store' });
        if (!resp.ok) {
            box.style.display = 'none';
            return;
        }
        const data = await resp.json();
        const docs = Array.isArray(data.documents)
            ? data.documents.filter(d => !d.is_locked)
            : [];

        _carryDocsList = docs;
        _carryDocsMap = {};
        sel.innerHTML = '';

        if (docs.length === 0) {
            box.style.display = 'none';
            return;
        }

        if (docType === 'weekly_report' && docs[0] && docs[0].fields && docs[0].fields.to_date && !window._lastWeeklyToDate) {
            window._lastWeeklyToDate = docs[0].fields.to_date;
        }

        docs.forEach(doc => {
            _carryDocsMap[doc.id] = doc;
            const opt = document.createElement('option');
            opt.value = doc.id;
            const dateTag = doc.created_date || doc.created_at || '';
            const periodTag = (doc.fields && doc.fields.from_date && doc.fields.to_date)
                ? ` (${doc.fields.from_date} - ${doc.fields.to_date})`
                : '';
            opt.textContent = `${dateTag} • ${doc.title}${periodTag}`;
            sel.appendChild(opt);
        });

        if (countEl) countEl.textContent = `(${docs.length} saved)`;
        box.style.display = 'block';
    } catch (err) {
        console.warn('Could not load previous documents for carry forward:', err);
        box.style.display = 'none';
    }
}

function onCarryPrevDocChanged() {
    const sel = document.getElementById('carryPrevDocSelect');
    const drawer = document.getElementById('carryItemsDrawer');
    if (!sel) return;
    const doc = _carryDocsMap[sel.value];
    if (drawer && drawer.style.display !== 'none' && doc) {
        _renderCarryItemsList(doc);
    }
}

function toggleStudioCarryAccordion(forceOpen) {
    const content = document.getElementById('studioCarryContent');
    const icon = document.getElementById('carryAccordionIcon');
    if (!content) return;
    const shouldOpen = typeof forceOpen === 'boolean'
        ? forceOpen
        : (content.style.display === 'none' || !content.style.display);
    content.style.display = shouldOpen ? 'block' : 'none';
    if (icon) icon.textContent = shouldOpen ? '▲' : '▼';
}

function toggleCarryItemsDrawer(forceOpen) {
    const drawer = document.getElementById('carryItemsDrawer');
    const sel = document.getElementById('carryPrevDocSelect');
    if (!drawer || !sel) return;
    const shouldOpen = typeof forceOpen === 'boolean'
        ? forceOpen
        : (drawer.style.display === 'none' || !drawer.style.display);
    if (shouldOpen) {
        const doc = _carryDocsMap[sel.value];
        if (!doc) return;
        _renderCarryItemsList(doc);
        drawer.style.display = 'block';
    } else {
        drawer.style.display = 'none';
    }
}

function _applyDocAsNewDraft(doc, selectedLines, syncWeeklyPeriod) {
    if (!doc) return;
    const fields = doc.fields || {};
    const skipOnClone = {
        reference_number: true,
        date: true,
        from_date: true,
        to_date: true,
        reporting_period: true
    };

    if (fields.letterhead_preset) {
        const lhEl = document.getElementById('doc_field_letterhead_preset');
        if (lhEl) lhEl.value = fields.letterhead_preset;
    }
    if (fields.classification && typeof setClassification === 'function') {
        setClassification(fields.classification);
    }

    for (const [key, val] of Object.entries(fields)) {
        if (!val || skipOnClone[key]) continue;
        const el = document.getElementById(`doc_field_${key}`);
        if (el) {
            el.value = val;
            if (el.tagName && el.tagName.toLowerCase() === 'textarea') {
                autoExpandTextarea(el);
            }
        }
    }

    const bodyKey = currentDocType === 'meeting_minutes' ? 'agenda_items' : 'key_points';
    const previewBody = Array.isArray(selectedLines)
        ? selectedLines.join('\n')
        : (doc.generated_content || fields[bodyKey] || '');

    const bodyEl = document.getElementById(`doc_field_${bodyKey}`);
    if (bodyEl) {
        bodyEl.value = previewBody;
        autoExpandTextarea(bodyEl);
    }

    if (currentDocType === 'weekly_report' && syncWeeklyPeriod && fields.to_date) {
        window._lastWeeklyToDate = fields.to_date;
        const periodSel = document.getElementById('doc_field_reporting_period');
        const fromEl = document.getElementById('doc_field_from_date');
        const toEl = document.getElementById('doc_field_to_date');
        if (periodSel) periodSel.value = 'Since Last Report';
        const computed = computeWeeklyDates('Since Last Report');
        if (computed) {
            if (fromEl) fromEl.value = computed.fromDate;
            if (toEl) toEl.value = computed.toDate;
        }
    }

    currentGeneratedDocId = null;
    currentGeneratedDocContent = '';
    const saveStatus = document.getElementById('paperSaveStatus');
    if (saveStatus) {
        saveStatus.textContent = Array.isArray(selectedLines) ? 'Carried forward (draft)' : 'Cloned into draft';
        saveStatus.classList.remove('dirty');
    }
    const sizeBadge = document.getElementById('downloadFileSizeBadge');
    if (sizeBadge) sizeBadge.textContent = 'Draft';

    const container = document.getElementById('docPreviewContainer');
    if (container) {
        const dummyDoc = {
            doc_type: currentDocType,
            title: (DOC_DEFINITIONS[currentDocType] && DOC_DEFINITIONS[currentDocType].title) || 'Military Document',
            generated_content: previewBody
        };
        container.innerHTML = renderDocumentPaperPreview(dummyDoc, collectCurrentFormFields());
        setupLivePreviewSync();
    }
}

function applyCarryForwardSelected(cloneAll) {
    const sel = document.getElementById('carryPrevDocSelect');
    if (!sel) return;
    const doc = _carryDocsMap[sel.value];
    if (!doc) return;

    const syncChk = document.getElementById('carrySyncPeriodChk');
    const syncPeriod = Boolean(!syncChk || syncChk.checked);

    if (cloneAll) {
        _applyDocAsNewDraft(doc, null, currentDocType === 'weekly_report');
        toggleCarryItemsDrawer(false);
        toggleStudioCarryAccordion(false);
        showToast('Cloned fields & updates into new draft', 'success');
        return;
    }

    const rawText = doc.generated_content || (doc.fields && (doc.fields.key_points || doc.fields.agenda_items)) || '';
    const parsed = _parseCarryParagraphs(rawText);
    const chks = document.querySelectorAll('#carryItemsList .carry-item-chk');
    const picked = [];
    chks.forEach(chk => {
        if (chk.checked) {
            const idx = parseInt(chk.getAttribute('data-idx'), 10);
            if (!isNaN(idx) && parsed[idx]) {
                picked.push(parsed[idx].text);
            }
        }
    });

    if (picked.length === 0) {
        showToast('Select at least one item to carry forward', 'info');
        return;
    }

    _applyDocAsNewDraft(doc, picked, syncPeriod);
    toggleCarryItemsDrawer(false);
    toggleStudioCarryAccordion(false);
    showToast(`Carried forward ${picked.length} item(s)`, 'success');
}

function openSelectedCarryDocInTab() {
    const sel = document.getElementById('carryPrevDocSelect');
    if (!sel || !sel.value) return;
    window.open(`/documents/${sel.value}/view/`, '_blank', 'noopener');
}

function openActiveDocInNewTab() {
    if (!currentGeneratedDocId) {
        showToast('Generate or open a saved document first to open in a new tab', 'info');
        return;
    }
    window.open(`/documents/${currentGeneratedDocId}/view/`, '_blank', 'noopener');
}

async function cloneDocumentFromId(event, docId) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    if (!docId) return;
    try {
        const resp = await fetch(`/api/documents/${docId}/detail/`, { cache: 'no-store' });
        if (!resp.ok) {
            showToast('Could not load document to clone', 'error');
            return;
        }
        const data = await resp.json();
        if (data.status === 'locked') {
            showToast('Unlock the document first before cloning it', 'info');
            return;
        }
        const doc = data.document;
        if (!doc) return;
        await startDocumentCreation(doc.doc_type || 'formal_letter', '');
        _applyDocAsNewDraft(doc, null, doc.doc_type === 'weekly_report');
        showToast(`Cloned "${doc.title}" as a new draft`, 'success');
    } catch (err) {
        console.error('Clone document failed:', err);
        showToast('Error cloning document', 'error');
    }
}

window.loadCarryForwardDocuments = loadCarryForwardDocuments;
window.toggleStudioCarryAccordion = toggleStudioCarryAccordion;
window.onCarryPrevDocChanged = onCarryPrevDocChanged;
window.toggleCarryItemsDrawer = toggleCarryItemsDrawer;
window.applyCarryForwardSelected = applyCarryForwardSelected;
window.openSelectedCarryDocInTab = openSelectedCarryDocInTab;
window.openActiveDocInNewTab = openActiveDocInNewTab;
window.cloneDocumentFromId = cloneDocumentFromId;
