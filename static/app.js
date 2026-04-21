// ─── State ────────────────────────────────────────────────────────────────────
const STORAGE_KEY = 'docqa_threads';
let threads = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
let activeId = null;
let isStreaming = false;

// ─── Persistence ──────────────────────────────────────────────────────────────
function save() { localStorage.setItem(STORAGE_KEY, JSON.stringify(threads)); }

function getThread(id) { return threads.find(t => t.id === id); }

function newThread() {
  const id = 'thread_' + Date.now();
  threads.unshift({ id, title: 'New chat', messages: [] });
  save();
  setActive(id);
  renderSidebar();
}

function setActive(id) {
  activeId = id;
  renderSidebar();
  renderMessages();
  const t = getThread(id);
  document.getElementById('chat-title').textContent = t ? t.title : 'New chat';
}

function deleteThread(id, e) {
  e.stopPropagation();
  threads = threads.filter(t => t.id !== id);
  save();
  if (activeId === id) {
    activeId = threads.length ? threads[0].id : null;
  }
  renderSidebar();
  if (activeId) setActive(activeId);
  else {
    renderMessages();
    document.getElementById('chat-title').textContent = 'New chat';
  }
}

function clearAllChats() {
  if (!confirm('Clear all chat history? This cannot be undone.')) return;
  threads = [];
  activeId = null;
  save();
  renderSidebar();
  renderMessages();
  document.getElementById('chat-title').textContent = 'New chat';
}

// ─── Sidebar ──────────────────────────────────────────────────────────────────
function renderSidebar() {
  const list = document.getElementById('thread-list');
  if (!threads.length) {
    list.innerHTML = '<div style="padding:12px;font-size:.8rem;color:var(--text-muted);text-align:center;">No chats yet</div>';
    return;
  }
  list.innerHTML = threads.map(t => `
    <div class="thread-item ${t.id === activeId ? 'active' : ''}" onclick="setActive('${t.id}')">
      <span>${esc(t.title)}</span>
      <span class="thread-del" onclick="deleteThread('${t.id}', event)" title="Delete">✕</span>
    </div>`).join('');
}

// ─── Messages ─────────────────────────────────────────────────────────────────
function renderMessages() {
  const container = document.getElementById('messages');
  const t = getThread(activeId);
  if (!t || !t.messages.length) {
    container.innerHTML = `
      <div id="empty-state">
        <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
        </svg>
        <p>Ask a question about your documents</p>
      </div>`;
    return;
  }
  container.innerHTML = t.messages.map(renderMsg).join('');
  scrollBottom();
}

function renderMsg(m) {
  const isUser = m.role === 'user';
  const avatar = isUser
    ? `<div class="avatar user">U</div>`
    : `<div class="avatar ai">AI</div>`;
  const sourcesHtml = (!isUser && m.sources && m.sources.length) ? `
    <div class="sources-bar">
      <strong>Sources:</strong>
      ${m.sources.map(s => `<span class="source-tag" title="score: ${(s.score || 0).toFixed(3)}">${esc(s.title)}</span>`).join('')}
    </div>` : '';
  return `
    <div class="msg-row ${m.role}">
      ${!isUser ? avatar : ''}
      <div>
        <div class="bubble">${esc(m.content)}</div>
        ${sourcesHtml}
      </div>
      ${isUser ? avatar : ''}
    </div>`;
}

function appendMsg(msg) {
  const t = getThread(activeId);
  if (!t) return;
  t.messages.push(msg);
  if (t.messages.length === 1 && msg.role === 'user') {
    t.title = msg.content.slice(0, 40) + (msg.content.length > 40 ? '…' : '');
    document.getElementById('chat-title').textContent = t.title;
    renderSidebar();
  }
  save();
  const container = document.getElementById('messages');
  const empty = document.getElementById('empty-state');
  if (empty) empty.remove();
  const div = document.createElement('div');
  div.innerHTML = renderMsg(msg);
  container.appendChild(div.firstElementChild);
  scrollBottom();
}

function scrollBottom() {
  const c = document.getElementById('messages');
  c.scrollTop = c.scrollHeight;
}

