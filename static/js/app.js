(function () {
  const app = document.getElementById('app');
  document.getElementById('footer-year').textContent = new Date().getFullYear();

  // Theme persistence
  const savedTheme = localStorage.getItem('cwd_theme') || 'dark';
  document.documentElement.setAttribute('data-theme', savedTheme);
  const themeBtn = document.getElementById('theme-toggle');
  const syncThemeIcon = () => {
    const t = document.documentElement.getAttribute('data-theme');
    themeBtn.textContent = t === 'dark' ? '☀' : '☾';
  };
  syncThemeIcon();
  themeBtn.addEventListener('click', () => {
    const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('cwd_theme', next);
    syncThemeIcon();
  });

  // Mobile nav
  const mobileBtn = document.getElementById('mobile-menu-btn');
  const navLinks = document.getElementById('nav-links');
  mobileBtn.addEventListener('click', () => navLinks.classList.toggle('open'));

  // Search modal
  const searchModal = document.getElementById('search-modal');
  document.getElementById('search-open-btn').addEventListener('click', () => {
    searchModal.classList.remove('hidden');
    document.getElementById('global-search-input').focus();
  });
  document.getElementById('search-close-btn').addEventListener('click', () => searchModal.classList.add('hidden'));
  searchModal.addEventListener('click', (e) => { if (e.target === searchModal) searchModal.classList.add('hidden'); });
  const runSearch = async () => {
    const q = document.getElementById('global-search-input').value.trim();
    const p = document.getElementById('global-search-pillar').value;
    const qs = new URLSearchParams({ q });
    if (p) qs.set('pillar', p);
    const res = await CWD.api('/api/search?' + qs.toString());
    const esc = CWD.esc;
    const block = (title, items, hrefFn) => items.length
      ? `<h4 class="mt-2" style="margin-bottom:.35rem">${title}</h4>` + items.map(i => `<div style="padding:.35rem 0;border-bottom:1px solid var(--border)"><a href="${hrefFn(i)}" data-link class="close-search-link"><strong>${esc(i.title)}</strong></a> <span class="muted small">· ${esc(i.pillar)}</span></div>`).join('')
      : '';
    const html =
      block('Courses', res.courses, i => `/courses/${esc(i.slug)}`) +
      block('Resources', res.resources, () => '/resources') +
      block('Projects', res.projects, () => '/projects') +
      block('Blog Articles', res.blog, i => `/blog/${esc(i.slug)}`);
    document.getElementById('global-search-results').innerHTML = html || '<p class="muted small">No matches found.</p>';
    document.querySelectorAll('.close-search-link').forEach(a => a.addEventListener('click', () => searchModal.classList.add('hidden')));
  };
  document.getElementById('global-search-go').addEventListener('click', runSearch);
  document.getElementById('global-search-input').addEventListener('keydown', (e) => { if (e.key === 'Enter') runSearch(); });

  async function renderFooterSocials() {
    try {
      const cfg = await CWD.api('/api/site-config');
      const s = cfg.settings || {};
      const slot = document.getElementById('footer-socials');
      slot.innerHTML = [
        ['Instagram', s.social_instagram],
        ['TikTok', s.social_tiktok],
        ['Facebook', s.social_facebook],
        ['GitHub', s.social_github],
      ].filter(([, url]) => url).map(([label, url]) => `<a href="${CWD.esc(url)}" target="_blank" rel="noopener">${label}</a>`).join('');
    } catch {}
  }

  async function route() {
    const path = window.location.pathname;
    navLinks.classList.remove('open');
    window.scrollTo(0, 0);
    // Record real pageview
    CWD.api('/api/analytics/ping', { method: 'POST', body: { path, event_type: 'pageview' } }).catch(() => {});

    try {
      if (path === '/') return await PagesPublic.home(app);
      if (path === '/programming') return await PagesPublic.pillarHub(app, 'programming', 'Programming Pillar', 'Languages, web engineering, backend APIs, databases, and software craft.');
      if (path === '/ai-hub') return await PagesPublic.pillarHub(app, 'ai', 'Artificial Intelligence Pillar', 'Machine learning, LLMs, prompt engineering, RAG, and AI application design.');
      if (path === '/cybersecurity') return await PagesPublic.pillarHub(app, 'cybersecurity', 'Cybersecurity Academy', 'Legal, ethical, and defensive security skills taught inside authorized environments.');
      if (path === '/courses') return await PagesPublic.courses(app);
      if (path.startsWith('/courses/')) return await PagesLearn.courseDetail(app, path.slice('/courses/'.length));
      if (path === '/resources') return await PagesPublic.resources(app);
      if (path === '/paths') return await PagesPublic.paths(app);
      if (path === '/playground') return await PagesLearn.playground(app);
      if (path === '/challenges') return await PagesLearn.challenges(app);
      if (path === '/cyber-lab') return await PagesLearn.cyberLab(app);
      if (path === '/projects') return await PagesLearn.projects(app);
      if (path === '/ai') return await PagesLearn.aiTutor(app);
      if (path === '/blog') return await PagesPublic.blog(app);
      if (path.startsWith('/blog/')) return await PagesPublic.blogDetail(app, path.slice('/blog/'.length));
      if (path === '/how-to-access') return await PagesPublic.howToAccess(app);
      if (path === '/verify-certificate') return PagesPublic.verifyCert(app);
      if (path === '/login') return await PagesUser.login(app);
      if (path === '/register') return PagesUser.register(app);
      if (path === '/setup-admin') return await PagesUser.setupAdmin(app);
      if (path === '/dashboard') return await PagesUser.dashboard(app);
      if (path === '/admin') return await PagesAdmin.dashboard(app);
      app.innerHTML = `<section class="section"><div class="container"><div class="card"><h1>404 — Page Not Found</h1><a href="/" data-link class="btn btn-primary btn-sm">Return Home</a></div></div></section>`;
    } catch (err) {
      app.innerHTML = `<section class="section"><div class="container"><div class="card"><h2>Could not load page</h2><p class="muted">${CWD.esc(err.message)}</p><a href="/" data-link class="btn btn-sm">Home</a></div></div></section>`;
    }
  }

  CWD.navigate = (to) => {
    window.history.pushState({}, '', to);
    route();
  };

  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[data-link]');
    if (!a) return;
    if (a.metaKey || a.ctrlKey || a.shiftKey) return;
    e.preventDefault();
    CWD.navigate(a.getAttribute('href'));
  });

  window.addEventListener('popstate', route);

  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js').catch(() => {});
  }

  (async () => {
    await CWD.refreshAuth();
    renderFooterSocials();
    route();
  })();
})();
