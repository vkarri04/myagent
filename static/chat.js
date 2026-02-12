const messagesEl = document.getElementById("messages");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const fileInput = document.getElementById("fileInput");

let sessionId = null;

// ── Markdown-lite renderer ───────────────────────────────────────

function renderMarkdown(text) {
    // Escape HTML
    let html = text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");

    // Tables: detect lines starting with |
    html = html.replace(/((?:^\|.+\|$\n?)+)/gm, (table) => {
        const rows = table.trim().split("\n").filter(r => r.trim());
        // Remove separator rows (|---|---|)
        const dataRows = rows.filter(r => !/^\|\s*[-:]+/.test(r));
        if (dataRows.length === 0) return table;

        let tableHtml = "<table>";
        dataRows.forEach((row, i) => {
            const cells = row.split("|").filter(c => c.trim() !== "");
            const tag = i === 0 ? "th" : "td";
            tableHtml += "<tr>" + cells.map(c => `<${tag}>${c.trim()}</${tag}>`).join("") + "</tr>";
        });
        tableHtml += "</table>";
        return tableHtml;
    });

    // Bold: **text**
    html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");

    // Links: [text](url)
    html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');

    // Line breaks to paragraphs
    html = html
        .split(/\n{2,}/)
        .map(p => `<p>${p.replace(/\n/g, "<br>")}</p>`)
        .join("");

    return html;
}

// ── Message rendering ────────────────────────────────────────────

function addMessage(text, sender) {
    const msg = document.createElement("div");
    msg.className = `message ${sender}`;

    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = sender === "bot" ? "K" : "U";

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.innerHTML = renderMarkdown(text);

    msg.appendChild(avatar);
    msg.appendChild(bubble);
    messagesEl.appendChild(msg);
    scrollToBottom();
}

function addTypingIndicator() {
    const msg = document.createElement("div");
    msg.className = "message bot";
    msg.id = "typing";

    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = "K";

    const bubble = document.createElement("div");
    bubble.className = "bubble typing-indicator";
    bubble.innerHTML = "<span></span><span></span><span></span>";

    msg.appendChild(avatar);
    msg.appendChild(bubble);
    messagesEl.appendChild(msg);
    scrollToBottom();
}

function removeTypingIndicator() {
    const el = document.getElementById("typing");
    if (el) el.remove();
}

function scrollToBottom() {
    const container = document.getElementById("chatContainer");
    container.scrollTop = container.scrollHeight;
}

// ── API calls ────────────────────────────────────────────────────

async function initSession() {
    try {
        const res = await fetch("/api/session", { method: "POST" });
        const data = await res.json();
        sessionId = data.session_id;
        addMessage(data.message, "bot");
    } catch (err) {
        addMessage("Failed to connect to the server. Please refresh the page.", "bot");
    }
}

async function sendMessage(text) {
    if (!text.trim() || !sessionId) return;

    addMessage(text, "user");
    messageInput.value = "";
    sendBtn.disabled = true;
    addTypingIndicator();

    try {
        const res = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ session_id: sessionId, message: text }),
        });
        const data = await res.json();
        removeTypingIndicator();

        if (data.error) {
            addMessage(`Error: ${data.error}`, "bot");
        } else {
            addMessage(data.response, "bot");
        }
    } catch (err) {
        removeTypingIndicator();
        addMessage("Something went wrong. Please try again.", "bot");
    } finally {
        sendBtn.disabled = false;
        messageInput.focus();
    }
}

async function uploadFile(file) {
    if (!sessionId) return;

    addMessage(`Uploading resume: ${file.name}`, "user");
    addTypingIndicator();
    sendBtn.disabled = true;

    const form = new FormData();
    form.append("session_id", sessionId);
    form.append("file", file);

    try {
        const res = await fetch("/api/upload", {
            method: "POST",
            body: form,
        });
        const data = await res.json();
        removeTypingIndicator();

        if (data.error) {
            addMessage(`Error: ${data.error}`, "bot");
        } else {
            addMessage(data.response, "bot");
        }
    } catch (err) {
        removeTypingIndicator();
        addMessage("Failed to upload file. Please try again.", "bot");
    } finally {
        sendBtn.disabled = false;
        fileInput.value = "";
        messageInput.focus();
    }
}

// ── Event listeners ──────────────────────────────────────────────

sendBtn.addEventListener("click", () => sendMessage(messageInput.value));

messageInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendMessage(messageInput.value);
    }
});

fileInput.addEventListener("change", () => {
    if (fileInput.files.length > 0) {
        uploadFile(fileInput.files[0]);
    }
});

// ── Init ─────────────────────────────────────────────────────────

initSession();
