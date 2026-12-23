window.PagesPublic = {
  async home(el) {
    const [stats, courses, resources, paths, projects, cfg] = await Promise.all([
      CWD.api('/api/stats'),
      CWD.api('/api/courses?featured=1'),
      CWD.api('/api/resources?featured=1'),
      CWD.api('/api/learning-paths'),
      CWD.api('/api/projects?featured=1'),
      CWD.api('/api/site-config'),
    ]);
    const s = cfg.settings || {};
    const anns = cfg.announcements || [];
    const esc = CWD.esc;

    el.innerHTML = `
      <section class="hero">
        <div class="container">
          <div class="hero-badge">⚡ ${esc(s.tagline || 'Learn. Build. Create.')}</div>
          <h1>CODE WITH DESTINY</h1>
          <p class="lead">${esc(s.hero_subtitle || 'Learn Programming, Explore AI, Master Cybersecurity and Build Your Future.')}</p>
          <div class="row gap-sm">
            <a href="/paths" data-link class="btn btn-primary">Start Learning</a>
            <a href="/courses" data-link class="btn">Explore Courses</a>
            <a href="/resources" data-link class="btn">Browse Resources</a>
            <a href="/ai" data-link class="btn">Meet Code With Destiny AI</a>
          </div>
          ${anns.length ? `<div class="announce-bar"><strong>${esc(anns[0].title)}</strong> — ${esc(anns[0].message)}</div>` : ''}
        </div>
      </section>

      <section class="section">
        <div class="container">
          <div class="grid grid-4">
            <div class="card stat-card"><div class="stat-value">${stats.total_courses}</div><div class="stat-label">Published Courses</div></div>
            <div class="card stat-card"><div class="stat-value">${stats.total_lessons}</div><div class="stat-label">Structured Lessons</div></div>
            <div class="card stat-card"><div class="stat-value">${stats.total_resources}</div><div class="stat-label">Offline Study Resources</div></div>
            <div class="card stat-card"><div class="stat-value">${stats.total_downloads}</div><div class="stat-label">Real Downloads</div></div>
          </div>
          <p class="muted small mt-1">All platform counts above are pulled live from the database (zero fabricated statistics).</p>
        </div>
      </section>

      <section class="section">
        <div class="container">
          <div class="section-head">
            <h2>Three Core Learning Pillars</h2>
            <p class="muted">Build practical, ethical, job-ready technical skills across code, intelligence, and defense.</p>
          </div>
          <div class="grid grid-3">
            <div class="card pillar-banner">
              <span class="badge badge-programming">💻 Programming</span>
              <h3>Software Engineering Foundations</h3>
              <p class="muted small">Python, JavaScript, HTML, CSS, C/C++, Java, TypeScript, PHP, SQL, Git, APIs, and Databases.</p>
              <a href="/programming" data-link class="btn btn-sm mt-2">Explore Programming →</a>
            </div>
            <div class="card pillar-banner ai">
              <span class="badge badge-ai">🤖 Artificial Intelligence</span>
              <h3>AI, LLMs &amp; Modern Systems</h3>
              <p class="muted small">Machine Learning, Deep Learning, Generative AI, Prompt Engineering, RAG, AI Agents, and APIs.</p>
              <a href="/ai-hub" data-link class="btn btn-sm mt-2">Explore AI →</a>
            </div>
            <div class="card pillar-banner cybersecurity">
              <span class="badge badge-cybersecurity">🛡️ Cybersecurity</span>
              <h3>Ethical &amp; Defensive Academy</h3>
              <p class="muted small">Network &amp; Linux Security, Web Security, Cryptography, Monitoring, Secure Coding, and Authorized Labs.</p>
              <a href="/cybersecurity" data-link class="btn btn-sm mt-2">Explore Cybersecurity →</a>
            </div>
          </div>
        </div>
      </section>

      <section class="section">
        <div class="container">
          <div class="row-between section-head">
            <div><h2>Featured Courses</h2><p class="muted small">Enroll, track completion, bookmark lessons, and earn certificates.</p></div>
            <a href="/courses" data-link class="btn btn-sm">All Courses</a>
          </div>
          <div class="grid grid-3">
            ${courses.slice(0, 3).map(c => this.courseCard(c)).join('')}
          </div>
        </div>
      </section>

      <section class="section">
        <div class="container">
          <div class="row-between section-head">
            <div><h2>Notes &amp; Popular Cheat Sheets</h2><p class="muted small">Download free study PDFs for offline learning. Premium cheat sheets require active access.</p></div>
            <a href="/resources" data-link class="btn btn-sm">Resource Library</a>
          </div>
          <div class="grid grid-3">
            ${resources.slice(0, 6).map(r => this.resourceCard(r)).join('')}
          </div>
        </div>
      </section>

      <section class="section">
        <div class="container">
          <div class="row-between section-head">
            <div><h2>Structured Learning Paths</h2><p class="muted small">Follow clear step-by-step roadmaps from beginner to builder.</p></div>
            <a href="/paths" data-link class="btn btn-sm">View Paths</a>
          </div>
          <div class="grid grid-3">
            ${paths.map(p => `
              <div class="card">
                <span class="badge badge-${esc(p.pillar)}">${esc(p.pillar)}</span>
                <h3>${esc(p.title)}</h3>
                <p class="muted small">${esc(p.description)}</p>
                <p class="small"><strong>${p.steps.length}</strong> guided milestones</p>
                <div class="progress-track"><div class="progress-fill" style="width:${p.progress_percent}%"></div></div>
                <a href="${p.linked_course_slug ? '/courses/' + esc(p.linked_course_slug) : '/paths'}" data-link class="btn btn-sm mt-1">Open Path →</a>
              </div>
            `).join('')}
          </div>
        </div>
      </section>

      <section class="section">
        <div class="container">
          <div class="grid grid-2">
            <div class="card">
              <span class="badge badge-ai">🤖 Intelligent Tutor</span>
              <h3>Meet Code With Destiny AI</h3>
              <p class="muted small">Explain concepts simply, request step-by-step hints, generate quizzes, summarize notes, debug errors, or practice defensive security inside authorized scenarios.</p>
              <a href="/ai" data-link class="btn btn-primary btn-sm mt-2">Open AI Tutor</a>
            </div>
            <div class="card">
              <span class="badge badge-cybersecurity">🧪 Hands-On Practice</span>
              <h3>Playground, Challenges &amp; Cyber Lab</h3>
              <p class="muted small">Write live HTML/CSS/JS inside a sandboxed browser playground, solve coding challenges, and analyze simulated security logs safely.</p>
              <div class="row gap-sm mt-2">
                <a href="/playground" data-link class="btn btn-sm">Playground</a>
                <a href="/challenges" data-link class="btn btn-sm">Challenges</a>
                <a href="/cyber-lab" data-link class="btn btn-sm">Cyber Lab</a>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section class="section">
        <div class="container">
          <div class="row-between section-head">
            <div><h2>Featured Projects</h2><p class="muted small">Turn theory into portfolio-ready applications.</p></div>
            <a href="/projects" data-link class="btn btn-sm">All Projects</a>
          </div>
          <div class="grid grid-4">
            ${projects.slice(0, 4).map(p => `
              <div class="card">
                <span class="badge badge-${esc(p.pillar)}">${esc(p.pillar)}</span>
                <h3>${esc(p.title)}</h3>
                <p class="muted small">${esc(p.description)}</p>
              </div>
            `).join('')}
          </div>
        </div>
      </section>

      <section class="section">
        <div class="container">
          <div class="card">
            <div class="row-between">
              <div>
                <h2 style="margin:0">Stay Updated</h2>
                <p class="muted small" style="margin:.25rem 0 0">Get notified when new courses, free notes, AI guides, and cybersecurity labs drop.</p>
              </div>
              <form id="newsletter-form" class="row gap-sm" style="flex:1; max-width:440px;">
                <input id="newsletter-email" type="email" required class="input" placeholder="you@example.com" />
                <button class="btn btn-primary" type="submit">Subscribe</button>
              </form>
            </div>
          </div>
        </div>
      </section>
    `;

    const nf = document.getElementById('newsletter-form');
    if (nf) {
      nf.addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = document.getElementById('newsletter-email').value.trim();
        try {
          const res = await CWD.api('/api/newsletter/subscribe', { method: 'POST', body: { email } });
          CWD.toast(res.message);
          nf.reset();
        } catch (err) {
          CWD.toast(err.message, true);
        }
      });
    }
  },

  courseCard(c) {
    const esc = CWD.esc;
    return `
      <div class="card">
        <div class="row-between">
          <span class="badge badge-${esc(c.pillar)}">${esc(c.pillar)}</span>
          <span class="badge ${c.access_level === 'PREMIUM' ? 'badge-premium' : 'badge-free'}">${esc(c.access_level)}</span>
        </div>
        <h3>${esc(c.title)}</h3>
        <p class="muted small">${esc(c.description)}</p>
        <p class="muted small">${esc(c.difficulty)} · ${esc(c.duration)} · ${c.lesson_count || 0} lessons</p>
        ${c.enrolled ? `<div class="progress-track"><div class="progress-fill" style="width:${c.progress_percent}%"></div></div><div class="small muted">${c.progress_percent}% complete</div>` : ''}
        <a href="/courses/${esc(c.slug)}" data-link class="btn btn-sm btn-primary mt-2">${c.enrolled ? 'Continue Course' : 'View Course'}</a>
      </div>
    `;
  },

  resourceCard(r) {
    const esc = CWD.esc;
    const locked = r.access_level === 'PREMIUM' && !r.can_download;
    return `
      <div class="card">
        <div class="row-between">
          <span class="badge badge-${esc(r.pillar)}">${esc(r.pillar)}</span>
          <span class="badge ${r.access_level === 'PREMIUM' ? 'badge-premium' : 'badge-free'}">${esc(r.access_level)}</span>
        </div>
        <h3>${esc(r.title)}</h3>
        <p class="muted small">${esc(r.description)}</p>
        <p class="muted small">${esc(r.resource_type.replace('_', ' '))} · ${esc(r.file_format)} · ${CWD.formatBytes(r.file_size_bytes)} · ${r.download_count} downloads</p>
        <div class="row gap-sm mt-2">
          ${locked
            ? `<a href="/how-to-access" data-link class="btn btn-sm">🔒 Request Premium Access</a>`
            : `<a href="/api/resources/${r.id}/download" class="btn btn-sm btn-primary">Download for Offline Study</a>`
          }
        </div>
      </div>
    `;
  },

  async pillarHub(el, pillar, title, subtitle) {
    const [cats, courses, resources] = await Promise.all([
      CWD.api(`/api/categories?pillar=${pillar}`),
      CWD.api(`/api/courses?pillar=${pillar}`),
      CWD.api(`/api/resources?pillar=${pillar}`),
    ]);
    const esc = CWD.esc;
    el.innerHTML = `
      <section class="section">
        <div class="container">
          <span class="badge badge-${pillar}">${pillar}</span>
          <h1 style="margin:.4rem 0">${esc(title)}</h1>
          <p class="muted">${esc(subtitle)}</p>

          <h2 class="mt-3">Categories (${cats.length})</h2>
          <div class="grid grid-4 mt-1">
            ${cats.map(cat => `
              <div class="card">
                <strong>${esc(cat.name)}</strong>
                <p class="muted small" style="margin:.3rem 0 0">${esc(cat.description)}</p>
              </div>
            `).join('')}
          </div>

          <h2 class="mt-3">Courses</h2>
          <div class="grid grid-3 mt-1">${courses.map(c => this.courseCard(c)).join('') || '<p class="muted">No courses yet.</p>'}</div>

          <h2 class="mt-3">Notes &amp; Resources</h2>
          <div class="grid grid-3 mt-1">${resources.map(r => this.resourceCard(r)).join('') || '<p class="muted">No resources yet.</p>'}</div>
        </div>
      </section>
    `;
  },

  async courses(el) {
    el.innerHTML = `
      <section class="section">
        <div class="container">
          <h1>Courses</h1>
          <div class="row gap-sm mb-2">
            <input id="c-q" class="input" style="max-width:260px" placeholder="Search courses..." />
            <select id="c-pillar" class="input" style="max-width:170px">
              <option value="">All Pillars</option>
              <option value="programming">Programming</option>
              <option value="ai">AI</option>
              <option value="cybersecurity">Cybersecurity</option>
            </select>
            <select id="c-access" class="input" style="max-width:150px">
              <option value="">All Access</option>
              <option value="FREE">Free</option>
              <option value="PREMIUM">Premium</option>
            </select>
            <button class="btn btn-primary" id="c-filter">Filter</button>
          </div>
          <div id="courses-grid" class="grid grid-3"></div>
        </div>
      </section>
    `;
    const load = async () => {
      const qs = new URLSearchParams();
      const q = document.getElementById('c-q').value.trim();
      const p = document.getElementById('c-pillar').value;
      const a = document.getElementById('c-access').value;
      if (q) qs.set('q', q);
      if (p) qs.set('pillar', p);
      if (a) qs.set('access', a);
      const list = await CWD.api('/api/courses?' + qs.toString());
      document.getElementById('courses-grid').innerHTML = list.map(c => this.courseCard(c)).join('') || '<p class="muted">No courses match your filters.</p>';
    };
    document.getElementById('c-filter').addEventListener('click', load);
    load();
  },

  async resources(el) {
    el.innerHTML = `
      <section class="section">
        <div class="container">
          <h1>Notes &amp; Resource Library</h1>
          <p class="muted">Download free study notes, guides, and tutorials directly to your device for offline learning.</p>
          <div class="tabs mt-2" id="res-tabs">
            <button class="tab-btn active" data-type="">All</button>
            <button class="tab-btn" data-type="notes">Notes</button>
            <button class="tab-btn" data-type="cheat_sheet">Cheat Sheets</button>
            <button class="tab-btn" data-type="study_guide">Study Guides</button>
          </div>
          <div class="row gap-sm mb-2">
            <input id="r-q" class="input" style="max-width:260px" placeholder="Search notes or tags..." />
            <select id="r-pillar" class="input" style="max-width:170px">
              <option value="">All Pillars</option>
              <option value="programming">Programming</option>
              <option value="ai">AI</option>
              <option value="cybersecurity">Cybersecurity</option>
            </select>
            <select id="r-access" class="input" style="max-width:150px">
              <option value="">All Access</option>
              <option value="FREE">Free</option>
              <option value="PREMIUM">Premium</option>
            </select>
            <button class="btn btn-primary" id="r-filter">Filter</button>
          </div>
          <div id="resources-grid" class="grid grid-3"></div>
        </div>
      </section>
    `;
    let currentType = '';
    const load = async () => {
      const qs = new URLSearchParams();
      const q = document.getElementById('r-q').value.trim();
      const p = document.getElementById('r-pillar').value;
      const a = document.getElementById('r-access').value;
      if (q) qs.set('q', q);
      if (p) qs.set('pillar', p);
      if (a) qs.set('access', a);
      if (currentType) qs.set('resource_type', currentType);
      const list = await CWD.api('/api/resources?' + qs.toString());
      document.getElementById('resources-grid').innerHTML = list.map(r => this.resourceCard(r)).join('') || '<p class="muted">No resources found.</p>';
    };
    document.getElementById('r-filter').addEventListener('click', load);
    document.querySelectorAll('#res-tabs .tab-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('#res-tabs .tab-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currentType = btn.dataset.type;
        load();
      });
    });
    load();
  },

  async paths(el) {
    const paths = await CWD.api('/api/learning-paths');
    const esc = CWD.esc;
    el.innerHTML = `
      <section class="section">
        <div class="container">
          <h1>Learning Paths</h1>
          <p class="muted">Follow curated beginner-to-builder tracks with live progress tracking.</p>
          <div class="grid grid-3 mt-2">
            ${paths.map(p => `
              <div class="card">
                <span class="badge badge-${esc(p.pillar)}">${esc(p.pillar)}</span>
                <h3>${esc(p.title)}</h3>
                <p class="muted small">${esc(p.description)}</p>
                <div class="progress-track"><div class="progress-fill" style="width:${p.progress_percent}%"></div></div>
                <ol class="small" style="padding-left:1.2rem">
                  ${p.steps.map(st => `<li>${esc(st)}</li>`).join('')}
                </ol>
                ${p.linked_course_slug ? `<a href="/courses/${esc(p.linked_course_slug)}" data-link class="btn btn-primary btn-sm mt-1">Start Course</a>` : ''}
              </div>
            `).join('')}
          </div>
        </div>
      </section>
    `;
  },

  async blog(el) {
    const posts = await CWD.api('/api/blog');
    const esc = CWD.esc;
    el.innerHTML = `
      <section class="section">
        <div class="container">
          <h1>Blog &amp; Articles</h1>
          <div class="grid grid-3 mt-2">
            ${posts.map(p => `
              <div class="card">
                <span class="badge badge-${esc(p.pillar)}">${esc(p.pillar)}</span>
                <h3>${esc(p.title)}</h3>
                <p class="muted small">${esc(p.summary)}</p>
                <p class="muted small">By ${esc(p.author)} · ${esc(p.published_at.slice(0, 10))}</p>
                <a href="/blog/${esc(p.slug)}" data-link class="btn btn-sm mt-1">Read Article →</a>
              </div>
            `).join('')}
          </div>
        </div>
      </section>
    `;
  },

  async blogDetail(el, slug) {
    const p = await CWD.api(`/api/blog/${slug}`);
    const esc = CWD.esc;
    el.innerHTML = `
      <section class="section">
        <div class="container" style="max-width:780px">
          <a href="/blog" data-link class="muted small">← Back to Blog</a>
          <div class="mt-2"><span class="badge badge-${esc(p.pillar)}">${esc(p.pillar)}</span></div>
          <h1>${esc(p.title)}</h1>
          <p class="muted small">By ${esc(p.author)} · ${esc(p.published_at.slice(0, 10))}</p>
          <div class="card mt-2" style="white-space:pre-line">${esc(p.content_markdown)}</div>
        </div>
      </section>
    `;
  },

  async howToAccess(el) {
    const cfg = await CWD.api('/api/site-config');
    const s = cfg.settings || {};
    const esc = CWD.esc;
    el.innerHTML = `
      <section class="section">
        <div class="container" style="max-width:820px">
          <h1>How to Get Access</h1>
          <p class="muted">Discovered a premium cheat sheet, study guide, or pro course on Instagram, TikTok, or Facebook? Follow these simple steps:</p>
          <div class="card mt-2">
            <ol style="padding-left:1.3rem; line-height:1.9">
              <li>Create your free account on <strong>Code With Destiny</strong> (<a href="/register" data-link style="color:var(--primary)">Register here</a>).</li>
              <li>Message us on social media with your exact <strong>username</strong> and the resource you requested.</li>
              <li>The administrator locates your account in the dashboard and activates your access.</li>
              <li>Log in and download the resource immediately from the <strong>Resource Library</strong> or <strong>My Downloads</strong>.</li>
            </ol>
            <div class="row gap-sm mt-2">
              <a class="btn btn-primary btn-sm" target="_blank" rel="noopener" href="${esc(s.social_instagram || '#')}">Instagram</a>
              <a class="btn btn-sm" target="_blank" rel="noopener" href="${esc(s.social_tiktok || '#')}">TikTok</a>
              <a class="btn btn-sm" target="_blank" rel="noopener" href="${esc(s.social_facebook || '#')}">Facebook</a>
            </div>
          </div>
        </div>
      </section>
    `;
  },

  verifyCert(el) {
    el.innerHTML = `
      <section class="section">
        <div class="container" style="max-width:640px">
          <h1>Verify Certificate</h1>
          <p class="muted">Enter a Code With Destiny certificate ID (for example, <code>CWD-A1B2C3D4</code>).</p>
          <div class="row gap-sm mt-2">
            <input id="cert-code-input" class="input" placeholder="CWD-XXXXXXXX" />
            <button id="cert-verify-btn" class="btn btn-primary">Verify</button>
          </div>
          <div id="cert-result" class="mt-2"></div>
        </div>
      </section>
    `;
    document.getElementById('cert-verify-btn').addEventListener('click', async () => {
      const code = document.getElementById('cert-code-input').value.trim();
      const out = document.getElementById('cert-result');
      try {
        const res = await CWD.api(`/api/certificates/verify/${encodeURIComponent(code)}`);
        const c = res.certificate;
        out.innerHTML = `<div class="card"><h3>✅ Valid Certificate</h3><p><strong>${CWD.esc(c.student_name)}</strong> completed <strong>${CWD.esc(c.course_title)}</strong></p><p class="muted small">ID: ${CWD.esc(c.certificate_code)} · Issued: ${CWD.esc(c.issued_at.slice(0, 10))}</p></div>`;
      } catch (err) {
        out.innerHTML = `<div class="card"><p style="color:var(--danger)">${CWD.esc(err.message)}</p></div>`;
      }
    });
  },
};
