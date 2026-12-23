window.PagesLearn = {
  async courseDetail(el, slug) {
    const c = await CWD.api(`/api/courses/${slug}`);
    const esc = CWD.esc;
    el.innerHTML = `
      <section class="section">
        <div class="container">
          <a href="/courses" data-link class="muted small">← All Courses</a>
          <div class="card mt-2">
            <div class="row-between">
              <div>
                <span class="badge badge-${esc(c.pillar)}">${esc(c.pillar)}</span>
                <span class="badge ${c.access_level === 'PREMIUM' ? 'badge-premium' : 'badge-free'}">${esc(c.access_level)}</span>
              </div>
              <div class="row gap-sm">
                ${c.can_access && !c.enrolled ? `<button class="btn btn-primary btn-sm" id="enroll-btn">Enroll Free</button>` : ''}
                ${!c.can_access ? `<a href="/how-to-access" data-link class="btn btn-primary btn-sm">Request Premium Access</a>` : ''}
                <button class="btn btn-sm" id="bookmark-course-btn">★ Bookmark</button>
              </div>
            </div>
            <h1>${esc(c.title)}</h1>
            <p class="muted">${esc(c.description)}</p>
            <p class="small muted">Instructor: ${esc(c.instructor)} · ${esc(c.difficulty)} · ${esc(c.duration)} · ${c.lesson_count} lessons</p>
            <div class="progress-track"><div class="progress-fill" id="course-progress-bar" style="width:${c.progress_percent}%"></div></div>
            <div class="small" id="course-progress-label">${esc(c.title)} — ${c.progress_percent}% complete</div>
            ${c.certificate ? `<div class="announce-bar mt-2">🎓 Certificate earned: <strong>${esc(c.certificate.certificate_code)}</strong></div>` : ''}
          </div>

          <h2 class="mt-3">Lessons</h2>
          <div class="grid gap-md mt-1">
            ${c.lessons.map(l => `
              <div class="card" id="lesson-${l.id}">
                <div class="row-between">
                  <h3>${l.order_index}. ${esc(l.title)} ${l.completed ? '<span class="badge badge-free">Done</span>' : ''}</h3>
                  <span class="muted small">${l.duration_minutes} min</span>
                </div>
                <p class="small">${esc(l.content_markdown)}</p>
                ${l.code_example ? `<pre class="code-block"><code>${esc(l.code_example)}</code></pre>` : ''}
                ${l.exercise_prompt ? `<p class="small mt-1"><strong>Practice Exercise:</strong> ${esc(l.exercise_prompt)}</p>` : ''}
                ${!l.locked ? `
                  <div class="row gap-sm mt-2">
                    <button class="btn btn-sm ${l.completed ? 'btn-success' : 'btn-primary'}" data-complete-lesson="${l.id}">${l.completed ? 'Completed ✓' : 'Mark Lesson Complete'}</button>
                    <button class="btn btn-sm" data-bookmark-lesson="${l.id}">${l.bookmarked ? 'Bookmarked ★' : 'Bookmark'}</button>
                  </div>
                ` : ''}
              </div>
            `).join('')}
          </div>

          <div class="card mt-3">
            <h3>Course Reviews (${c.reviews.length})</h3>
            ${CWD.user ? `
              <form id="review-form" class="mt-1 mb-2">
                <div class="row gap-sm">
                  <select id="rv-rating" class="input" style="max-width:120px">
                    <option value="5">5 ★</option><option value="4">4 ★</option><option value="3">3 ★</option><option value="2">2 ★</option><option value="1">1 ★</option>
                  </select>
                  <input id="rv-comment" class="input" placeholder="Share your feedback on this course..." required />
                  <button class="btn btn-primary btn-sm" type="submit">Submit</button>
                </div>
              </form>
            ` : '<p class="muted small">Sign in to leave a review.</p>'}
            ${c.reviews.map(r => `<div style="border-top:1px solid var(--border); padding:.6rem 0"><strong>${esc(r.username)}</strong> · ${'★'.repeat(r.rating)}<p class="small muted" style="margin:.2rem 0 0">${esc(r.comment)}</p></div>`).join('')}
          </div>
        </div>
      </section>
    `;

    const eb = document.getElementById('enroll-btn');
    if (eb) {
      eb.addEventListener('click', async () => {
        if (!CWD.user) return CWD.toast('Please sign in first.', true);
        try {
          const res = await CWD.api(`/api/courses/${c.id}/enroll`, { method: 'POST' });
          CWD.toast(res.message);
          this.courseDetail(el, slug);
        } catch (err) { CWD.toast(err.message, true); }
      });
    }
    document.getElementById('bookmark-course-btn').addEventListener('click', async () => {
      if (!CWD.user) return CWD.toast('Please sign in first.', true);
      const res = await CWD.api('/api/bookmarks/toggle', { method: 'POST', body: { item_type: 'course', item_id: c.id } });
      CWD.toast(res.bookmarked ? 'Course bookmarked.' : 'Bookmark removed.');
    });
    el.querySelectorAll('[data-complete-lesson]').forEach(btn => {
      btn.addEventListener('click', async () => {
        if (!CWD.user) return CWD.toast('Please sign in to save progress.', true);
        try {
          const res = await CWD.api(`/api/lessons/${btn.dataset.completeLesson}/complete`, { method: 'POST' });
          CWD.toast(res.certificate_code ? `Course complete! Certificate: ${res.certificate_code}` : res.message);
          this.courseDetail(el, slug);
        } catch (err) { CWD.toast(err.message, true); }
      });
    });
    el.querySelectorAll('[data-bookmark-lesson]').forEach(btn => {
      btn.addEventListener('click', async () => {
        if (!CWD.user) return CWD.toast('Please sign in first.', true);
        const res = await CWD.api('/api/bookmarks/toggle', { method: 'POST', body: { item_type: 'lesson', item_id: Number(btn.dataset.bookmarkLesson) } });
        CWD.toast(res.bookmarked ? 'Lesson bookmarked.' : 'Bookmark removed.');
        this.courseDetail(el, slug);
      });
    });
    const rf = document.getElementById('review-form');
    if (rf) {
      rf.addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
          await CWD.api(`/api/courses/${c.id}/reviews`, {
            method: 'POST',
            body: { rating: Number(document.getElementById('rv-rating').value), comment: document.getElementById('rv-comment').value },
          });
          CWD.toast('Review saved.');
          this.courseDetail(el, slug);
        } catch (err) { CWD.toast(err.message, true); }
      });
    }
  },

  async playground(el) {
    const saved = CWD.user ? await CWD.api('/api/playground/projects').catch(() => []) : [];
    const defaultHtml = `<div class="hero-demo">\n  <h2>Hello, Code With Destiny!</h2>\n  <p>Edit HTML, CSS, or JS and click Run.</p>\n  <button id="demo-btn">Click me</button>\n</div>`;
    const defaultCss = `body { font-family: system-ui; padding: 24px; background: #f8fafc; color: #0f172a; }\nbutton { background: #6366f1; color: white; border: none; padding: 10px 18px; border-radius: 8px; cursor: pointer; }`;
    const defaultJs = `document.getElementById('demo-btn').onclick = () => {\n  alert('Build your future with Code With Destiny!');\n};`;

    el.innerHTML = `
      <section class="section">
        <div class="container">
          <div class="row-between">
            <div>
              <h1>Interactive Coding Playground</h1>
              <p class="muted small">Runs safely inside a sandboxed browser iframe (never executed on our production server).</p>
            </div>
            <div class="row gap-sm">
              <button class="btn btn-primary btn-sm" id="pg-run">▶ Run Code</button>
              <button class="btn btn-sm" id="pg-reset">Reset</button>
              <button class="btn btn-sm" id="pg-save">Save Project</button>
            </div>
          </div>
          <div class="playground-grid mt-2">
            <div>
              <div class="form-group"><label>HTML</label><textarea id="pg-html" class="input" style="font-family:monospace;min-height:110px">${CWD.esc(defaultHtml)}</textarea></div>
              <div class="form-group"><label>CSS</label><textarea id="pg-css" class="input" style="font-family:monospace;min-height:110px">${CWD.esc(defaultCss)}</textarea></div>
              <div class="form-group"><label>JavaScript</label><textarea id="pg-js" class="input" style="font-family:monospace;min-height:110px">${CWD.esc(defaultJs)}</textarea></div>
            </div>
            <div>
              <label class="small muted">Live Sandboxed Preview</label>
              <iframe id="pg-iframe" class="playground-iframe" sandbox="allow-scripts allow-modals" title="Playground Output"></iframe>
            </div>
          </div>
          ${saved.length ? `<div class="card mt-3"><h3>Your Saved Projects</h3><div class="row gap-sm">${saved.map(p => `<button class="btn btn-sm" data-load-pg="${p.id}">${CWD.esc(p.title)}</button>`).join('')}</div></div>` : ''}
        </div>
      </section>
    `;

    const runCode = () => {
      const html = document.getElementById('pg-html').value;
      const css = document.getElementById('pg-css').value;
      const js = document.getElementById('pg-js').value;
      document.getElementById('pg-iframe').srcdoc = `<!DOCTYPE html><html><head><style>${css}</style></head><body>${html}<script>${js}<\/script></body></html>`;
    };
    document.getElementById('pg-run').addEventListener('click', runCode);
    document.getElementById('pg-reset').addEventListener('click', () => {
      document.getElementById('pg-html').value = defaultHtml;
      document.getElementById('pg-css').value = defaultCss;
      document.getElementById('pg-js').value = defaultJs;
      runCode();
    });
    document.getElementById('pg-save').addEventListener('click', async () => {
      if (!CWD.user) return CWD.toast('Sign in to save playground projects.', true);
      const title = prompt('Project title:', 'My Web Demo');
      if (!title) return;
      try {
        const res = await CWD.api('/api/playground/projects', {
          method: 'POST',
          body: { title, html_code: document.getElementById('pg-html').value, css_code: document.getElementById('pg-css').value, js_code: document.getElementById('pg-js').value },
        });
        CWD.toast(res.message);
      } catch (err) { CWD.toast(err.message, true); }
    });
    el.querySelectorAll('[data-load-pg]').forEach(btn => {
      btn.addEventListener('click', () => {
        const p = saved.find(x => x.id === Number(btn.dataset.loadPg));
        if (p) {
          document.getElementById('pg-html').value = p.html_code;
          document.getElementById('pg-css').value = p.css_code;
          document.getElementById('pg-js').value = p.js_code;
          runCode();
        }
      });
    });
    runCode();
  },

  async challenges(el) {
    const [challenges, quizzes] = await Promise.all([CWD.api('/api/challenges'), CWD.api('/api/quizzes')]);
    const esc = CWD.esc;
    el.innerHTML = `
      <section class="section">
        <div class="container">
          <h1>Coding Challenges &amp; Quizzes</h1>
          <div class="grid grid-2 mt-2">
            ${challenges.map(ch => `
              <div class="card">
                <div class="row-between">
                  <span class="badge badge-${esc(ch.pillar)}">${esc(ch.pillar)}</span>
                  <span class="badge">${esc(ch.difficulty)} · ${esc(ch.language)}</span>
                </div>
                <h3>${esc(ch.title)} ${ch.completed ? '<span class="badge badge-free">Solved</span>' : ''}</h3>
                <p class="small muted">${esc(ch.description)}</p>
                <p class="small"><strong>Instructions:</strong> ${esc(ch.instructions)}</p>
                <pre class="code-block"><code>${esc(ch.starter_code)}</code></pre>
                <details class="mt-1"><summary class="small" style="cursor:pointer">Show Hints &amp; Solution</summary>
                  <ul class="small">${ch.hints.map(h => `<li>${esc(h)}</li>`).join('')}</ul>
                  <pre class="code-block"><code>${esc(ch.solution_code)}</code></pre>
                  <p class="small muted">${esc(ch.explanation)}</p>
                </details>
                <button class="btn btn-sm btn-primary mt-2" data-solve-ch="${ch.id}">${ch.completed ? 'Completed ✓' : 'Mark Completed'}</button>
              </div>
            `).join('')}
          </div>

          <h2 class="mt-3">Interactive Quizzes</h2>
          <div class="grid grid-3 mt-1">
            ${quizzes.map(q => `
              <div class="card">
                <span class="badge badge-${esc(q.pillar)}">${esc(q.pillar)}</span>
                <h3>${esc(q.title)}</h3>
                <p class="small muted">${esc(q.description)}</p>
                <p class="small muted">${q.question_count} questions · ${esc(q.difficulty)}</p>
                <button class="btn btn-sm btn-primary mt-1" data-open-quiz="${q.id}">Take Quiz</button>
              </div>
            `).join('')}
          </div>
          <div id="quiz-runner" class="mt-3"></div>
        </div>
      </section>
    `;

    el.querySelectorAll('[data-solve-ch]').forEach(btn => {
      btn.addEventListener('click', async () => {
        if (!CWD.user) return CWD.toast('Sign in to track challenge progress.', true);
        try {
          const res = await CWD.api(`/api/challenges/${btn.dataset.solveCh}/complete`, { method: 'POST' });
          CWD.toast(res.message);
          this.challenges(el);
        } catch (err) { CWD.toast(err.message, true); }
      });
    });

    el.querySelectorAll('[data-open-quiz]').forEach(btn => {
      btn.addEventListener('click', async () => {
        const q = await CWD.api(`/api/quizzes/${btn.dataset.openQuiz}`);
        const runner = document.getElementById('quiz-runner');
        runner.innerHTML = `
          <div class="card">
            <h2>${esc(q.title)}</h2>
            <form id="active-quiz-form">
              ${q.questions.map((qq, idx) => `
                <div style="border-top:1px solid var(--border); padding:.8rem 0">
                  <strong>${idx + 1}. ${esc(qq.question_text)}</strong> <span class="muted small">(${esc(qq.question_type.replace('_', ' '))})</span>
                  <div class="mt-1">
                    ${qq.options.map((opt, oi) => `
                      <label style="display:block; margin:.3rem 0; cursor:pointer">
                        <input type="${qq.question_type === 'multiple' ? 'checkbox' : 'radio'}" name="q_${qq.id}" value="${oi}" />
                        ${esc(opt)}
                      </label>
                    `).join('')}
                  </div>
                </div>
              `).join('')}
              <button class="btn btn-primary mt-2" type="submit">Submit Quiz</button>
            </form>
            <div id="quiz-result" class="mt-2"></div>
          </div>
        `;
        runner.scrollIntoView({ behavior: 'smooth' });
        document.getElementById('active-quiz-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          const answers = {};
          q.questions.forEach(qq => {
            answers[String(qq.id)] = [...document.querySelectorAll(`input[name="q_${qq.id}"]:checked`)].map(i => Number(i.value));
          });
          const res = await CWD.api(`/api/quizzes/${q.id}/submit`, { method: 'POST', body: { answers } });
          document.getElementById('quiz-result').innerHTML = `
            <div class="announce-bar"><strong>Score: ${res.score}/${res.total_questions} (${res.percentage}%)</strong></div>
            ${res.results.map(r => `<p class="small mt-1">${r.is_correct ? '✅' : '❌'} <strong>${esc(r.question_text)}</strong> — ${esc(r.explanation)}</p>`).join('')}
          `;
        });
      });
    });
  },

  async cyberLab(el) {
    const labs = await CWD.api('/api/cyber-labs');
    const esc = CWD.esc;
    el.innerHTML = `
      <section class="section">
        <div class="container">
          <span class="badge badge-cybersecurity">🛡️ Authorized Defensive Environment</span>
          <h1 style="margin:.4rem 0">Cybersecurity Laboratory</h1>
          <p class="muted">All labs use simulated, non-production datasets strictly for legal, ethical, and defensive security training.</p>
          <div class="grid gap-md mt-2">
            ${labs.map(lab => `
              <div class="card">
                <div class="row-between">
                  <span class="badge badge-cybersecurity">${esc(lab.category)}</span>
                  <span class="badge">${esc(lab.difficulty)} ${lab.completed ? '· Solved' : ''}</span>
                </div>
                <h3>${esc(lab.title)}</h3>
                <p class="small muted">${esc(lab.description)}</p>
                <pre class="code-block"><code>${esc(lab.scenario_data)}</code></pre>
                <p class="small mt-2"><strong>${esc(lab.question_prompt)}</strong></p>
                <form data-lab-form="${lab.id}">
                  ${lab.options.map((opt, idx) => `
                    <label style="display:block; margin:.35rem 0; cursor:pointer" class="small">
                      <input type="radio" name="lab_${lab.id}" value="${idx}" required /> ${esc(opt)}
                    </label>
                  `).join('')}
                  <button class="btn btn-sm btn-primary mt-1" type="submit">Check Answer</button>
                </form>
                <div id="lab-res-${lab.id}" class="mt-1"></div>
              </div>
            `).join('')}
          </div>
        </div>
      </section>
    `;
    el.querySelectorAll('[data-lab-form]').forEach(form => {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const id = form.dataset.labForm;
        const selected = Number(form.querySelector('input[type="radio"]:checked').value);
        const res = await CWD.api(`/api/cyber-labs/${id}/submit`, { method: 'POST', body: { selected_option: selected } });
        document.getElementById(`lab-res-${id}`).innerHTML = `
          <div class="announce-bar">${res.correct ? '✅ Correct!' : '❌ Not quite.'} ${esc(res.explanation)}</div>
        `;
      });
    });
  },

  async projects(el) {
    const projects = await CWD.api('/api/projects');
    const esc = CWD.esc;
    el.innerHTML = `
      <section class="section">
        <div class="container">
          <h1>Hands-On Projects</h1>
          <div class="grid grid-2 mt-2">
            ${projects.map(p => `
              <div class="card">
                <div class="row-between">
                  <span class="badge badge-${esc(p.pillar)}">${esc(p.pillar)}</span>
                  <span class="badge">${esc(p.difficulty)} ${p.completed ? '· Done' : ''}</span>
                </div>
                <h3>${esc(p.title)}</h3>
                <p class="small muted">${esc(p.description)}</p>
                <p class="small"><strong>Skills:</strong> ${p.skills.map(esc).join(', ')}</p>
                <pre class="code-block"><code>${esc(p.instructions_markdown)}</code></pre>
                <p class="small muted mt-1"><strong>Tip:</strong> ${esc(p.solution_notes)}</p>
                <button class="btn btn-sm btn-primary mt-2" data-done-proj="${p.id}">${p.completed ? 'Completed ✓' : 'Mark Project Completed'}</button>
              </div>
            `).join('')}
          </div>
        </div>
      </section>
    `;
    el.querySelectorAll('[data-done-proj]').forEach(btn => {
      btn.addEventListener('click', async () => {
        if (!CWD.user) return CWD.toast('Sign in to track completed projects.', true);
        try {
          const res = await CWD.api(`/api/projects/${btn.dataset.doneProj}/complete`, { method: 'POST' });
          CWD.toast(res.message);
          this.projects(el);
        } catch (err) { CWD.toast(err.message, true); }
      });
    });
  },

  async aiTutor(el) {
    const info = await CWD.api('/api/ai/modes');
    const esc = CWD.esc;
    el.innerHTML = `
      <section class="section">
        <div class="container" style="max-width:860px">
          <div class="row-between">
            <div>
              <h1>Code With Destiny AI</h1>
              <p class="muted small">Intelligent learning tutor powered by ${info.provider_mode === 'external_llm' ? 'connected LLM + RAG' : 'built-in Local RAG over platform lessons, notes, and labs'}.</p>
            </div>
            <span class="badge badge-ai">${esc(info.provider_mode)}</span>
          </div>
          <div class="card mt-2">
            <div class="tabs" id="ai-mode-tabs">
              ${info.modes.map((m, i) => `<button class="tab-btn ${i === 0 ? 'active' : ''}" data-mode="${esc(m.id)}" title="${esc(m.description)}">${esc(m.id.replace('_', ' '))}</button>`).join('')}
            </div>
            <form id="ai-ask-form">
              <div class="form-group">
                <label>Ask about Programming, AI, or Cybersecurity</label>
                <textarea id="ai-prompt" class="input" placeholder="e.g., Explain Python loops differently, or give me a hint for SQL injection defense..." required></textarea>
              </div>
              <button class="btn btn-primary" type="submit">Ask AI Tutor</button>
            </form>
            <div id="ai-response-box" class="mt-2"></div>
          </div>
        </div>
      </section>
    `;
    let mode = info.modes[0]?.id || 'explain';
    el.querySelectorAll('#ai-mode-tabs .tab-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        el.querySelectorAll('#ai-mode-tabs .tab-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        mode = btn.dataset.mode;
      });
    });
    document.getElementById('ai-ask-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const box = document.getElementById('ai-response-box');
      box.innerHTML = '<p class="muted small">Searching knowledge base...</p>';
      try {
        const res = await CWD.api('/api/ai/ask', { method: 'POST', body: { mode, prompt: document.getElementById('ai-prompt').value } });
        box.innerHTML = `
          <div class="announce-bar" style="white-space:pre-line">${esc(res.response)}</div>
          <p class="muted small mt-1">Engine: ${esc(res.engine)} · Mode: ${esc(res.mode)} · Matched sources: ${res.sources.length}</p>
        `;
      } catch (err) {
        box.innerHTML = `<p style="color:var(--danger)">${esc(err.message)}</p>`;
      }
    });
  },
};
