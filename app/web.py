from __future__ import annotations


def page_html() -> str:
    return """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Wormhole Auto Skill Demo</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f6f7f9;
      --panel: #ffffff;
      --text: #17202a;
      --muted: #667085;
      --line: #d9dee7;
      --accent: #246bfe;
      --accent-2: #0f766e;
      --danger: #c2410c;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--text);
      letter-spacing: 0;
    }
    main {
      height: 100vh;
      min-width: 0;
    }
    section.chat {
      height: 100vh;
      display: grid;
      grid-template-rows: auto 1fr auto;
      min-width: 0;
    }
    header {
      border-bottom: 1px solid var(--line);
      background: rgba(255,255,255,.86);
      padding: 14px 18px;
    }
    h1 { font-size: 18px; margin: 0 0 4px; }
    h2 { font-size: 13px; margin: 22px 0 10px; color: var(--muted); text-transform: uppercase; }
    .status, .skill {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px;
      margin-bottom: 10px;
      background: #fbfcfe;
    }
    .row { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
    .small { color: var(--muted); font-size: 12px; line-height: 1.45; }
    .pill {
      display: inline-flex;
      align-items: center;
      min-height: 22px;
      padding: 0 8px;
      border-radius: 999px;
      font-size: 12px;
      background: #e8f1ff;
      color: #1849a9;
      white-space: nowrap;
    }
    button {
      border: 1px solid var(--line);
      background: var(--panel);
      border-radius: 7px;
      min-height: 34px;
      padding: 0 10px;
      cursor: pointer;
    }
    button.primary { background: var(--accent); color: white; border-color: var(--accent); }
    button.danger { color: var(--danger); }
    button.iconish { min-width: 44px; }
    input[type=file] { width: 100%; font-size: 13px; }
    #messages {
      overflow: auto;
      padding: 22px;
    }
    body.chat-empty #messages { display: none; }
    body.chat-empty section.chat {
      grid-template-rows: auto 1fr;
    }
    body.chat-empty .composer {
      align-self: center;
      border-top: 0;
      background: transparent;
      padding-top: 0;
      transform: translateY(-6vh);
    }
    body.chat-empty #chatForm {
      max-width: 820px;
      margin: 0 auto;
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: 0 12px 34px rgba(15, 23, 42, .08);
    }
    .message {
      max-width: 820px;
      margin: 0 auto 14px;
      display: flex;
    }
    .bubble {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px 14px;
      background: var(--panel);
      line-height: 1.6;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
    }
    .user { justify-content: flex-end; }
    .user .bubble { background: #e8f1ff; border-color: #c8ddff; }
    .assistant { justify-content: flex-start; }
    .meta {
      color: var(--accent-2);
      font-size: 12px;
      margin-top: 8px;
      white-space: normal;
    }
    .composer {
      border-top: 1px solid var(--line);
      background: var(--panel);
      padding: 14px 18px;
    }
    form#chatForm {
      display: grid;
      grid-template-columns: auto 1fr auto;
      gap: 10px;
      max-width: 980px;
      margin: 0 auto;
    }
    textarea {
      width: 100%;
      min-height: 44px;
      max-height: 140px;
      resize: vertical;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 11px 12px;
      font: inherit;
    }
    .drawer-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(15, 23, 42, .22);
      opacity: 0;
      pointer-events: none;
      transition: opacity .16s ease;
      z-index: 10;
    }
    .skill-drawer {
      position: fixed;
      top: 0;
      right: 0;
      bottom: 0;
      width: min(390px, 92vw);
      border-left: 1px solid var(--line);
      background: var(--panel);
      padding: 18px;
      overflow: auto;
      transform: translateX(100%);
      transition: transform .18s ease;
      z-index: 11;
      box-shadow: -12px 0 32px rgba(15, 23, 42, .12);
    }
    body.drawer-open .drawer-backdrop {
      opacity: 1;
      pointer-events: auto;
    }
    body.drawer-open .skill-drawer {
      transform: translateX(0);
    }
    @media (max-width: 760px) {
      header { padding: 12px; }
      #messages { padding: 14px; }
      .composer { padding: 10px; }
      form#chatForm { grid-template-columns: auto 1fr auto; }
    }
  </style>
</head>
<body class="chat-empty">
<main>
  <section class="chat">
    <header>
      <div class="row">
        <div>
          <strong>Chat</strong>
          <div class="small">先问普通问题，再上传 skill，再问命中 skill 的问题。</div>
        </div>
        <span class="pill" id="generation">generation -</span>
      </div>
    </header>
    <div id="messages"></div>
    <div class="composer">
      <form id="chatForm">
        <button id="openSkills" class="iconish" type="button" title="Manage skills">Skills</button>
        <textarea id="messageInput" placeholder="输入消息，例如：帮我算一下 37 * 19"></textarea>
        <button class="primary" type="submit">Send</button>
      </form>
    </div>
  </section>
</main>

<div id="drawerBackdrop" class="drawer-backdrop"></div>
<aside id="skillDrawer" class="skill-drawer">
  <div class="row">
    <div>
      <h1>Auto Skill Demo</h1>
      <div class="small">SKILL.md 上传后触发 Worker reload。</div>
    </div>
    <button id="closeSkills" type="button">Close</button>
  </div>

  <h2>Worker</h2>
  <div id="status" class="status small">Loading...</div>
  <div class="row">
    <button onclick="reloadWorker()">Reload</button>
    <span id="reloadState" class="small"></span>
  </div>

  <h2>Upload Skill</h2>
  <div class="small" style="margin-bottom:10px">
    上传 .zip 包。示例包在 <code>dist/demo_skills/</code>，请选择里面的 zip 文件。
  </div>
  <form id="uploadForm">
    <input id="skillFile" type="file" accept=".zip" />
    <div style="height:10px"></div>
    <button class="primary" type="submit">Upload</button>
  </form>
  <div id="demoSkills" class="small" style="margin-top:10px"></div>

  <h2>Installed Skills</h2>
  <div id="skills"></div>
</aside>

<script>
const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const res = await fetch(path, options);
  if (!res.ok) throw new Error(await res.text());
  return await res.json();
}

async function refresh() {
  const [status, skills, demoSkills] = await Promise.all([api('/api/worker'), api('/api/skills'), api('/api/demo-skills')]);
  $('generation').textContent = `generation ${status.generation}`;
  $('status').innerHTML = `
    <div class="row"><strong>${status.status}</strong><span>pid ${status.pid ?? '-'}</span></div>
    <div>port ${status.port ?? '-'}</div>
    <div>skills ${status.loaded_skills.length}</div>
    ${status.last_error ? `<div style="color:#b42318">${status.last_error}</div>` : ''}
  `;
  $('skills').innerHTML = skills.length ? skills.map(skill => `
    <div class="skill">
      <div class="row">
        <strong>${escapeHtml(skill.name)}</strong>
        <button class="danger delete-skill" data-skill="${escapeHtml(skill.name)}">Delete</button>
      </div>
      <div class="small">${escapeHtml(skill.description || 'No description')}</div>
      <div class="small">${skill.has_tools ? 'scripts present' : 'text only'}</div>
    </div>
  `).join('') : '<div class="small">No skills installed.</div>';
  $('demoSkills').innerHTML = demoSkills.length
    ? `Demo zip: ${demoSkills.map(skill => `<code>${escapeHtml(skill)}</code>`).join(', ')}`
    : 'Demo zip not generated yet. Run scripts/package_demo_skills.py.';
}

async function reloadWorker() {
  $('reloadState').textContent = 'reloading...';
  try {
    await api('/api/worker/reload', { method: 'POST' });
    $('reloadState').textContent = 'ready';
    await refresh();
  } catch (err) {
    $('reloadState').textContent = 'failed';
    addMessage('assistant', String(err));
  }
}

async function deleteSkill(name) {
  await api(`/api/skills/${encodeURIComponent(name)}`, { method: 'DELETE' });
  await refresh();
}

$('skills').addEventListener('click', async (event) => {
  const button = event.target.closest('.delete-skill');
  if (!button) return;
  await deleteSkill(button.dataset.skill);
});

$('openSkills').addEventListener('click', () => document.body.classList.add('drawer-open'));
$('closeSkills').addEventListener('click', () => document.body.classList.remove('drawer-open'));
$('drawerBackdrop').addEventListener('click', () => document.body.classList.remove('drawer-open'));

$('uploadForm').addEventListener('submit', async (event) => {
  event.preventDefault();
  const file = $('skillFile').files[0];
  if (!file) return;
  const body = new FormData();
  body.append('file', file);
  $('reloadState').textContent = 'uploading...';
  try {
    await fetch('/api/skills', { method: 'POST', body }).then(async res => {
      if (!res.ok) throw new Error(await res.text());
      return res.json();
    });
    $('skillFile').value = '';
    $('reloadState').textContent = 'ready';
    await refresh();
  } catch (err) {
    $('reloadState').textContent = 'failed';
    addMessage('assistant', String(err));
  }
});

$('chatForm').addEventListener('submit', async (event) => {
  event.preventDefault();
  const message = $('messageInput').value.trim();
  if (!message) return;
  $('messageInput').value = '';
  addMessage('user', message);
  try {
    const data = await api('/api/chat', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ message })
    });
    const meta = [
      data.used_skills?.length ? `Skills: ${data.used_skills.join(', ')}` : '',
      data.tool_calls?.length ? `Tools: ${data.tool_calls.map(t => t.tool).join(', ')}` : '',
      `Worker generation ${data.worker.generation}`
    ].filter(Boolean).join(' · ');
    addMessage('assistant', data.answer, meta);
    await refresh();
  } catch (err) {
    addMessage('assistant', String(err));
  }
});

$('messageInput').addEventListener('keydown', (event) => {
  if (event.key !== 'Enter' || event.shiftKey || event.isComposing) return;
  event.preventDefault();
  $('chatForm').requestSubmit();
});

function addMessage(role, text, meta = '') {
  document.body.classList.remove('chat-empty');
  const el = document.createElement('div');
  el.className = `message ${role}`;
  el.innerHTML = `<div class="bubble">${escapeHtml(text)}${meta ? `<div class="meta">${escapeHtml(meta)}</div>` : ''}</div>`;
  $('messages').appendChild(el);
  $('messages').scrollTop = $('messages').scrollHeight;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
}

refresh();
</script>
</body>
</html>"""