function esc(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

// ─── Send Message ─────────────────────────────────────────────────────────────
async function sendMessage() {
  const question = document.getElementById('question').value.trim();
  if (!question || isStreaming) return;

  if (!activeId) newThread();

  appendMsg({ role: 'user', content: question });
  document.getElementById('question').value = '';
  autoResize(document.getElementById('question'));

  const container = document.getElementById('messages');
  const typingId = 'typing_' + Date.now();
  container.insertAdjacentHTML('beforeend', `
    <div class="msg-row assistant" id="${typingId}">
      <div class="avatar ai">AI</div>
      <div class="bubble typing-bubble">
        <span class="typing-dot"></span><span class="typing-dot"></span><span class="typing-dot"></span>
      </div>
    </div>`);
  scrollBottom();

  isStreaming = true;
  document.getElementById('sendBtn').disabled = true;

  let answer = '';
  let sources = [];

  try {
    const res = await apiFetch('/query/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    });

    const typing = document.getElementById(typingId);
    const bubble = typing ? typing.querySelector('.bubble') : null;
    if (bubble) bubble.textContent = '';

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buf = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const parts = buf.split('\n\n');
      buf = parts.pop();
      for (const part of parts) {
        if (!part.startsWith('data: ')) continue;
        const evt = JSON.parse(part.slice(6));
        if (evt.type === 'sources') sources = evt.sources;
        if (evt.type === 'token') {
          answer += evt.content;
          if (bubble) bubble.textContent = answer;
          scrollBottom();
        }
        if (evt.type === 'error' && bubble) {
          bubble.textContent = '⚠ ' + evt.detail;
        }
      }
    }

    document.getElementById(typingId)?.remove();
    appendMsg({ role: 'assistant', content: answer, sources });

  } catch (err) {
    document.getElementById(typingId)?.remove();
    appendMsg({ role: 'assistant', content: '⚠ Request failed: ' + err.message, sources: [] });
  } finally {
    isStreaming = false;
    document.getElementById('sendBtn').disabled = false;
  }
}

// ─── Input helpers ────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  const qa = document.getElementById('question');
  qa.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
  });
  qa.addEventListener('input', () => autoResize(qa));

  renderSidebar();
  if (threads.length) setActive(threads[0].id);
});

function autoResize(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 160) + 'px';
}

// ─── API helper ───────────────────────────────────────────────────────────────
function apiFetch(path, opts = {}) {
  return fetch(path, {
    ...opts,
    headers: { 'X-API-Key': 'secret-api-key', ...(opts.headers || {}) },
  });
}

// ─── Tabs ─────────────────────────────────────────────────────────────────────
function switchTab(name) {
  document.querySelectorAll('.tab-btn').forEach((b, i) => {
    b.classList.toggle('active', ['ingest', 'upload', 'docs'][i] === name);
  });
  document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
  if (name === 'docs') loadDocs();
}

// ─── Ingest ───────────────────────────────────────────────────────────────────
async function ingestDoc() {
  const title = document.getElementById('docTitle').value.trim();
  const content = document.getElementById('docContent').value.trim();
  const el = document.getElementById('ingestStatus');
  if (!title || !content) { setStatus(el, 'Title and content are required.', 'err'); return; }
  setStatus(el, 'Indexing…', '');
  const res = await apiFetch('/documents', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ documents: [{ title, content }] }),
  });
  const data = await res.json();
  if (res.ok) {
    setStatus(el, `✓ Indexed "${data[0].title}" (${data[0].chunk_count} chunks)`, 'ok');
    document.getElementById('docTitle').value = '';
    document.getElementById('docContent').value = '';
  } else {
    setStatus(el, '✗ ' + data.detail, 'err');
  }
}

// ─── Upload ───────────────────────────────────────────────────────────────────
let selectedFile = null;

function handleFileSelect(e) { setFile(e.target.files[0]); }

function handleDrop(e) {
  e.preventDefault();
  document.getElementById('upload-drop').classList.remove('drag');
  setFile(e.dataTransfer.files[0]);
}

function setFile(f) {
  selectedFile = f;
  document.getElementById('dropLabel').textContent = f ? f.name : 'Drop file or click to browse';
}

async function uploadFile() {
  const title = document.getElementById('fileTitle').value.trim();
  const el = document.getElementById('uploadStatus');
  if (!title || !selectedFile) { setStatus(el, 'Title and file are required.', 'err'); return; }
  setStatus(el, 'Uploading…', '');
  const form = new FormData();
  form.append('file', selectedFile);
  form.append('title', title);
  const res = await apiFetch('/documents/upload', { method: 'POST', body: form });
  const data = await res.json();
  if (res.ok) {
    setStatus(el, `✓ Uploaded "${data.title}" (${data.chunk_count} chunks)`, 'ok');
    document.getElementById('fileTitle').value = '';
    selectedFile = null;
    document.getElementById('dropLabel').textContent = 'Drop file or click to browse';
    document.getElementById('fileInput').value = '';
  } else {
    setStatus(el, '✗ ' + data.detail, 'err');
  }
}

// ─── Docs list ────────────────────────────────────────────────────────────────
async function loadDocs() {
  const res = await apiFetch('/documents');
  const data = await res.json();
  const el = document.getElementById('docList');
  if (!res.ok || !data.total) {
    el.innerHTML = '<div class="empty-docs">No documents indexed yet.</div>';
    return;
  }
  el.innerHTML = data.documents.map(d => `
    <div class="doc-card">
      <div class="doc-card-info">
        <div class="doc-card-title">${esc(d.title)}</div>
        <div class="doc-card-meta">${d.chunk_count} chunks</div>
      </div>
      <button class="doc-del" onclick="deleteDoc('${d.doc_id}')" title="Delete">🗑</button>
    </div>`).join('');
}

async function deleteDoc(id) {
  if (!confirm('Delete this document?')) return;
  await apiFetch('/documents/' + id, { method: 'DELETE' });
  loadDocs();
}

function setStatus(el, msg, type) {
  el.textContent = msg;
  el.className = 'status-msg' + (type ? ' ' + type : '');
}
