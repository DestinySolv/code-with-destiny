window.CWD = {
  user: null,
  csrfToken: null,
  siteConfig: null,

  esc(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  },

  formatBytes(bytes) {
    if (!bytes) return '—';
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  },

  toast(msg, isError = false) {
    const c = document.getElementById('toast-container');
    if (!c) return;
    const el = document.createElement('div');
    el.className = 'toast' + (isError ? ' error' : '');
    el.textContent = msg;
    c.appendChild(el);
    setTimeout(() => el.remove(), 3500);
  },

  async api(path, opts = {}) {
    const headers = Object.assign({}, opts.headers || {});
    if (opts.body && !(opts.body instanceof FormData) && !headers['Content-Type']) {
      headers['Content-Type'] = 'application/json';
    }
    if (this.csrfToken && opts.method && opts.method !== 'GET') {
      headers['X-CSRF-Token'] = this.csrfToken;
    }
    const res = await fetch(path, {
      credentials: 'same-origin',
      ...opts,
      headers,
      body: opts.body && !(opts.body instanceof FormData) && typeof opts.body !== 'string'
        ? JSON.stringify(opts.body)
        : opts.body,
    });
    const isJson = (res.headers.get('content-type') || '').includes('application/json');
    const data = isJson ? await res.json() : await res.text();
    if (!res.ok) {
      const msg = (data && data.detail) || (typeof data === 'string' && data) || `Request failed (${res.status})`;
      throw new Error(msg);
    }
    return data;
  },

  async refreshAuth() {
    try {
      const data = await this.api('/api/auth/me');
      this.user = data.authenticated ? data.user : null;
      this.csrfToken = this.user ? this.user.csrf_token : null;
    } catch {
      this.user = null;
      this.csrfToken = null;
    }
    this.renderAuthNav();
  },

  renderAuthNav() {
    const slot = document.getElementById('auth-nav-slot');
    if (!slot) return;
    if (this.user) {
      const isAdmin = ['super_admin', 'content_admin', 'moderator'].includes(this.user.role);
      slot.innerHTML = `
        <a href="/dashboard" data-link class="btn btn-sm">Dashboard</a>
        ${isAdmin ? '<a href="/admin" data-link class="btn btn-sm btn-primary">Admin</a>' : ''}
      `;
    } else {
      slot.innerHTML = `<a href="/login" data-link class="btn btn-sm btn-primary">Sign In</a>`;
    }
  },
};
