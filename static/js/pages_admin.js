window.PagesAdmin = {
  async dashboard(el) {
    if (!CWD.user || !['super_admin', 'content_admin', 'moderator'].includes(CWD.user.role)) {
      el.innerHTML = `<section class="section"><div class="container"><div class="card"><h2>Administrator Access Required</h2><p class="muted">Sign in with an authorized administrator account to view this dashboard.</p><a href="/login" data-link class="btn btn-primary btn-sm">Sign In</a></div></div></section>`;
      return;
    }

    el.innerHTML = `
      <section class="section">
        <div class="container">
          <div class="row-between">
            <div>
              <h1>Admin Dashboard</h1>
              <p class="muted small">Complete control over Code With Destiny content, users, premium permissions, and platform settings.</p>
            </div>
            <div class="row gap-sm">
              <select id="admin-period" class="input" style="max-width:150px">
                <option value="today">Today</option>
                <option value="7d">Last 7 days</option>
                <option value="30d" selected>Last 30 days</option>
                <option value="90d">Last 90 days</option>
                <option value="all">All time</option>
              </select>
            </div>
          </div>

          <div class="tabs mt-2" id="admin-tabs">
            <button class="tab-btn active" data-tab="overview">Overview &amp; Analytics</button>
            <button class="tab-btn" data-tab="cms">Upload &amp; Resources</button>
            <button class="tab-btn" data-tab="create">Create Course / Post</button>
            <button class="tab-btn" data-tab="users">Users &amp; Premium</button>
            <button class="tab-btn" data-tab="settings">Settings &amp; Audit</button>
          </div>
          <div id="admin-panel"></div>
        </div>
      </section>
    `;

    let activeTab = 'overview';
    const renderTab = async () => {
      const panel = document.getElementById('admin-panel');
      const period = document.getElementById('admin-period').value;
      if (activeTab === 'overview') return this.renderOverview(panel, period);
      if (activeTab === 'cms') return this.renderCMS(panel);
      if (activeTab === 'create') return this.renderCreate(panel);
      if (activeTab === 'users') return this.renderUsers(panel);
      if (activeTab === 'settings') return this.renderSettings(panel);
    };

    document.getElementById('admin-period').addEventListener('change', renderTab);
    el.querySelectorAll('#admin-tabs .tab-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        el.querySelectorAll('#admin-tabs .tab-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        activeTab = btn.dataset.tab;
        renderTab();
      });
    });
    renderTab();
  },

  async renderOverview(panel, period) {
    const data = await CWD.api(`/api/admin/overview?period=${period}`);
    const m = data.metrics;
    const esc = CWD.esc;
    const maxV = Math.max(1, ...data.daily_views.map(d => d.views));
    const bars = data.daily_views.length
      ? data.daily_views.map(d => {
          const pct = Math.max(6, Math.round((d.views / maxV) * 100));
          return `<div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:4px">
            <div style="width:100%;max-width:34px;height:${pct}px;background:linear-gradient(180deg,#6366f1,#10b981);border-radius:6px 6px 0 0" title="${esc(d.day)}: ${d.views} views"></div>
            <span class="muted" style="font-size:.68rem">${esc(d.day.slice(5))}</span>
          </div>`;
        }).join('')
      : '<p class="muted small">No pageviews recorded in this range yet.</p>';

    panel.innerHTML = `
      <div class="grid grid-4">
        <div class="card stat-card"><div class="stat-value">${m.total_visitors}</div><div class="stat-label">Visitors (${esc(period)})</div></div>
        <div class="card stat-card"><div class="stat-value">${m.unique_visitors}</div><div class="stat-label">Unique Visitors</div></div>
        <div class="card stat-card"><div class="stat-value">${m.registered_users}</div><div class="stat-label">Registered Users</div></div>
        <div class="card stat-card"><div class="stat-value">${m.premium_users}</div><div class="stat-label">Active Premium Users</div></div>
        <div class="card stat-card"><div class="stat-value">${m.total_downloads}</div><div class="stat-label">Total Downloads</div></div>
        <div class="card stat-card"><div class="stat-value">${m.total_courses}</div><div class="stat-label">Courses</div></div>
        <div class="card stat-card"><div class="stat-value">${m.total_resources}</div><div class="stat-label">Resources</div></div>
        <div class="card stat-card"><div class="stat-value">${m.newsletter_subscribers}</div><div class="stat-label">Newsletter Subscribers</div></div>
      </div>

      <div class="card mt-2">
        <h3>Traffic Trend (${esc(period)})</h3>
        <div style="display:flex;align-items:flex-end;gap:8px;min-height:125px;padding-top:1rem">${bars}</div>
      </div>

      <div class="grid grid-2 mt-2">
        <div class="card">
          <h3>Popular Resources</h3>
          ${data.popular_resources.map(r => `<div class="row-between" style="border-top:1px solid var(--border);padding:.5rem 0"><span class="small">${esc(r.title)} <span class="badge ${r.access_level==='PREMIUM'?'badge-premium':'badge-free'}">${esc(r.access_level)}</span></span><strong class="small">${r.download_count} dl</strong></div>`).join('')}
        </div>
        <div class="card">
          <h3>Popular Courses</h3>
          ${data.popular_courses.map(c => `<div class="row-between" style="border-top:1px solid var(--border);padding:.5rem 0"><span class="small">${esc(c.title)}</span><strong class="small">${c.enrollments} enrolled</strong></div>`).join('')}
        </div>
      </div>
    `;
  },

  async renderCMS(panel) {
    const list = await CWD.api('/api/admin/resources-all');
    const esc = CWD.esc;
    panel.innerHTML = `
      <div class="card">
        <h3>Upload New Educational Resource</h3>
        <p class="muted small">Workflow: UPLOAD → ADD DETAILS → SELECT ACCESS → PUBLISH</p>
        <form id="upload-res-form" class="mt-2">
          <div class="grid grid-2">
            <div class="form-group"><label>Title</label><input name="title" class="input" required /></div>
            <div class="form-group"><label>Pillar</label>
              <select name="pillar" class="input"><option value="programming">Programming</option><option value="ai">AI</option><option value="cybersecurity">Cybersecurity</option></select>
            </div>
            <div class="form-group"><label>Resource Type</label>
              <select name="resource_type" class="input"><option value="notes">Notes</option><option value="cheat_sheet">Cheat Sheet</option><option value="study_guide">Study Guide</option><option value="exercise">Exercise</option><option value="tutorial">Tutorial</option></select>
            </div>
            <div class="form-group"><label>Access Tier</label>
              <select name="access_level" class="input"><option value="FREE">FREE</option><option value="PREMIUM">PREMIUM (protected)</option></select>
            </div>
            <div class="form-group"><label>Difficulty</label>
              <select name="difficulty" class="input"><option>Beginner</option><option>Intermediate</option><option>Advanced</option></select>
            </div>
            <div class="form-group"><label>Tags (comma separated)</label><input name="tags" class="input" placeholder="python, loops, notes" /></div>
          </div>
          <div class="form-group"><label>Description</label><textarea name="description" class="input" required></textarea></div>
          <div class="form-group"><label>File (PDF, MD, TXT, PY, JS, ZIP, etc.)</label><input type="file" name="file" class="input" required /></div>
          <button class="btn btn-primary" type="submit">Upload &amp; Publish</button>
        </form>
      </div>

      <div class="card mt-2">
        <h3>Manage Existing Resources</h3>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Title</th><th>Pillar</th><th>Type</th><th>Access</th><th>Downloads</th><th>Actions</th></tr></thead>
            <tbody>
              ${list.map(r => `
                <tr>
                  <td>${esc(r.title)}</td>
                  <td>${esc(r.pillar)}</td>
                  <td>${esc(r.resource_type)}</td>
                  <td><span class="badge ${r.access_level==='PREMIUM'?'badge-premium':'badge-free'}">${esc(r.access_level)}</span></td>
                  <td>${r.download_count}</td>
                  <td class="row gap-sm">
                    <button class="btn btn-sm" data-toggle-access="${r.id}" data-cur="${r.access_level}">Switch to ${r.access_level==='PREMIUM'?'FREE':'PREMIUM'}</button>
                    <button class="btn btn-sm btn-danger" data-del-res="${r.id}">Delete</button>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    `;

    document.getElementById('upload-res-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      try {
        const res = await CWD.api('/api/admin/resources/upload', { method: 'POST', body: fd });
        CWD.toast(res.message);
        this.renderCMS(panel);
      } catch (err) { CWD.toast(err.message, true); }
    });
    panel.querySelectorAll('[data-toggle-access]').forEach(btn => {
      btn.addEventListener('click', async () => {
        const next = btn.dataset.cur === 'PREMIUM' ? 'FREE' : 'PREMIUM';
        try {
          await CWD.api(`/api/admin/resources/${btn.dataset.toggleAccess}`, { method: 'PATCH', body: { access_level: next } });
          CWD.toast(`Updated access to ${next}`);
          this.renderCMS(panel);
        } catch (err) { CWD.toast(err.message, true); }
      });
    });
    panel.querySelectorAll('[data-del-res]').forEach(btn => {
      btn.addEventListener('click', async () => {
        if (!confirm('Delete this resource permanently?')) return;
        try {
          await CWD.api(`/api/admin/resources/${btn.dataset.delRes}`, { method: 'DELETE' });
          CWD.toast('Resource deleted.');
          this.renderCMS(panel);
        } catch (err) { CWD.toast(err.message, true); }
      });
    });
  },

  renderCreate(panel) {
    panel.innerHTML = `
      <div class="grid grid-2">
        <div class="card">
          <h3>Create New Course</h3>
          <form id="create-course-form">
            <div class="form-group"><label>Title</label><input id="cc-title" class="input" required /></div>
            <div class="form-group"><label>Pillar</label><select id="cc-pillar" class="input"><option value="programming">Programming</option><option value="ai">AI</option><option value="cybersecurity">Cybersecurity</option></select></div>
            <div class="form-group"><label>Access Level</label><select id="cc-access" class="input"><option value="FREE">FREE</option><option value="PREMIUM">PREMIUM</option></select></div>
            <div class="form-group"><label>Description</label><textarea id="cc-desc" class="input" required></textarea></div>
            <button class="btn btn-primary btn-sm" type="submit">Create Course</button>
          </form>
        </div>
        <div class="card">
          <h3>Publish Announcement</h3>
          <form id="create-ann-form">
            <div class="form-group"><label>Title</label><input id="an-title" class="input" required /></div>
            <div class="form-group"><label>Message</label><textarea id="an-msg" class="input" required></textarea></div>
            <button class="btn btn-primary btn-sm" type="submit">Publish Announcement</button>
          </form>
          <h3 class="mt-3">Add Category</h3>
          <form id="create-cat-form" class="row gap-sm">
            <select id="cat-pillar" class="input" style="max-width:150px"><option value="programming">Programming</option><option value="ai">AI</option><option value="cybersecurity">Cybersecurity</option></select>
            <input id="cat-name" class="input" placeholder="e.g. Rust" required />
            <button class="btn btn-sm btn-primary" type="submit">Add</button>
          </form>
        </div>
      </div>
      <div class="card mt-2">
        <h3>Publish Blog Article</h3>
        <form id="create-blog-form">
          <div class="grid grid-2">
            <div class="form-group"><label>Title</label><input id="bl-title" class="input" required /></div>
            <div class="form-group"><label>Pillar</label><select id="bl-pillar" class="input"><option value="general">General</option><option value="programming">Programming</option><option value="ai">AI</option><option value="cybersecurity">Cybersecurity</option></select></div>
          </div>
          <div class="form-group"><label>Summary</label><input id="bl-sum" class="input" required /></div>
          <div class="form-group"><label>Content</label><textarea id="bl-body" class="input" required></textarea></div>
          <button class="btn btn-primary btn-sm" type="submit">Publish Article</button>
        </form>
      </div>
    `;

    document.getElementById('create-course-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await CWD.api('/api/admin/courses', { method: 'POST', body: { title: document.getElementById('cc-title').value, pillar: document.getElementById('cc-pillar').value, access_level: document.getElementById('cc-access').value, description: document.getElementById('cc-desc').value } });
        CWD.toast('Course created.'); e.target.reset();
      } catch (err) { CWD.toast(err.message, true); }
    });
    document.getElementById('create-ann-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await CWD.api('/api/admin/announcements', { method: 'POST', body: { title: document.getElementById('an-title').value, message: document.getElementById('an-msg').value } });
        CWD.toast('Announcement published.'); e.target.reset();
      } catch (err) { CWD.toast(err.message, true); }
    });
    document.getElementById('create-cat-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await CWD.api('/api/admin/categories', { method: 'POST', body: { pillar: document.getElementById('cat-pillar').value, name: document.getElementById('cat-name').value } });
        CWD.toast('Category added.'); e.target.reset();
      } catch (err) { CWD.toast(err.message, true); }
    });
    document.getElementById('create-blog-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await CWD.api('/api/admin/blog', { method: 'POST', body: { title: document.getElementById('bl-title').value, pillar: document.getElementById('bl-pillar').value, summary: document.getElementById('bl-sum').value, content_markdown: document.getElementById('bl-body').value } });
        CWD.toast('Article published.'); e.target.reset();
      } catch (err) { CWD.toast(err.message, true); }
    });
  },

  async renderUsers(panel) {
    panel.innerHTML = `
      <div class="card">
        <div class="row-between">
          <h3>Users &amp; Premium Access Management</h3>
          <div class="row gap-sm">
            <input id="u-search" class="input" placeholder="Search username or email..." style="max-width:240px" />
            <button class="btn btn-sm btn-primary" id="u-search-btn">Search</button>
          </div>
        </div>
        <div id="users-table" class="table-wrap mt-2"></div>
      </div>
    `;
    const load = async () => {
      const q = document.getElementById('u-search').value.trim();
      const users = await CWD.api('/api/admin/users' + (q ? `?q=${encodeURIComponent(q)}` : ''));
      const esc = CWD.esc;
      document.getElementById('users-table').innerHTML = `
        <table>
          <thead><tr><th>Username</th><th>Email</th><th>Role</th><th>Premium</th><th>Expires</th><th>Actions</th></tr></thead>
          <tbody>
            ${users.map(u => `
              <tr>
                <td><strong>${esc(u.username)}</strong></td>
                <td>${esc(u.email)}</td>
                <td>${esc(u.role)}</td>
                <td><span class="badge ${u.premium_status==='ACTIVE'?'badge-premium':'badge-free'}">${esc(u.premium_status)}</span></td>
                <td class="small muted">${u.premium_expires_at ? esc(u.premium_expires_at.slice(0,10)) : (u.premium_status==='ACTIVE'?'Never':'—')}</td>
                <td class="row gap-sm">
                  <button class="btn btn-sm btn-primary" data-grant-prem="${u.id}">Grant Premium</button>
                  ${u.premium_status==='ACTIVE' ? `<button class="btn btn-sm btn-danger" data-revoke-prem="${u.id}">Revoke</button>` : ''}
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      `;
      panel.querySelectorAll('[data-grant-prem]').forEach(btn => {
        btn.addEventListener('click', async () => {
          const exp = prompt('Optional expiration date (YYYY-MM-DDT23:59:59Z) or leave blank for Never:', '');
          if (exp === null) return;
          try {
            const res = await CWD.api(`/api/admin/users/${btn.dataset.grantPrem}/premium`, { method: 'POST', body: { expires_at: exp.trim() || null } });
            CWD.toast(res.message); load();
          } catch (err) { CWD.toast(err.message, true); }
        });
      });
      panel.querySelectorAll('[data-revoke-prem]').forEach(btn => {
        btn.addEventListener('click', async () => {
          try {
            const res = await CWD.api(`/api/admin/users/${btn.dataset.revokePrem}/premium`, { method: 'DELETE' });
            CWD.toast(res.message); load();
          } catch (err) { CWD.toast(err.message, true); }
        });
      });
    };
    document.getElementById('u-search-btn').addEventListener('click', load);
    load();
  },

  async renderSettings(panel) {
    const [cfg, overview] = await Promise.all([CWD.api('/api/site-config'), CWD.api('/api/admin/overview?period=all')]);
    const s = cfg.settings || {};
    const esc = CWD.esc;
    panel.innerHTML = `
      <div class="grid grid-2">
        <div class="card">
          <h3>Platform Settings</h3>
          <form id="settings-form">
            <div class="form-group"><label>Site Name</label><input id="st-name" class="input" value="${esc(s.site_name || '')}" /></div>
            <div class="form-group"><label>Tagline</label><input id="st-tag" class="input" value="${esc(s.tagline || '')}" /></div>
            <div class="form-group"><label>Contact Email</label><input id="st-email" class="input" value="${esc(s.contact_email || '')}" /></div>
            <div class="form-group"><label>Instagram URL</label><input id="st-ig" class="input" value="${esc(s.social_instagram || '')}" /></div>
            <div class="form-group"><label>TikTok URL</label><input id="st-tt" class="input" value="${esc(s.social_tiktok || '')}" /></div>
            <div class="form-group"><label>Facebook URL</label><input id="st-fb" class="input" value="${esc(s.social_facebook || '')}" /></div>
            <button class="btn btn-primary btn-sm" type="submit">Save Settings</button>
          </form>
        </div>
        <div class="card">
          <h3>Recent Admin Audit Log</h3>
          ${overview.recent_actions.map(a => `<div style="border-top:1px solid var(--border);padding:.5rem 0" class="small"><strong>${esc(a.action)}</strong> by ${esc(a.admin_username || 'system')} <div class="muted">${esc(a.details)} · ${esc(a.created_at.slice(0,19))}</div></div>`).join('') || '<p class="muted small">No actions recorded yet.</p>'}
        </div>
      </div>
    `;
    document.getElementById('settings-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await CWD.api('/api/admin/settings', {
          method: 'PUT',
          body: {
            site_name: document.getElementById('st-name').value,
            tagline: document.getElementById('st-tag').value,
            contact_email: document.getElementById('st-email').value,
            social_instagram: document.getElementById('st-ig').value,
            social_tiktok: document.getElementById('st-tt').value,
            social_facebook: document.getElementById('st-fb').value,
          },
        });
        CWD.toast('Settings saved.');
      } catch (err) { CWD.toast(err.message, true); }
    });
  },
};
