-- Code With Destiny — Production PostgreSQL Schema
-- Mirrors app/db.py (SQLite) for easy migration to managed PostgreSQL (Supabase, Neon, RDS, Render).

CREATE TABLE users (
  id BIGSERIAL PRIMARY KEY,
  username VARCHAR(32) UNIQUE NOT NULL,
  email VARCHAR(255) UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  full_name VARCHAR(120) DEFAULT '',
  bio TEXT DEFAULT '',
  role VARCHAR(20) NOT NULL DEFAULT 'student' CHECK (role IN ('student','moderator','content_admin','super_admin')),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  is_profile_public BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_active_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE sessions (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  token_hash TEXT UNIQUE NOT NULL,
  csrf_token TEXT NOT NULL,
  ip_address VARCHAR(64) DEFAULT '',
  user_agent VARCHAR(240) DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  expires_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE premium_access (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  status VARCHAR(16) NOT NULL DEFAULT 'active' CHECK (status IN ('active','revoked','expired')),
  granted_by BIGINT REFERENCES users(id) ON DELETE SET NULL,
  reason TEXT DEFAULT '',
  granted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  expires_at TIMESTAMPTZ
);

CREATE TABLE categories (
  id BIGSERIAL PRIMARY KEY,
  pillar VARCHAR(20) NOT NULL CHECK (pillar IN ('programming','ai','cybersecurity')),
  name VARCHAR(80) NOT NULL,
  slug VARCHAR(80) UNIQUE NOT NULL,
  description TEXT DEFAULT '',
  icon VARCHAR(40) DEFAULT 'code',
  display_order INT DEFAULT 0
);

CREATE TABLE courses (
  id BIGSERIAL PRIMARY KEY,
  title VARCHAR(180) NOT NULL,
  slug VARCHAR(180) UNIQUE NOT NULL,
  pillar VARCHAR(20) NOT NULL CHECK (pillar IN ('programming','ai','cybersecurity')),
  category_slug VARCHAR(80) DEFAULT '',
  difficulty VARCHAR(20) NOT NULL DEFAULT 'Beginner',
  instructor VARCHAR(120) DEFAULT 'Code With Destiny Team',
  duration VARCHAR(40) DEFAULT '4 hours',
  description TEXT NOT NULL,
  objectives_json JSONB DEFAULT '[]'::jsonb,
  requirements_json JSONB DEFAULT '[]'::jsonb,
  thumbnail_color VARCHAR(16) DEFAULT '#6366f1',
  access_level VARCHAR(10) NOT NULL DEFAULT 'FREE' CHECK (access_level IN ('FREE','PREMIUM')),
  is_published BOOLEAN NOT NULL DEFAULT TRUE,
  is_featured BOOLEAN NOT NULL DEFAULT FALSE,
  published_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE lessons (
  id BIGSERIAL PRIMARY KEY,
  course_id BIGINT NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
  title VARCHAR(180) NOT NULL,
  slug VARCHAR(180) NOT NULL,
  order_index INT NOT NULL DEFAULT 1,
  duration_minutes INT DEFAULT 15,
  content_markdown TEXT NOT NULL,
  code_example TEXT DEFAULT '',
  code_language VARCHAR(30) DEFAULT 'python',
  video_url TEXT DEFAULT '',
  external_url TEXT DEFAULT '',
  exercise_prompt TEXT DEFAULT '',
  UNIQUE(course_id, slug)
);

CREATE TABLE resources (
  id BIGSERIAL PRIMARY KEY,
  title VARCHAR(180) NOT NULL,
  slug VARCHAR(180) UNIQUE NOT NULL,
  description TEXT NOT NULL,
  pillar VARCHAR(20) NOT NULL CHECK (pillar IN ('programming','ai','cybersecurity')),
  resource_type VARCHAR(30) NOT NULL,
  category_slug VARCHAR(80) DEFAULT '',
  tags_json JSONB DEFAULT '[]'::jsonb,
  difficulty VARCHAR(20) NOT NULL DEFAULT 'Beginner',
  file_name VARCHAR(200) DEFAULT '',
  stored_path TEXT DEFAULT '', -- Private S3/R2 object key in production
  file_format VARCHAR(16) DEFAULT 'PDF',
  file_size_bytes BIGINT DEFAULT 0,
  access_level VARCHAR(10) NOT NULL DEFAULT 'FREE' CHECK (access_level IN ('FREE','PREMIUM')),
  download_count INT NOT NULL DEFAULT 0,
  is_featured BOOLEAN NOT NULL DEFAULT FALSE,
  is_published BOOLEAN NOT NULL DEFAULT TRUE,
  published_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE enrollments (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  course_id BIGINT NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
  enrolled_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_lesson_id BIGINT,
  completed_at TIMESTAMPTZ,
  UNIQUE(user_id, course_id)
);

CREATE TABLE lesson_progress (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  course_id BIGINT NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
  lesson_id BIGINT NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
  completed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE(user_id, lesson_id)
);

CREATE TABLE downloads (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT REFERENCES users(id) ON DELETE SET NULL,
  resource_id BIGINT NOT NULL REFERENCES resources(id) ON DELETE CASCADE,
  downloaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  ip_address VARCHAR(64) DEFAULT ''
);

CREATE TABLE certificates (
  id BIGSERIAL PRIMARY KEY,
  certificate_code VARCHAR(32) UNIQUE NOT NULL,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  course_id BIGINT NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
  student_name VARCHAR(120) NOT NULL,
  course_title VARCHAR(180) NOT NULL,
  issued_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE(user_id, course_id)
);

CREATE TABLE admin_actions (
  id BIGSERIAL PRIMARY KEY,
  admin_id BIGINT REFERENCES users(id) ON DELETE SET NULL,
  action VARCHAR(80) NOT NULL,
  target_type VARCHAR(40) DEFAULT '',
  target_id VARCHAR(60) DEFAULT '',
  details TEXT DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_courses_pillar ON courses(pillar);
CREATE INDEX idx_resources_pillar ON resources(pillar);
CREATE INDEX idx_downloads_date ON downloads(downloaded_at);
CREATE INDEX idx_sessions_token ON sessions(token_hash);
CREATE INDEX idx_premium_user ON premium_access(user_id, status);
