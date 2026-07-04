/* =========================================================
   HAXH.PI — Production System Connector Engine
   ========================================================= */

const state = {
  view: 'feed',
  identity: null, 
  artifacts: [],
  search: '',
  loadingFeed: true,
  detailArtifact: null,
};

const $ = sel => document.querySelector(sel);
const $main = $('#main');

// Secure Anti-Forgery Validation Tokens Interceptor
function getCSRFToken() {
    const meta = $('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
}

async function requestAPI(url, options = {}) {
    options.headers = {
        ...options.headers,
        'X-CSRFToken': getCSRFToken()
    };
    if (options.body && typeof options.body === 'object' && !(options.body instanceof FormData)) {
        options.headers['Content-Type'] = 'application/json';
        options.body = JSON.stringify(options.body);
    }
    const res = await fetch(url, options);
    if (res.status === 401) {
        openIdentityModal();
        throw new Error("Authorization verification exception.");
    }
    return res.json();
}

async function loadIdentity() {
    try {
        const data = await requestAPI('/api/auth/session');
        if (data.authenticated) {
            state.identity = { name: data.username };
        } else {
            state.identity = null;
        }
        renderIdentityPill();
    } catch(e) {
        state.identity = null;
        renderIdentityPill();
    }
}

function renderIdentityPill() {
  const el = $('#identityPill');
  if(state.identity){
    el.innerHTML = `<span class="avatar">${state.identity.name[0].toUpperCase()}</span><span>@${state.identity.name}</span>`;
  } else {
    el.innerHTML = `<span class="avatar">?</span><span>Login / Join</span>`;
  }
  el.onclick = openIdentityModal;
}

function openIdentityModal() {
  openModal(`
    <div class="modal-head"><h2>Access Portal</h2><button class="modal-close" data-close>✕</button></div>
    <div class="modal-body">
      <div class="field"><label>Identity Token (Username/Email)</label><input type="text" id="authIdentity"></div>
      <div class="field"><label>Security Phrase</label><input type="password" id="authPassword"></div>
      <div style="display:flex; gap:10px; margin-top:14px;">
         <button class="btn btn-primary" id="loginSubmitBtn">Authenticate</button>
         <button class="btn btn-ghost" id="registerSubmitBtn">Register Access</button>
      </div>
    </div>
  `);
  
  $('#loginSubmitBtn').onclick = async () => {
      const data = await requestAPI('/api/auth/login', {
          body: { identity: $('#authIdentity').value, password: $('#authPassword').value }
      });
      if (data.success) { location.reload(); } else { alert(data.message); }
  };

  $('#registerSubmitBtn').onclick = async () => {
      const data = await requestAPI('/api/auth/register', {
          body: { username: $('#authIdentity').value, email: `${$('#authIdentity').value}@haxhpi.io`, password: $('#authPassword').value }
      });
      if (data.success) { location.reload(); } else { alert(data.message); }
  };
}

async function loadFeed() {
  state.loadingFeed = true;
  const list = await requestAPI(`/api/posts?view=${state.view}&search=${encodeURIComponent(state.search)}`);
  state.artifacts = list;
  state.loadingFeed = false;
  render();
}

async function toggleLike(id) {
  try {
      const data = await requestAPI(`/api/posts/${id}/like`, { method: 'POST' });
      if(data.success) {
          loadFeed();
      }
  } catch(e) { console.error(e); }
}

async function runOptimizer() {
  const raw = $('#rawPromptInput').value.trim();
  if(!raw) return;
  const btn = $('#optimizeBtn');
  btn.disabled = true; btn.innerHTML = '<span class="spinner"></span> Matrix Processing...';
  
  const parsed = await requestAPI('/api/ai/optimize', { body: { prompt: raw } });
  
  $('#optimizerResult').innerHTML = `
    <div class="ai-result">
      <div class="lbl">Optimized Prompt Nexus Output</div>
      <div class="promptbox mono" style="-webkit-line-clamp:unset;">${parsed.optimizedPrompt}</div>
      <div style="margin-top:12px;" class="lbl">Modifications Applied</div>
      <p style="font-size:12.5px;color:#dfe4ee;margin:4px 0 0;">${parsed.modificationsApplied}</p>
      <div style="margin-top:14px;display:flex;gap:8px;">
        <button class="btn btn-ghost btn-sm" id="copyOptimized">Copy</button>
      </div>
    </div>
  `;
  btn.disabled = false; btn.innerHTML = '✨ Optimize prompt';
}

// Ensure execution hooks mirror UI actions gracefully.