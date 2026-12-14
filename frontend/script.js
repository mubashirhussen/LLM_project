
const API_URL = "http://127.0.0.1:8000/api/analyze";
const HEALTH_URL = "http://127.0.0.1:8000/health";
const HISTORY_URL = "http://127.0.0.1:8000/api/history?limit=10";

const chatForm = document.getElementById("chat-form");
const messageInput = document.getElementById("message-input");
const sendButton = document.getElementById("send-button");
const chatMessages = document.getElementById("chat-messages");
const chatTitle = document.getElementById("chat-title");
const welcome = document.getElementById("welcome");
const errorMessage = document.getElementById("error-message");
const backendStatus = document.getElementById("backend-status");
const historyToggle = document.getElementById("history-toggle");
const historyPanel = document.getElementById("history-panel");

let isLoading = false;
let hasMessages = false;

function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}

function renderMarkdown(markdown) {
    if (typeof marked === "undefined" ||
        typeof DOMPurify === "undefined") {
        return `<pre>${escapeHTML(markdown)}</pre>`;
    }

    const html = marked.parse(markdown);
    return DOMPurify.sanitize(html);
}

function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function addUserMessage(message) {
    welcome.hidden = true;

    const element = document.createElement("div");
    element.className = "message user-message";
    element.textContent = message;

    chatMessages.appendChild(element);
    scrollToBottom();
}

function addLoadingMessage() {
    const element = document.createElement("div");
    element.className = "message loading";
    element.id = "loading-message";
    element.textContent = "AI is thinking...";

    chatMessages.appendChild(element);
    scrollToBottom();

    return element;
}

function addAssistantMessage(markdown, intentData) {
    const wrapper = document.createElement("div");
    wrapper.className = "message assistant-message";

    const label = document.createElement("div");
    label.className = "assistant-label";
    label.textContent = "✦ AI Assistant";

    const content = document.createElement("div");
    content.className = "assistant-content";
    content.innerHTML = renderMarkdown(markdown);

    wrapper.append(label, content);

    if (intentData) {
        const classificationDetails = document.createElement("details");
        classificationDetails.className = "intent-details";

        const classificationSummary = document.createElement("summary");
        classificationSummary.textContent = "Classification Details";

        const classificationPre = document.createElement("pre");
        classificationPre.textContent = JSON.stringify(
            {
                intent: intentData.intent,
                risk_profile: intentData.risk_profile,
                priority: intentData.priority,
                requires_action: intentData.requires_action,
                estimated_input_tokens: intentData.estimated_input_tokens,
                summary: intentData.summary,
            },
            null,
            2
        );

        classificationDetails.append(classificationSummary, classificationPre);
        wrapper.appendChild(classificationDetails);

        if (intentData.action_result) {
            const actionDetails = document.createElement("details");
            actionDetails.className = "intent-details";

            const actionSummary = document.createElement("summary");
            actionSummary.textContent = "Action Result Details";

            const actionPre = document.createElement("pre");
            actionPre.textContent = JSON.stringify(intentData.action_result, null, 2);

            actionDetails.append(actionSummary, actionPre);
            wrapper.appendChild(actionDetails);
        }

        if (Array.isArray(intentData.sources) && intentData.sources.length > 0) {
            const sourceDetails = document.createElement("details");
            sourceDetails.className = "intent-details";

            const sourceSummary = document.createElement("summary");
            sourceSummary.textContent = "Source References";

            const sourcePre = document.createElement("pre");
            sourcePre.textContent = JSON.stringify(intentData.sources, null, 2);

            sourceDetails.append(sourceSummary, sourcePre);
            wrapper.appendChild(sourceDetails);
        }
    }

    chatMessages.appendChild(wrapper);
    scrollToBottom();
}

function showError(message) {
    errorMessage.textContent = message;
    errorMessage.hidden = false;
}

async function sendMessage(message) {
    if (isLoading || !message.trim()) return;

    isLoading = true;
    sendButton.disabled = true;
    errorMessage.hidden = true;

    addUserMessage(message);

    if (!hasMessages) {
        chatTitle.textContent =
            message.length > 32
                ? `${message.slice(0, 32)}...`
                : message;

        hasMessages = true;
    }

    const loadingElement = addLoadingMessage();

    try {
        const response = await fetch(API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ message })
        });

        const data = await response.json();

        if (!response.ok) {
            const detail = typeof data.detail === "string"
                ? data.detail
                : "The backend could not process your request.";

            throw new Error(detail);
        }

        if (!data.response_markdown) {
            throw new Error(
                "The API response is missing response_markdown. " +
                "Check your Week 2 backend."
            );
        }

        addAssistantMessage(data.response_markdown, {
            intent: data.intent,
            risk_profile: data.risk_profile,
            priority: data.priority,
            requires_action: data.requires_action,
            estimated_input_tokens: data.token_metadata?.estimated_input_tokens ?? 0,
            summary: data.summary,
            action_result: data.action_result ?? null,
            sources: data.sources ?? []
        });

    } catch (error) {
        showError(
            `${error.message} Check that FastAPI is running on port 8000.`
        );
    } finally {
        loadingElement.remove();
        isLoading = false;
        sendButton.disabled = false;
        messageInput.focus();
    }
}

