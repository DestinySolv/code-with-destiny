"""Seed realistic educational content, real downloadable PDFs, and optional env-based admin bootstrap."""
import json
from pathlib import Path
from typing import List, Tuple

from fpdf import FPDF

from app.config import (
    ADMIN_INIT_EMAIL,
    ADMIN_INIT_PASSWORD,
    ADMIN_INIT_USERNAME,
    PRIVATE_UPLOADS_DIR,
    PUBLIC_UPLOADS_DIR,
)
from app.db import get_db
from app.security import hash_password, utc_iso


def _generate_pdf(dest: Path, title: str, subtitle: str, sections: List[Tuple[str, List[str]]], is_premium: bool = False) -> int:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header bar
    pdf.set_fill_color(18, 24, 38)
    pdf.rect(0, 0, 210, 34, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_xy(14, 9)
    pdf.cell(0, 9, "CODE WITH DESTINY", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_xy(14, 20)
    tag = "PREMIUM STUDY RESOURCE" if is_premium else "FREE OFFLINE STUDY RESOURCE"
    pdf.cell(0, 6, f"Learn. Build. Create.  |  {tag}", ln=True)

    # Title
    pdf.set_text_color(20, 28, 45)
    pdf.set_xy(14, 44)
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 8, title.encode("latin-1", "replace").decode("latin-1"))
    pdf.set_font("Helvetica", "I", 11)
    pdf.set_text_color(80, 92, 112)
    pdf.set_x(14)
    pdf.multi_cell(0, 6, subtitle.encode("latin-1", "replace").decode("latin-1"))
    pdf.ln(4)

    for heading, lines in sections:
        pdf.set_text_color(45, 70, 185)
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_x(14)
        pdf.cell(0, 7, heading.encode("latin-1", "replace").decode("latin-1"), ln=True)
        pdf.set_text_color(35, 42, 56)
        pdf.set_font("Helvetica", "", 10)
        for line in lines:
            pdf.set_x(16)
            safe_line = line.encode("latin-1", "replace").decode("latin-1")
            pdf.multi_cell(178, 5.5, safe_line)
        pdf.ln(3)

    pdf.set_y(-18)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(120, 130, 145)
    pdf.cell(0, 6, "Code With Destiny - Educational Material. Authorized Defensive & Legal Learning Only.", align="C")

    pdf.output(str(dest))
    return dest.stat().st_size


def bootstrap_admin_from_env() -> None:
    if not (ADMIN_INIT_USERNAME and ADMIN_INIT_EMAIL and ADMIN_INIT_PASSWORD):
        return
    with get_db() as conn:
        exists = conn.execute("SELECT 1 FROM users WHERE role = 'super_admin' LIMIT 1").fetchone()
        if exists:
            return
        now = utc_iso()
        conn.execute(
            """INSERT OR IGNORE INTO users
               (username, email, password_hash, full_name, bio, role, is_active, is_profile_public, created_at, last_active_at)
               VALUES (?, ?, ?, ?, ?, 'super_admin', 1, 1, ?, ?)""",
            (
                ADMIN_INIT_USERNAME,
                ADMIN_INIT_EMAIL,
                hash_password(ADMIN_INIT_PASSWORD),
                ADMIN_INIT_USERNAME,
                "Founder and Administrator of Code With Destiny.",
                now,
                now,
            ),
        )


def seed_all() -> None:
    now = utc_iso()
    bootstrap_admin_from_env()

    with get_db() as conn:
        # 1. Site settings
        settings = {
            "site_name": "Code With Destiny",
            "tagline": "Learn. Build. Create.",
            "brand_statement": "Learn Code, AI & Cybersecurity. Build Your Future.",
            "hero_subtitle": "Learn Programming, Explore AI, Master Cybersecurity and Build Your Future.",
            "contact_email": "hello@codewithdestiny.example",
            "social_instagram": "https://instagram.com/codewithdestiny",
            "social_tiktok": "https://tiktok.com/@codewithdestiny",
            "social_facebook": "https://facebook.com/codewithdestiny",
            "social_github": "https://github.com/codewithdestiny",
            "how_to_access_note": "Message us on Instagram, TikTok, or Facebook with your Code With Destiny username to request premium resource access.",
            "premium_default_cheatsheets": "true",
            "payments_enabled": "false",
        }
        for k, v in settings.items():
            conn.execute("INSERT OR IGNORE INTO site_settings (key, value) VALUES (?, ?)", (k, v))

        # 2. Categories across all 3 pillars
        categories = [
            # Programming
            ("programming", "Python", "python", "Clean, versatile language for automation, backend, and AI.", "terminal"),
            ("programming", "JavaScript", "javascript", "Interactive web apps, frontend logic, and Node.js.", "code"),
            ("programming", "HTML", "html", "Semantic markup and accessible web page structure.", "layout"),
            ("programming", "CSS", "css", "Modern layouts with Flexbox, Grid, and responsive design.", "palette"),
            ("programming", "C", "c", "Systems programming, memory fundamentals, and performance.", "cpu"),
            ("programming", "C++", "cpp", "High-performance software, algorithms, and OOP.", "cpu"),
            ("programming", "Java", "java", "Enterprise backend systems and Android foundations.", "coffee"),
            ("programming", "TypeScript", "typescript", "Type-safe JavaScript for scalable applications.", "code"),
            ("programming", "PHP", "php", "Server-side scripting and web platforms.", "server"),
            ("programming", "SQL", "sql", "Relational queries, joins, indexing, and data modeling.", "database"),
            ("programming", "Git and GitHub", "git-github", "Version control, branching, pull requests, and collaboration.", "git-branch"),
            ("programming", "Web Development", "web-dev", "End-to-end modern web application engineering.", "globe"),
            ("programming", "Backend Development", "backend", "APIs, authentication, databases, and server architecture.", "server"),
            ("programming", "Frontend Development", "frontend", "Responsive UIs, state management, and accessibility.", "layout"),
            ("programming", "APIs", "apis", "RESTful design, HTTP semantics, and integration patterns.", "link"),
            ("programming", "Databases", "databases", "PostgreSQL, SQLite, schema design, and query optimization.", "database"),
            ("programming", "Software Engineering", "software-engineering", "Testing, clean code, architecture, and deployment.", "layers"),
            # AI
            ("ai", "AI Fundamentals", "ai-fundamentals", "Core concepts, terminology, and real-world AI systems.", "cpu"),
            ("ai", "Machine Learning", "machine-learning", "Supervised, unsupervised learning, and evaluation.", "activity"),
            ("ai", "Deep Learning", "deep-learning", "Multi-layer networks, backpropagation, and training.", "layers"),
            ("ai", "Generative AI", "generative-ai", "Content generation models, workflows, and safety.", "sparkles"),
            ("ai", "Large Language Models", "llms", "Transformers, tokenization, context windows, and RAG.", "message-square"),
            ("ai", "Prompt Engineering", "prompt-engineering", "Structured prompting, reasoning, and verification.", "edit"),
            ("ai", "AI APIs", "ai-apis", "Integrating language and vision models safely.", "link"),
            ("ai", "AI Agents", "ai-agents", "Tool-calling workflows, planning, and guardrails.", "bot"),
            ("ai", "Neural Networks", "neural-networks", "Perceptrons, activation functions, and gradient descent.", "share-2"),
            ("ai", "Computer Vision", "computer-vision", "Image classification, detection, and visual pipelines.", "eye"),
            ("ai", "Natural Language Processing", "nlp", "Embeddings, semantic search, and text analysis.", "file-text"),
            ("ai", "AI Automation", "ai-automation", "Reliable workflow automation with human oversight.", "zap"),
            ("ai", "Building AI Applications", "building-ai-apps", "End-to-end RAG, evaluation, and deployment.", "rocket"),
            ("ai", "AI Development Tools", "ai-dev-tools", "Notebooks, eval frameworks, and local testing.", "wrench"),
            # Cybersecurity
            ("cybersecurity", "Cybersecurity Fundamentals", "cyber-fundamentals", "CIA triad, threat models, and defense basics.", "shield"),
            ("cybersecurity", "Network Security", "network-security", "Firewalls, TLS, DNS, and packet analysis basics.", "wifi"),
            ("cybersecurity", "Linux Security", "linux-security", "Permissions, SSH hardening, and system auditing.", "terminal"),
            ("cybersecurity", "Web Security", "web-security", "OWASP Top 10, input validation, and session safety.", "lock"),
            ("cybersecurity", "Cryptography", "cryptography", "Hashing, symmetric/asymmetric encryption, and keys.", "key"),
            ("cybersecurity", "Ethical Hacking Concepts", "ethical-hacking", "Authorized scoping, rules of engagement, and ethics.", "shield-check"),
            ("cybersecurity", "Defensive Security", "defensive-security", "Hardening, least privilege, and layered defense.", "shield"),
            ("cybersecurity", "Security Monitoring", "security-monitoring", "Logs, SIEM concepts, alerts, and triage.", "activity"),
            ("cybersecurity", "Digital Forensics Fundamentals", "digital-forensics", "Evidence handling, timelines, and log integrity.", "search"),
            ("cybersecurity", "Vulnerability Management", "vuln-management", "CVEs, patch prioritization, and risk scoring.", "alert-triangle"),
            ("cybersecurity", "Secure Coding", "secure-coding", "Parameterized queries, CSRF, and safe deserialization.", "code"),
            ("cybersecurity", "Cloud Security", "cloud-security", "IAM, least privilege, secrets, and network boundaries.", "cloud"),
            ("cybersecurity", "Security Awareness", "security-awareness", "Phishing detection, MFA, and social engineering defense.", "users"),
            ("cybersecurity", "Incident Response", "incident-response", "Preparation, containment, eradication, and recovery.", "life-buoy"),
        ]
        for idx, (pillar, name, slug, desc, icon) in enumerate(categories, start=1):
            conn.execute(
                """INSERT OR IGNORE INTO categories (pillar, name, slug, description, icon, display_order)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (pillar, name, slug, desc, icon, idx),
            )

        # 3. Achievements
        achievements = [
            ("first_course", "First Course Started", "Enrolled in your first Code With Destiny course.", "book-open", "general"),
            ("first_lesson", "First Lesson Completed", "Completed your very first structured lesson.", "check-circle", "general"),
            ("python_explorer", "Python Explorer", "Completed a Python lesson or challenge.", "terminal", "programming"),
            ("ai_explorer", "AI Explorer", "Started exploring Artificial Intelligence fundamentals.", "cpu", "ai"),
            ("cyber_beginner", "Cybersecurity Beginner", "Completed your first authorized defensive lab.", "shield", "cybersecurity"),
            ("first_challenge", "First Coding Challenge", "Solved your first coding challenge.", "code", "programming"),
            ("ten_lessons", "Ten Lessons Completed", "Consistent momentum: 10 lessons finished.", "award", "general"),
            ("first_project", "First Project Completed", "Finished a hands-on portfolio project.", "rocket", "general"),
            ("streak_7", "Seven-Day Learning Streak", "Practiced and learned 7 days in a row.", "flame", "general"),
            ("course_completed", "Course Completed", "Finished every lesson in a course and earned a certificate.", "trophy", "general"),
        ]
        for code, title, desc, icon, pillar in achievements:
            conn.execute(
                """INSERT OR IGNORE INTO achievements (code, title, description, icon, pillar)
                   VALUES (?, ?, ?, ?, ?)""",
                (code, title, desc, icon, pillar),
            )

        # 4. Seed courses only if empty
        existing_courses = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
        if existing_courses == 0:
            courses_data = [
                {
                    "title": "Python for Beginners",
                    "slug": "python-for-beginners",
                    "pillar": "programming",
                    "category_slug": "python",
                    "difficulty": "Beginner",
                    "duration": "6 hours",
                    "description": "Master Python from scratch with clear explanations, runnable code examples, practical exercises, and quizzes.",
                    "objectives": [
                        "Write clean Python scripts using variables, conditions, and loops",
                        "Organize reusable code with functions, lists, and dictionaries",
                        "Handle files safely and build your first mini-project",
                    ],
                    "requirements": ["No prior coding experience required", "A phone, tablet, or computer with a browser"],
                    "thumbnail_color": "#3b82f6",
                    "access_level": "FREE",
                    "is_featured": 1,
                    "lessons": [
                        ("Introduction to Python", "intro-to-python", 15,
                         "Python is a readable, high-level language used for web backends, automation, data analysis, and AI. Its clean syntax lets you focus on problem solving instead of boilerplate.",
                         'name = "Destiny Learner"\nprint(f"Welcome to Code With Destiny, {name}!")', "python",
                         "Modify the greeting to print your own name and your favorite learning goal."),
                        ("Variables & Data Types", "variables-and-data-types", 20,
                         "Variables store labeled values in memory. Common built-in types include strings (`str`), integers (`int`), floating-point numbers (`float`), and booleans (`bool`).",
                         'language = "Python"\nlessons = 12\nrating = 4.9\nis_free = True\nprint(type(language), type(lessons), type(rating), type(is_free))', "python",
                         "Create variables for your course title, current lesson number, and completion status."),
                        ("Conditions & Control Flow", "conditions-and-control-flow", 20,
                         "Use `if`, `elif`, and `else` to make decisions in your program based on boolean expressions.",
                         'score = 84\nif score >= 90:\n    print("Grade: A")\nelif score >= 75:\n    print("Grade: B")\nelse:\n    print("Keep practicing!")', "python",
                         "Write a condition that checks if a password string has at least 8 characters."),
                        ("Loops & Iteration", "loops-and-iteration", 25,
                         "`for` loops iterate cleanly over sequences like lists or ranges, while `while` loops repeat until a condition becomes false. Always ensure your loop terminates.",
                         'topics = ["Variables", "Loops", "Functions"]\nfor index, topic in enumerate(topics, start=1):\n    print(f"{index}. {topic}")', "python",
                         "Print the squares of numbers from 1 to 10 using a `for` loop."),
                        ("Functions & Dictionaries", "functions-and-dictionaries", 25,
                         "Functions package reusable logic with parameters and return values. Dictionaries map keys to values for fast lookups and structured records.",
                         'def progress_percent(done, total):\n    return round((done / total) * 100, 1) if total else 0\n\nstudent = {"user": "alex", "done": 4, "total": 5}\nprint(f"{student[\'user\']}: {progress_percent(student[\'done\'], student[\'total\'])}%")', "python",
                         "Write a function that accepts a list of quiz scores and returns the highest score."),
                    ],
                },
                {
                    "title": "Modern AI & Prompt Engineering",
                    "slug": "modern-ai-prompt-engineering",
                    "pillar": "ai",
                    "category_slug": "prompt-engineering",
                    "difficulty": "Beginner",
                    "duration": "4 hours",
                    "description": "Understand how Large Language Models work, craft reliable prompts, and build grounded RAG applications.",
                    "objectives": [
                        "Distinguish between AI, Machine Learning, Deep Learning, and Generative AI",
                        "Design structured prompts that reduce hallucinations",
                        "Understand Retrieval-Augmented Generation (RAG) architecture",
                    ],
                    "requirements": ["Curiosity about AI", "Basic reading comprehension of code snippets helps"],
                    "thumbnail_color": "#8b5cf6",
                    "access_level": "FREE",
                    "is_featured": 1,
                    "lessons": [
                        ("AI, ML & Generative AI Explained", "ai-ml-genai", 15,
                         "Artificial Intelligence is the broad field of building smart systems. Machine Learning learns patterns from data. Deep Learning uses multi-layer neural networks. Generative AI produces text, code, images, and audio.",
                         "# Conceptual AI Stack\nstack = {\n    'AI': 'Broad discipline',\n    'ML': 'Learns from data',\n    'DL': 'Neural networks',\n    'GenAI': 'Creates new content'\n}\nfor k, v in stack.items():\n    print(k, '->', v)", "python",
                         "List one real-world example for each layer of the AI stack."),
                        ("Structured Prompt Engineering", "structured-prompting", 20,
                         "Great prompts specify Role, Context, Task, Constraints, and Output Format. Adding examples (few-shot prompting) significantly improves consistency.",
                         'prompt = """\nRole: Python Tutor\nTask: Explain for-loops simply.\nConstraint: Under 80 words with 1 example.\n"""\nprint(prompt)', "python",
                         "Rewrite a vague prompt like 'teach me SQL' into a structured prompt with constraints."),
                        ("RAG & Grounded AI Systems", "rag-grounded-ai", 25,
                         "Retrieval-Augmented Generation searches your trusted knowledge base first, attaches relevant excerpts as context, and asks the model to answer strictly from those sources.",
                         "def retrieve(query, docs):\n    words = set(query.lower().split())\n    return [d for d in docs if words & set(d.lower().split())]\n\ndocs = ['Python loops iterate over lists', 'SQL SELECT reads table rows']\nprint(retrieve('python lists', docs))", "python",
                         "Explain why RAG reduces outdated or fabricated answers compared to a standalone model."),
                    ],
                },
                {
                    "title": "Defensive Cybersecurity Fundamentals",
                    "slug": "defensive-cybersecurity-fundamentals",
                    "pillar": "cybersecurity",
                    "category_slug": "cyber-fundamentals",
                    "difficulty": "Beginner",
                    "duration": "5 hours",
                    "description": "Learn ethical, legal, and defensive cybersecurity skills: threat modeling, secure coding, authentication, and log analysis.",
                    "objectives": [
                        "Apply the CIA Triad (Confidentiality, Integrity, Availability)",
                        "Recognize common web vulnerabilities and prevent them with secure code",
                        "Triage sample server logs for suspicious patterns safely",
                    ],
                    "requirements": ["Commitment to legal, authorized, and ethical learning"],
                    "thumbnail_color": "#10b981",
                    "access_level": "FREE",
                    "is_featured": 1,
                    "lessons": [
                        ("The CIA Triad & Ethical Scope", "cia-triad-ethics", 15,
                         "Defensive security protects Confidentiality (authorized access only), Integrity (no unauthorized tampering), and Availability (systems stay usable). Always practice strictly inside authorized labs.",
                         "# Defense Checklist\nprinciples = ['Least Privilege', 'Defense in Depth', 'Input Validation', 'Verify Authorization']\nfor p in principles:\n    print('[x]', p)", "python",
                         "Classify MFA, file checksums, and backups under Confidentiality, Integrity, or Availability."),
                        ("Secure Coding & Parameterized Queries", "secure-coding-queries", 20,
                         "Never concatenate user input directly into SQL strings. Parameterized queries treat input strictly as data, preventing SQL injection.",
                         "# Safe parameterized SQLite query\n# cursor.execute('SELECT * FROM users WHERE username = ?', (username,))\nprint('Always separate SQL structure from untrusted input.')", "python",
                         "Explain why string interpolation inside a SQL query creates an injection risk."),
                        ("Reading Security Logs for Triage", "reading-security-logs", 25,
                         "Security monitoring relies on structured logs. Repeated failed logins from one IP followed by a sudden success or unusual user-agent can indicate credential stuffing.",
                         'logs = [\n    "2026-12-01 09:00 FAIL user=admin ip=203.0.113.5",\n    "2026-12-01 09:01 FAIL user=admin ip=203.0.113.5",\n    "2026-12-01 09:02 OK   user=admin ip=203.0.113.5",\n]\nfails = sum(1 for line in logs if "FAIL" in line)\nprint("Failed attempts detected:", fails)', "python",
                         "Identify two defensive controls that reduce automated brute-force login attempts."),
                    ],
                },
                {
                    "title": "SQL & Backend APIs Pro Lab",
                    "slug": "sql-backend-apis-pro",
                    "pillar": "programming",
                    "category_slug": "apis",
                    "difficulty": "Intermediate",
                    "duration": "7 hours",
                    "description": "Design normalized relational schemas, write performant JOIN queries, and protect REST APIs with server-side RBAC.",
                    "objectives": [
                        "Model one-to-many and many-to-many relationships cleanly",
                        "Protect API endpoints with sessions, CSRF, and rate limits",
                    ],
                    "requirements": ["Basic Python or JavaScript knowledge"],
                    "thumbnail_color": "#0ea5e9",
                    "access_level": "PREMIUM",
                    "is_featured": 0,
                    "lessons": [
                        ("Relational Schema Design", "relational-schema-design", 25,
                         "Use primary keys, foreign keys, unique constraints, and targeted indexes to keep data consistent and fast.",
                         "SELECT u.username, COUNT(e.id) AS courses\nFROM users u\nLEFT JOIN enrollments e ON e.user_id = u.id\nGROUP BY u.id;", "sql",
                         "Add an index recommendation for searching resources by pillar and publication date."),
                        ("Server-Side Authorization", "server-side-authz", 25,
                         "Never rely on hiding a button in the frontend. Every protected route must verify authentication and role permissions on the server before returning data.",
                         "# FastAPI pattern\n# user = require_role(request, 'content_admin')", "python",
                         "Describe the difference between authentication (401) and authorization (403)."),
                    ],
                },
            ]

            for c in courses_data:
                cur = conn.execute(
                    """INSERT INTO courses
                       (title, slug, pillar, category_slug, difficulty, duration, description, objectives_json, requirements_json, thumbnail_color, access_level, is_published, is_featured, is_demo, published_at, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, 1, ?, ?)""",
                    (
                        c["title"], c["slug"], c["pillar"], c["category_slug"], c["difficulty"],
                        c["duration"], c["description"], json.dumps(c["objectives"]),
                        json.dumps(c["requirements"]), c["thumbnail_color"], c["access_level"],
                        c["is_featured"], now, now,
                    ),
                )
                cid = cur.lastrowid
                for order, (lt, lslug, mins, md, code, lang, ex) in enumerate(c["lessons"], start=1):
                    conn.execute(
                        """INSERT INTO lessons
                           (course_id, title, slug, order_index, duration_minutes, content_markdown, code_example, code_language, exercise_prompt)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (cid, lt, lslug, order, mins, md, code, lang, ex),
                    )

        # 5. Learning paths
        paths = [
            ("Python Beginner Path", "python-beginner-path", "programming", "Beginner",
             "Step-by-step mastery from first print statement to practical projects.",
             ["Introduction to Python", "Variables", "Data types", "Conditions", "Loops", "Functions", "Lists", "Dictionaries", "File handling", "Object-oriented programming", "Practical projects"],
             "python-for-beginners", 1),
            ("AI Beginner Path", "ai-beginner-path", "ai", "Beginner",
             "Build a strong foundation in ML, LLMs, prompting, and AI application design.",
             ["Introduction to AI", "Machine learning fundamentals", "Neural networks", "Generative AI", "LLMs", "Prompt engineering", "AI APIs", "Building AI applications"],
             "modern-ai-prompt-engineering", 2),
            ("Cybersecurity Beginner Path", "cybersecurity-beginner-path", "cybersecurity", "Beginner",
             "Structured defensive security journey focused on authorized labs.",
             ["Introduction to cybersecurity", "Networking fundamentals", "Linux fundamentals", "Authentication", "Cryptography", "Web security", "Defensive security", "Security monitoring", "Authorized security laboratories"],
             "defensive-cybersecurity-fundamentals", 3),
        ]
        for title, slug, pillar, diff, desc, steps, lslug, order in paths:
            conn.execute(
                """INSERT OR IGNORE INTO learning_paths
                   (title, slug, pillar, difficulty, description, steps_json, linked_course_slug, display_order)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (title, slug, pillar, diff, desc, json.dumps(steps), lslug, order),
            )

        # 6. Resources with REAL generated PDFs
        existing_res = conn.execute("SELECT COUNT(*) FROM resources").fetchone()[0]
        if existing_res == 0:
            pdf_specs = [
                {
                    "title": "Python Fundamentals Study Notes",
                    "slug": "python-fundamentals-notes",
                    "description": "Concise beginner-friendly PDF covering variables, control flow, loops, functions, and dictionaries.",
                    "pillar": "programming",
                    "resource_type": "notes",
                    "category_slug": "python",
                    "tags": ["python", "beginner", "syntax"],
                    "difficulty": "Beginner",
                    "file_name": "python-fundamentals-notes.pdf",
                    "access_level": "FREE",
                    "is_featured": 1,
                    "sections": [
                        ("1. Variables & Types", ["name = 'Destiny'  # str", "count = 10  # int", "score = 9.5  # float", "active = True  # bool"]),
                        ("2. Conditions & Loops", ["Use if / elif / else for branching logic.", "for item in items: iterates cleanly over lists, tuples, and strings."]),
                        ("3. Functions & Dictionaries", ["def greet(user): return f'Hello, {user}!'", "profile = {'user': 'alex', 'track': 'AI'}"]),
                    ],
                },
                {
                    "title": "AI & Prompt Engineering Study Guide",
                    "slug": "ai-prompt-engineering-guide",
                    "description": "Practical guide to LLMs, structured prompts, hallucination checks, and RAG basics.",
                    "pillar": "ai",
                    "resource_type": "study_guide",
                    "category_slug": "prompt-engineering",
                    "tags": ["ai", "llm", "rag", "prompts"],
                    "difficulty": "Beginner",
                    "file_name": "ai-prompt-engineering-guide.pdf",
                    "access_level": "FREE",
                    "is_featured": 1,
                    "sections": [
                        ("1. The 5-Part Prompt Frame", ["Role: Who the assistant should act as.", "Context: Relevant background or source excerpt.", "Task: Specific action required.", "Constraints: Length, tone, safety rules.", "Format: Bullet list, table, JSON, or code."]),
                        ("2. Grounding with RAG", ["Retrieve verified chunks from your database first, then cite them in the answer.", "Never expose API keys in frontend JavaScript."]),
                    ],
                },
                {
                    "title": "Defensive Cybersecurity Fundamentals Notes",
                    "slug": "cybersecurity-fundamentals-notes",
                    "description": "Essential defensive concepts: CIA triad, secure coding, authentication, and log triage.",
                    "pillar": "cybersecurity",
                    "resource_type": "notes",
                    "category_slug": "cyber-fundamentals",
                    "tags": ["cybersecurity", "defense", "logs", "owasp"],
                    "difficulty": "Beginner",
                    "file_name": "cybersecurity-fundamentals-notes.pdf",
                    "access_level": "FREE",
                    "is_featured": 1,
                    "sections": [
                        ("1. CIA Triad", ["Confidentiality: Keep secrets private via encryption & auth.", "Integrity: Protect data accuracy via hashing & permissions.", "Availability: Keep systems reliable via backups & monitoring."]),
                        ("2. Secure Coding Baseline", ["Always use parameterized SQL queries.", "Hash passwords with scrypt/Argon2/bcrypt + random salt.", "Enforce authorization on the server, never only in the UI."]),
                    ],
                },
                {
                    "title": "Python & SQL Quick Cheat Sheet",
                    "slug": "python-sql-cheat-sheet",
                    "description": "High-density quick reference for list comprehensions, dicts, JOINs, indexes, and window functions.",
                    "pillar": "programming",
                    "resource_type": "cheat_sheet",
                    "category_slug": "python",
                    "tags": ["python", "sql", "cheat-sheet"],
                    "difficulty": "Intermediate",
                    "file_name": "python-sql-cheat-sheet.pdf",
                    "access_level": "PREMIUM",
                    "is_featured": 1,
                    "sections": [
                        ("Python One-Liners", ["squares = [x*x for x in range(10) if x % 2 == 0]", "counts = {k: v for k, v in sorted(d.items())}", "Safe dict read: user.get('role', 'student')"]),
                        ("SQL Essentials", ["INNER JOIN returns matching rows; LEFT JOIN preserves left table.", "Always parameterize WHERE filters to avoid injection.", "Index foreign keys and high-selectivity filter columns."]),
                    ],
                },
                {
                    "title": "LLM & RAG Architecture Cheat Sheet",
                    "slug": "llm-rag-cheat-sheet",
                    "description": "Premium architecture sheet covering chunking, embeddings, evaluation metrics, and rate limiting.",
                    "pillar": "ai",
                    "resource_type": "cheat_sheet",
                    "category_slug": "llms",
                    "tags": ["ai", "rag", "cheat-sheet"],
                    "difficulty": "Intermediate",
                    "file_name": "llm-rag-cheat-sheet.pdf",
                    "access_level": "PREMIUM",
                    "is_featured": 1,
                    "sections": [
                        ("RAG Pipeline", ["1. Ingest & clean documents -> 2. Chunk with overlap -> 3. Embed -> 4. Store in vector/FTS index -> 5. Retrieve top-K -> 6. Generate with citations."]),
                        ("Production Safeguards", ["Rate limit per user/IP, validate output JSON, log source citations, keep API keys server-side only."]),
                    ],
                },
                {
                    "title": "Linux & Web Security Hardening Cheat Sheet",
                    "slug": "linux-web-security-cheat-sheet",
                    "description": "Premium defensive checklist for SSH, file permissions, HTTP security headers, and incident triage.",
                    "pillar": "cybersecurity",
                    "resource_type": "cheat_sheet",
                    "category_slug": "linux-security",
                    "tags": ["linux", "web-security", "cheat-sheet"],
                    "difficulty": "Intermediate",
                    "file_name": "linux-web-security-cheat-sheet.pdf",
                    "access_level": "PREMIUM",
                    "is_featured": 1,
                    "sections": [
                        ("HTTP Security Headers", ["Content-Security-Policy: restrict script sources.", "X-Content-Type-Options: nosniff", "X-Frame-Options: DENY (or SAMEORIGIN)", "Strict-Transport-Security for HTTPS deployments."]),
                        ("Linux Basics", ["Use least-privilege service accounts.", "Disable password SSH login where key-based auth is active.", "Audit listening ports and review auth logs routinely."]),
                    ],
                },
            ]

            for spec in pdf_specs:
                is_prem = spec["access_level"] == "PREMIUM"
                target_dir = PRIVATE_UPLOADS_DIR if is_prem else PUBLIC_UPLOADS_DIR
                dest = target_dir / spec["file_name"]
                size = _generate_pdf(dest, spec["title"], spec["description"], spec["sections"], is_premium=is_prem)
                rel_path = f"{'private' if is_prem else 'public'}/{spec['file_name']}"
                conn.execute(
                    """INSERT INTO resources
                       (title, slug, description, pillar, resource_type, category_slug, tags_json, difficulty, file_name, stored_path, file_format, file_size_bytes, access_level, download_count, is_featured, is_published, is_demo, published_at, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PDF', ?, ?, 0, ?, 1, 1, ?, ?)""",
                    (
                        spec["title"], spec["slug"], spec["description"], spec["pillar"],
                        spec["resource_type"], spec["category_slug"], json.dumps(spec["tags"]),
                        spec["difficulty"], spec["file_name"], rel_path, size,
                        spec["access_level"], spec["is_featured"], now, now,
                    ),
                )

        # 7. Quizzes
        if conn.execute("SELECT COUNT(*) FROM quizzes").fetchone()[0] == 0:
            q_data = [
                ("Python Basics Check", "Test your understanding of variables, conditions, and loops.", "programming", "Beginner", [
                    ("Which keyword defines a function in Python?", "single", ["func", "def", "function", "define"], [1], "Python uses the `def` keyword to declare functions."),
                    ("Python dictionaries store data as key-value pairs.", "true_false", ["True", "False"], [0], "Dictionaries map unique immutable keys to values."),
                    ("Which of these are valid Python built-in types?", "multiple", ["list", "dict", "tuple", "vector"], [0, 1, 2], "`list`, `dict`, and `tuple` are built-in Python types."),
                ]),
                ("AI & Prompting Quiz", "Check your grasp of ML, LLMs, and RAG.", "ai", "Beginner", [
                    ("What does RAG stand for?", "single", ["Random Algorithm Grid", "Retrieval-Augmented Generation", "Recursive Agent Graph", "Rapid API Gateway"], [1], "RAG retrieves grounded documents before generating an answer."),
                    ("API keys for AI models should be stored in frontend JavaScript.", "true_false", ["True", "False"], [1], "Never expose API keys in frontend code; call AI providers from the backend."),
                ]),
                ("Cybersecurity Defense Quiz", "Review ethical hacking scope, secure coding, and CIA fundamentals.", "cybersecurity", "Beginner", [
                    ("What does the 'I' in CIA Triad stand for?", "single", ["Inspection", "Integrity", "Identity", "Isolation"], [1], "Integrity ensures data is accurate and has not been altered without authorization."),
                    ("Which practices help prevent SQL injection?", "multiple", ["Parameterized queries", "Input validation", "String concatenation"], [0, 1], "Parameterized queries and validation protect against SQL injection."),
                ]),
            ]
            for title, desc, pillar, diff, qs in q_data:
                cur = conn.execute(
                    """INSERT INTO quizzes (title, description, pillar, difficulty, is_published, created_at)
                       VALUES (?, ?, ?, ?, 1, ?)""",
                    (title, desc, pillar, diff, now),
                )
                qid = cur.lastrowid
                for idx, (text, qtype, opts, ans, exp) in enumerate(qs, start=1):
                    conn.execute(
                        """INSERT INTO quiz_questions (quiz_id, question_text, question_type, options_json, correct_answers_json, explanation, order_index)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (qid, text, qtype, json.dumps(opts), json.dumps(ans), exp, idx),
                    )

        # 8. Coding challenges
        if conn.execute("SELECT COUNT(*) FROM challenges").fetchone()[0] == 0:
            challenges = [
                ("Sum of Even Numbers", "sum-even-numbers", "programming", "Beginner", "python",
                 "Write a function that returns the sum of all even integers in a list.",
                 "Complete `sum_even(nums)` so it ignores odd numbers and handles empty lists.",
                 "[1, 2, 3, 4, 6]", "12",
                 "def sum_even(nums):\n    # Your code here\n    pass",
                 ["Use the modulo operator `n % 2 == 0`.", "You can combine a generator expression with `sum()`."],
                 "def sum_even(nums):\n    return sum(n for n in nums if n % 2 == 0)",
                 "Filtering with `n % 2 == 0` selects only even numbers in O(n) time."),
                ("Reverse a String Safely", "reverse-string", "programming", "Beginner", "javascript",
                 "Implement a JavaScript function that reverses any given string.",
                 "Return the reversed version of the input string `str`.",
                 "'destiny'", "'ynitsed'",
                 "function reverseStr(str) {\n  // Your code here\n}",
                 ["Convert to an array with `split('')` or `[...str]`.", "Chain `.reverse().join('')`."],
                 "function reverseStr(str) {\n  return [...str].reverse().join('');\n}",
                 "Using spread syntax `[...str]` handles Unicode characters more reliably than `split('')`."),
                ("Responsive Card Layout", "responsive-card-css", "programming", "Beginner", "html",
                 "Build a clean mobile-first profile card using Flexbox.",
                 "Center a card with padding, border-radius, and a subtle hover effect.",
                 "320px - 1200px viewport", "Card remains readable without horizontal overflow",
                 "<div class='card'>\n  <h3>Learner</h3>\n  <p>Building the future.</p>\n</div>",
                 ["Use `max-width: 360px; width: 100%;`.", "Apply `box-sizing: border-box;`."],
                 ".card { max-width: 360px; width: 100%; padding: 1.5rem; border-radius: 12px; }",
                 "Fluid max-width keeps cards crisp on both phones and desktops."),
                ("Design a Hallucination-Safe Prompt", "safe-rag-prompt", "ai", "Intermediate", "text",
                 "Write a prompt instructing an AI tutor to answer strictly from provided lesson notes.",
                 "Include a fallback rule when the context does not contain the answer.",
                 "Context: 'Python lists are mutable.' Question: 'What is Rust's borrow checker?'",
                 "States that the provided context does not cover Rust's borrow checker.",
                 "System prompt: Answer the student using ONLY the context below...",
                 ["Explicitly forbid guessing outside the provided text.", "Ask the model to cite which snippet it used."],
                 "Answer ONLY using the provided notes. If the answer is missing, reply: 'I do not have that in the current lesson notes.'",
                 "Clear grounding rules and an explicit abstention path dramatically cut hallucinations."),
                ("Spot the Vulnerable SQL Query", "spot-sql-vuln", "cybersecurity", "Beginner", "python",
                 "Rewrite an unsafe interpolated SQL query as a parameterized query.",
                 "Eliminate the f-string inside `cursor.execute(...)`.",
                 "user_input = \"admin' OR '1'='1\"", "Treated strictly as a literal username string",
                 "query = f\"SELECT id FROM users WHERE username = '{user_input}'\"",
                 ["Replace the formatted value with a `?` placeholder.", "Pass `(user_input,)` as the second argument."],
                 "cursor.execute('SELECT id FROM users WHERE username = ?', (user_input,))",
                 "Parameterized placeholders prevent attackers from altering the SQL command structure."),
            ]
            for title, slug, pillar, diff, lang, desc, inst, ein, eout, starter, hints, sol, exp in challenges:
                conn.execute(
                    """INSERT INTO challenges
                       (title, slug, pillar, difficulty, language, description, instructions, example_input, example_output, starter_code, hints_json, solution_code, explanation, is_published)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)""",
                    (title, slug, pillar, diff, lang, desc, inst, ein, eout, starter, json.dumps(hints), sol, exp),
                )

        # 9. Cybersecurity Labs (100% authorized simulated data)
        if conn.execute("SELECT COUNT(*) FROM cyber_labs").fetchone()[0] == 0:
            labs = [
                ("Log Triage: Credential Stuffing Detection", "log-triage-credential-stuffing", "Security Monitoring", "Beginner",
                 "Inspect a simulated authentication log and identify the most suspicious indicator.",
                 ["Read timestamped auth events", "Spot abnormal failure bursts", "Choose the best defensive response"],
                 "SIMULATED AUTH LOG:\n09:12:01Z INFO  user=amina   ip=198.51.100.12 status=OK\n09:14:02Z WARN  user=admin   ip=203.0.113.44  status=FAIL\n09:14:03Z WARN  user=admin   ip=203.0.113.44  status=FAIL\n09:14:04Z WARN  user=root    ip=203.0.113.44  status=FAIL\n09:14:05Z WARN  user=destiny ip=203.0.113.44  status=FAIL\n09:14:06Z WARN  user=admin   ip=203.0.113.44  status=FAIL",
                 "Which defensive action should you prioritize first based on this simulated log?",
                 json.dumps([
                     "Disable HTTPS temporarily",
                     "Rate-limit and temporarily block 203.0.113.44, enforce MFA, and review affected accounts",
                     "Delete all authentication logs immediately",
                     "Share user emails publicly",
                 ]),
                 1,
                 "Rapid sequential failures across multiple usernames from a single IP indicate automated guessing. Rate limiting, temporary IP blocks, and MFA contain the threat while preserving logs for investigation."),
                ("Phishing Indicator Review", "phishing-indicator-review", "Security Awareness", "Beginner",
                 "Analyze a simulated suspicious email to spot social engineering clues.",
                 ["Inspect sender domain carefully", "Recognize false urgency", "Protect credentials"],
                 "SIMULATED EMAIL:\nFrom: security-team@c0de-with-dest1ny-verify.example\nSubject: URGENT! Account suspended in 10 minutes\nBody: Click here immediately and re-enter your password to keep access.",
                 "Which combination best proves this simulated message is phishing?",
                 json.dumps([
                     "It uses polite formatting and has a subject line",
                     "Look-alike spoofed domain, extreme urgency, and a request to enter a password via an unsolicited link",
                     "It was sent during business hours",
                     "It mentions an account",
                 ]),
                 1,
                 "Look-alike domains (substituting `0` for `o` and `1` for `i`), artificial deadlines, and urgent credential links are classic phishing red flags. Always navigate directly to the official URL instead."),
                ("Cookie & Session Hardening Audit", "session-hardening-audit", "Web Security", "Intermediate",
                 "Identify the missing defense in a simulated session cookie configuration.",
                 ["Review cookie flags", "Understand XSS and CSRF impact"],
                 "SIMULATED HEADER:\nSet-Cookie: session_id=abc123; Path=/",
                 "Which set of cookie flags best strengthens this session cookie in HTTPS production?",
                 json.dumps([
                     "HttpOnly; Secure; SameSite=Lax",
                     "Public; Cacheable; AllowJS",
                     "Max-Age=999999999 only",
                     "Store the session ID in the URL query string",
                 ]),
                 0,
                 "`HttpOnly` blocks JavaScript access (mitigating XSS cookie theft), `Secure` restricts transport to HTTPS, and `SameSite=Lax` helps prevent cross-site request forgery (CSRF)."),
            ]
            for title, slug, cat, diff, desc, objs, data, prompt, opts, correct, rem in labs:
                conn.execute(
                    """INSERT INTO cyber_labs
                       (title, slug, category, difficulty, description, objectives_json, scenario_data, question_prompt, options_json, correct_option, remediation_explanation, is_published)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)""",
                    (title, slug, cat, diff, desc, json.dumps(objs), data, prompt, opts, correct, rem),
                )

        # 10. Projects
        if conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0] == 0:
            projects = [
                ("Smart Task & To-Do App", "smart-todo-app", "programming", "Beginner",
                 "Build a responsive task manager with filtering, completion tracking, and localStorage persistence.",
                 ["HTML", "CSS", "JavaScript"], ["Handle DOM events cleanly", "Persist client-side state safely"],
                 "1. Create an input form and priority selector.\n2. Render tasks with checkboxes and delete buttons.\n3. Persist state in `localStorage` and add filter tabs (All / Active / Done).",
                 "Use `textContent` instead of `innerHTML` for user-entered task titles to prevent XSS.", "", 1),
                ("Personal Developer Portfolio", "personal-portfolio", "programming", "Beginner",
                 "Design a dark/light themed portfolio showcasing your projects, skills, and GitHub links.",
                 ["HTML", "CSS", "Responsive Design"], ["Build accessible semantic layout", "Support mobile & desktop screens"],
                 "1. Add Hero, Skills, Projects, and Contact sections.\n2. Use CSS custom properties for dark/light themes.\n3. Test layout at 360px, 768px, and 1280px widths.",
                 "Keep images compressed and add descriptive `alt` text.", "", 1),
                ("AI Document Q&A Assistant", "ai-doc-qa", "ai", "Intermediate",
                 "Create a RAG-powered assistant that retrieves snippets from uploaded notes and answers with citations.",
                 ["Python", "FastAPI", "RAG"], ["Chunk and index markdown notes", "Enforce rate limiting and server-side API keys"],
                 "1. Parse uploaded PDF/MD files into chunks.\n2. Score chunks against the user query.\n3. Pass top chunks into your AI backend and render source citations.",
                 "Always return a clear message when no relevant document snippet matches.", "", 1),
                ("Security Log Analyzer", "security-log-analyzer", "cybersecurity", "Intermediate",
                 "Parse simulated server logs and flag brute-force bursts, HTTP 5xx spikes, and unusual paths.",
                 ["Python", "Security Monitoring"], ["Write regex/structured log parsers", "Generate defensive summary reports"],
                 "1. Load sample auth and access logs.\n2. Group failed logins by IP within 60-second windows.\n3. Output a clean markdown incident triage summary.",
                 "Test strictly against synthetic or authorized sample log files.", "", 1),
            ]
            for title, slug, pillar, diff, desc, skills, objs, inst, sol, gh, feat in projects:
                conn.execute(
                    """INSERT INTO projects
                       (title, slug, pillar, difficulty, description, skills_json, objectives_json, instructions_markdown, solution_notes, github_url, is_featured, is_published)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)""",
                    (title, slug, pillar, diff, desc, json.dumps(skills), json.dumps(objs), inst, sol, gh, feat),
                )

        # 11. Blog posts
        if conn.execute("SELECT COUNT(*) FROM blog_posts").fetchone()[0] == 0:
            posts = [
                ("Why Every Developer Should Learn AI & Security Together", "why-learn-code-ai-security", "general",
                 "Modern builders do not just ship features — they integrate AI responsibly and secure every endpoint.",
                 "Software engineering, artificial intelligence, and cybersecurity are converging. When you write a Python backend, you also need to know how to validate inputs, protect sessions, and evaluate AI features for accuracy and privacy.\n\nStart with the basics: pick one language, practice weekly in the Coding Playground, run authorized defensive labs, and build small real projects you can explain clearly.",
                 "Destiny", ["career", "learning", "roadmap"]),
                ("Getting Started with Defensive Log Analysis", "getting-started-log-analysis", "cybersecurity",
                 "A beginner-friendly walkthrough on reading simulated logs to detect suspicious patterns.",
                 "Logs are the memory of your systems. By tracking status codes, failed authentication spikes, and timestamps, defenders spot issues early.\n\nAlways begin with simulated datasets in authorized environments. Focus on distinguishing normal user mistakes from rapid automated attempts.",
                 "Destiny", ["cybersecurity", "logs", "defense"]),
                ("5 Prompt Engineering Habits for Better Code Help", "prompt-engineering-habits-code", "ai",
                 "How to ask AI assistants for explanations, hints, and debugging steps without losing real understanding.",
                 "Instead of asking an AI to dump a complete solution, switch to Hint or Explain mode. Share the exact error message, describe what you expected, and ask it to guide you step-by-step.\n\nVerify generated code in tests before trusting it in production.",
                 "Destiny", ["ai", "prompts", "productivity"]),
            ]
            for title, slug, pillar, summary, md, author, tags in posts:
                conn.execute(
                    """INSERT INTO blog_posts
                       (title, slug, pillar, summary, content_markdown, author, tags_json, is_published, published_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)""",
                    (title, slug, pillar, summary, md, author, json.dumps(tags), now),
                )

        # 12. Announcements
        if conn.execute("SELECT COUNT(*) FROM announcements").fetchone()[0] == 0:
            conn.execute(
                """INSERT INTO announcements (title, message, pillar, is_active, created_at)
                   VALUES (?, ?, 'general', 1, ?)""",
                ("Welcome to Code With Destiny!", "Free Programming, AI, and Cybersecurity notes are ready for offline download. Create your account to track progress and unlock achievements.", now),
            )
            conn.execute(
                """INSERT INTO announcements (title, message, pillar, is_active, created_at)
                   VALUES (?, ?, 'cybersecurity', 1, ?)""",
                ("New Authorized Defensive Labs", "Try our simulated log triage, phishing indicator, and session hardening labs inside the Cybersecurity Laboratory.", now),
            )
