window.PagesUser = {
  async login(el) {
    const setup = await CWD.api('/api/auth/setup-status');
    el.innerHTML = `
      <section class="section">
        <div class="container" style="max-width:460px">
          <div class="card">
            <h1 style="margin-top:0">Sign In</h1>
            ${setup.needs_admin_setup ? `<div class="announce-bar mb-2">No administrator account exists yet. <a href="/setup-admin" data-link style="color:var(--primary);font-weight:700">Set up initial admin account →</a></div>` : ''}
            <form id="login-form">
              <div class="form-group"><label>Username or Email</label><input id="l-ident" class="input" required /></div>
              <div class="form-group"><label>Password</label><input id="l-pass" type="password" class="input" required /></div>
              <button class="btn btn-primary" style="width:100%" type="submit">Sign In</button>
            </form>
            <p class="small muted mt-2">New here? <a href="/register" data-link style="color:var(--primary)">Create a free account</a></p>
          </div>
        </div>
      </section>
    `;
    document.getElementById('login-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await CWD.api('/api/auth/login', {
          method: 'POST',
          body: { identifier: document.getElementById('l-ident').value, password: document.getElementById('l-pass').value },
        });
        await CWD.refreshAuth();
        CWD.toast('Welcome back!');
        CWD.navigate('/dashboard');
      } catch (err) { CWD.toast(err.message, true); }
    });
  },

  register(el) {
    el.innerHTML = `
      <section class="section">
        <div class="container" style="max-width:460px">
          <div class="card">
            <h1 style="margin-top:0">Create Account</h1>
            <form id="reg-form">
              <div class="form-group"><label>Username</label><input id="r-user" class="input" required placeholder="e.g. destiny_learner" /></div>
              <div class="form-group"><label>Full Name</label><input id="r-name" class="input" /></div>
              <div class="form-group"><label>Email</label><input id="r-email" type="email" class="input" required /></div>
              <div class="form-group"><label>Password (min 8 chars, letters + numbers)</label><input id="r-pass" type="password" class="input" required /></div>
              <button class="btn btn-primary" style="width:100%" type="submit">Create Free Account</button>
            </form>
            <p class="small muted mt-2">Already have an account? <a href="/login" data-link style="color:var(--primary)">Sign in</a></p>
          </div>
        </div>
      </section>
    `;
    document.getElementById('reg-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await CWD.api('/api/auth/register', {
          method: 'POST',
          body: {
            username: document.getElementById('r-user').value,
            full_name: document.getElementById('r-name').value,
            email: document.getElementById('r-email').value,
            password: document.getElementById('r-pass').value,
          },
        });
        await CWD.refreshAuth();
        CWD.toast('Account created!');
        CWD.navigate('/dashboard');
      } catch (err) { CWD.toast(err.message, true); }
    });
  },

  async setupAdmin(el) {
    const setup = await CWD.api('/api/auth/setup-status');
    if (!setup.needs_admin_setup) {
      el.innerHTML = `<section class="section"><div class="container" style="max-width:520px"><div class="card"><h2>Setup Locked</h2><p class="muted">The initial administrator account has already been configured.</p><a href="/login" data-link class="btn btn-primary btn-sm">Sign In</a></div></div></section>`;
      return;
    }
    el.innerHTML = `
      <section class="section">
        <div class="container" style="max-width:480px">
          <div class="card">
            <span class="badge badge-premium">One-Time Setup</span>
            <h1 style="margin:.4rem 0">Create Founder Admin</h1>
            <p class="muted small">This protected page locks permanently as soon as the first Super Admin account is created.</p>
            <form id="setup-admin-form">
              <div class="form-group"><label>Admin Username</label><input id="sa-user" class="input" required /></div>
              <div class="form-group"><label>Admin Email</label><input id="sa-email" type="email" class="input" required /></div>
              <div class="form-group"><label>Strong Password</label><input id="sa-pass" type="password" class="input" required /></div>
              <button class="btn btn-primary" style="width:100%" type="submit">Create Super Admin</button>
            </form>
          </div>
        </div>
      </section>
    `;
    document.getElementById('setup-admin-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await CWD.api('/api/auth/setup-admin', {
          method: 'POST',
          body: { username: document.getElementById('sa-user').value, email: document.getElementById('sa-email').value, password: document.getElementById('sa-pass').value },
        });
        await CWD.refreshAuth();
        CWD.toast('Super Admin account created!');
        CWD.navigate('/admin');
      } catch (err) { CWD.toast(err.message, true); }
    });
  },

  async dashboard(el) {
    if (!CWD.user) return CWD.navigate('/login');
    const [d, recs] = await Promise.all([
      CWD.api('/api/auth/dashboard'),
      CWD.api('/api/recommendations'),
    ]);
    const esc = CWD.esc;
    el.innerHTML = `
      <section class="section">
        <div class="container">
          <div class="row-between">
            <div>
              <h1>Welcome, ${esc(d.user.full_name || d.user.username)}</h1>
              <p class="muted small">Username: <strong>${esc(d.user.username)}</strong> · Role: ${esc(d.user.role)} · Plan: <span class="badge ${d.user.is_premium ? 'badge-premium' : 'badge-free'}">${esc(d.user.premium_status)}</span>${d.user.premium_expires_at ? ` (expires ${esc(d.user.premium_expires_at.slice(0, 10))})` : ''}</p>
            </div>
            <div class="row gap-sm">
              ${['super_admin', 'content_admin', 'moderator'].includes(d.user.role) ? `<a href="/admin" data-link class="btn btn-primary btn-sm">Admin Dashboard</a>` : ''}
              <button class="btn btn-sm" id="logout-btn">Sign Out</button>
            </div>
          </div>

          <div class="grid grid-4 mt-2">
            <div class="card stat-card"><div class="stat-value">${d.enrolled_courses.length}</div><div class="stat-label">Enrolled Courses</div></div>
            <div class="card stat-card"><div class="stat-value">${d.downloads.length}</div><div class="stat-label">My Downloads</div></div>
            <div class="card stat-card"><div class="stat-value">${d.achievements.length}</div><div class="stat-label">Achievements</div></div>
            <div class="card stat-card"><div class="stat-value">🔥 ${d.streak.current_streak}</div><div class="stat-label">Day Learning Streak</div></div>
          </div>

          <div class="row gap-sm mt-2">
            <a href="/courses" data-link class="btn btn-sm btn-primary">Continue Learning</a>
            <a href="/resources" data-link class="btn btn-sm">Browse Notes</a>
            <a href="/ai-hub" data-link class="btn btn-sm">Explore AI</a>
            <a href="/cybersecurity" data-link class="btn btn-sm">Explore Cybersecurity</a>
            <a href="/playground" data-link class="btn btn-sm">Coding Playground</a>
            <a href="/ai" data-link class="btn btn-sm">Ask AI Tutor</a>
          </div>

          <div class="grid grid-2 mt-3">
            <div class="card">
              <h3>Enrolled Courses &amp; Progress</h3>
              ${d.enrolled_courses.map(c => `
                <div style="border-top:1px solid var(--border); padding:.65rem 0">
                  <div class="row-between">
                    <a href="/courses/${esc(c.slug)}" data-link><strong>${esc(c.title)}</strong></a>
                    <span class="small muted">${c.progress_percent}%</span>
                  </div>
                  <div class="progress-track"><div class="progress-fill" style="width:${c.progress_percent}%"></div></div>
                </div>
              `).join('') || '<p class="muted small">You have not enrolled in any course yet.</p>'}
            </div>

            <div class="card">
              <h3>My Downloads (Offline History)</h3>
              ${d.downloads.map(dl => `
                <div class="row-between" style="border-top:1px solid var(--border); padding:.55rem 0">
                  <div><strong class="small">${esc(dl.title)}</strong><div class="muted small">${esc(dl.file_format)} · ${esc(dl.downloaded_at.slice(0, 10))}</div></div>
                  <a href="/api/resources/${dl.resource_id}/download" class="btn btn-sm">Re-download</a>
                </div>
              `).join('') || '<p class="muted small">No downloads yet.</p>'}
            </div>
          </div>

          <div class="grid grid-2 mt-2">
            <div class="card">
              <h3>Achievements</h3>
              <div class="row gap-sm">
                ${d.achievements.map(a => `<span class="badge badge-free" title="${esc(a.description)}">🏆 ${esc(a.title)}</span>`).join('') || '<p class="muted small">Complete a lesson, challenge, or lab to unlock your first achievement!</p>'}
              </div>
              <h3 class="mt-3">Certificates</h3>
              ${d.certificates.map(ct => `<p class="small">🎓 <strong>${esc(ct.course_title)}</strong> — ID: <code>${esc(ct.certificate_code)}</code></p>`).join('') || '<p class="muted small">Complete a course to earn a verifiable certificate.</p>'}
            </div>
            <div class="card">
              <h3>Recommended For You (${esc(recs.focus_pillar)})</h3>
              ${recs.courses.map(c => `<div style="border-top:1px solid var(--border); padding:.5rem 0"><a href="/courses/${esc(c.slug)}" data-link><strong>${esc(c.title)}</strong></a> <span class="muted small">· ${esc(c.pillar)} · ${esc(c.difficulty)}</span></div>`).join('')}
              <h3 class="mt-3">Profile Settings</h3>
              <form id="profile-form">
                <div class="form-group"><label>Display Name</label><input id="pf-name" class="input" value="${esc(d.user.full_name)}" /></div>
                <div class="form-group"><label>Bio</label><textarea id="pf-bio" class="input" style="min-height:60px">${esc(d.user.bio)}</textarea></div>
                <label class="small"><input type="checkbox" id="pf-pub" ${d.user.is_profile_public ? 'checked' : ''} /> Public profile visible to others</label>
                <div class="mt-1"><button class="btn btn-sm btn-primary" type="submit">Save Profile</button></div>
              </form>
            </div>
          </div>
        </div>
      </section>
    `;

    document.getElementById('logout-btn').addEventListener('click', async () => {
      await CWD.api('/api/auth/logout', { method: 'POST' });
      await CWD.refreshAuth();
      CWD.toast('Signed out.');
      CWD.navigate('/');
    });
    document.getElementById('profile-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await CWD.api('/api/auth/profile', {
          method: 'PUT',
          body: { full_name: document.getElementById('pf-name').value, bio: document.getElementById('pf-bio').value, is_profile_public: document.getElementById('pf-pub').checked },
        });
        await CWD.refreshAuth();
        CWD.toast('Profile updated.');
      } catch (err) { CWD.toast(err.message, true); }
    });
  },
};