chatForm.addEventListener("submit", event => {
    event.preventDefault();

    const message = messageInput.value.trim();

    if (!message || isLoading) return;

    messageInput.value = "";
    sendMessage(message);
});

document.querySelectorAll(".suggestion").forEach(button => {
    button.addEventListener("click", () => {
        sendMessage(button.textContent.trim());
    });
});

document.getElementById("new-chat").addEventListener("click", () => {
    chatMessages.replaceChildren();
    chatMessages.appendChild(welcome);

    welcome.hidden = false;
    chatTitle.textContent = "New Chat";
    hasMessages = false;
    errorMessage.hidden = true;
    messageInput.value = "";
});

async function checkBackend() {
    try {
        const response = await fetch(HEALTH_URL);

        if (!response.ok) {
            throw new Error("Backend unavailable");
        }

        backendStatus.textContent = "Backend Connected";
    } catch {
        backendStatus.textContent = "Backend Disconnected";
    }
}

checkBackend();


async function loadAuditHistory() {
    historyPanel.textContent = "Loading audit history...";
    try {
        const response = await fetch(HISTORY_URL);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const data = await response.json();
        const items = Array.isArray(data.items) ? data.items : [];
        historyPanel.textContent = "";

        if (items.length === 0) {
            historyPanel.textContent = "No audit records yet.";
            return;
        }

        for (const item of items) {
            const row = document.createElement("div");
            row.className = "history-item";

            const meta = document.createElement("div");
            meta.className = "history-meta";
            const actionStatus = item.action_result?.status ?? "none";
            meta.textContent = `${item.timestamp} | intent=${item.intent} | risk=${item.risk_profile} | action=${actionStatus}`;

            const preview = document.createElement("div");
            preview.textContent = item.message_preview ?? "";

            row.append(meta, preview);
            historyPanel.appendChild(row);
        }
    } catch (error) {
        historyPanel.textContent = `Failed to load history: ${error.message}`;
    }
}

if (historyToggle && historyPanel) {
    historyToggle.addEventListener("click", () => {
        const isHidden = historyPanel.hasAttribute("hidden");
        if (isHidden) {
            historyPanel.removeAttribute("hidden");
            loadAuditHistory();
        } else {
            historyPanel.setAttribute("hidden", "");
        }
    });
}


const DOCUMENTS_URL = "http://127.0.0.1:8000/api/documents";
const documentsToggle = document.getElementById("documents-toggle");
const documentsPanel = document.getElementById("documents-panel");
const docFileInput = document.getElementById("doc-file-input");
const docUploadBtn = document.getElementById("doc-upload-btn");
const docUploadStatus = document.getElementById("doc-upload-status");
const docList = document.getElementById("doc-list");

async function loadDocuments() {
    if (!docList) return;
    docList.textContent = "Loading documents...";
    try {
        const resp = await fetch(DOCUMENTS_URL);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const docs = await resp.json();
        docList.textContent = "";
        if (!Array.isArray(docs) || docs.length === 0) {
            docList.textContent = "No documents uploaded yet.";
            return;
        }
        for (const doc of docs) {
            const row = document.createElement("div");
            row.className = "doc-item";

            const info = document.createElement("span");
            info.textContent = `${doc.original_filename} (${doc.file_type.toUpperCase()}, ${doc.total_pages}p, ${doc.total_chunks} chunks) [${doc.processing_status}]`;

            const delBtn = document.createElement("button");
            delBtn.type = "button";
            delBtn.className = "doc-delete-btn";
            delBtn.textContent = "Delete";
            delBtn.addEventListener("click", async () => {
                await fetch(`${DOCUMENTS_URL}/${encodeURIComponent(doc.document_id)}`, {
                    method: "DELETE",
                });
                loadDocuments();
            });

            row.append(info, delBtn);
            docList.appendChild(row);
        }
    } catch (err) {
        docList.textContent = `Failed to load documents: ${err.message}`;
    }
}

if (documentsToggle && documentsPanel) {
    documentsToggle.addEventListener("click", () => {
        const isHidden = documentsPanel.hasAttribute("hidden");
        if (isHidden) {
            documentsPanel.removeAttribute("hidden");
            loadDocuments();
        } else {
            documentsPanel.setAttribute("hidden", "");
        }
    });
}

if (docUploadBtn && docFileInput && docUploadStatus) {
    docUploadBtn.addEventListener("click", async () => {
        const file = docFileInput.files?.[0];
        if (!file) {
            docUploadStatus.textContent = "Select a .pdf or .docx file first.";
            return;
        }
        docUploadBtn.disabled = true;
        docUploadStatus.textContent = "Uploading...";
        try {
            const formData = new FormData();
            formData.append("file", file);
            const resp = await fetch(`${DOCUMENTS_URL}/upload`, {
                method: "POST",
                body: formData,
            });
            const data = await resp.json();
            if (!resp.ok) {
                throw new Error(data.detail || `HTTP ${resp.status}`);
            }
            docUploadStatus.textContent = `Uploaded: ${data.filename} (${data.total_chunks} chunks)`;
            docFileInput.value = "";
            loadDocuments();
        } catch (err) {
            docUploadStatus.textContent = `Error: ${err.message}`;
        } finally {
            docUploadBtn.disabled = false;
        }
    });
}
