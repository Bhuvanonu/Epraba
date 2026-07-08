-- =============================================================
--  AI-Based ePaper Publishing System — Database Schema
-- =============================================================

CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    username    TEXT NOT NULL UNIQUE,
    password    TEXT NOT NULL,                  -- hashed
    full_name   TEXT NOT NULL,
    role        TEXT NOT NULL DEFAULT 'reporter', -- reporter | editor | admin
    district    TEXT,                           -- assigned district for reporter
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS districts (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name    TEXT NOT NULL UNIQUE,              -- DAVANAGERE, BELAGAVI …
    code    TEXT NOT NULL UNIQUE               -- DVG, BLG …
);

CREATE TABLE IF NOT EXISTS news_articles (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT NOT NULL,
    original_text   TEXT NOT NULL,
    corrected_text  TEXT,                      -- AI-corrected version
    category        TEXT NOT NULL,             -- world|india|district|state|sports|movies|ads
    district_id     INTEGER REFERENCES districts(id),
    reporter_id     INTEGER REFERENCES users(id),
    status          TEXT DEFAULT 'draft',      -- draft|submitted|approved|rejected|published
    ai_score        REAL,                      -- grammar quality 0-100
    rejection_note  TEXT,
    submitted_at    DATETIME,
    approved_at     DATETIME,
    published_at    DATETIME,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS news_images (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id  INTEGER REFERENCES news_articles(id) ON DELETE CASCADE,
    filename    TEXT NOT NULL,
    caption     TEXT,
    is_primary  INTEGER DEFAULT 0              -- 1 = hero image
);

CREATE TABLE IF NOT EXISTS editions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    edition_date DATE NOT NULL,
    district_id  INTEGER REFERENCES districts(id),
    pdf_path     TEXT,                         -- generated PDF path
    status       TEXT DEFAULT 'generating',    -- generating|ready|failed
    created_by   INTEGER REFERENCES users(id),
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(edition_date, district_id)
);

CREATE TABLE IF NOT EXISTS edition_pages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    edition_id  INTEGER REFERENCES editions(id) ON DELETE CASCADE,
    page_no     INTEGER NOT NULL,
    page_title  TEXT,                          -- "World & India", "Sports" …
    image_path  TEXT,                          -- PDF page → PNG
    UNIQUE(edition_id, page_no)
);

CREATE TABLE IF NOT EXISTS advertisements (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    image_path  TEXT NOT NULL,
    ad_size     TEXT DEFAULT 'half',           -- full|half|quarter
    district_id INTEGER REFERENCES districts(id),
    valid_from  DATE,
    valid_until DATE,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Seed districts
INSERT OR IGNORE INTO districts (name, code) VALUES
    ('Davanagere',  'DVG'),
    ('Belagavi',    'BLG'),
    ('Bengaluru',   'BLR'),
    ('Mysuru',      'MYS'),
    ('Hubballi',    'HBL'),
    ('Shivamogga',  'SMG'),
    ('Mangaluru',   'MNG'),
    ('Vijayapura',  'VJP');

-- Seed default admin
INSERT OR IGNORE INTO users (username, password, full_name, role)
VALUES ('admin', 'pbkdf2:sha256:260000$placeholder', 'System Admin', 'admin');
