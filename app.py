"""
AI-Based ePaper Publishing System
Flask Backend — app.py
Author: Bhuvan G R
"""

import os
import sqlite3
import json
from datetime import date, datetime
from functools import wraps
from pathlib import Path

from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, jsonify, send_from_directory)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

# ── Optional AI / PDF deps (graceful fallback) ──────────────────────────────
try:
    import language_tool_python
    _lt = language_tool_python.LanguageTool('en-US')
    HAS_LT = True
except Exception:
    HAS_LT = False

try:
    from weasyprint import HTML as WP_HTML
    HAS_WP = True
except Exception:
    HAS_WP = False

try:
    from pdf2image import convert_from_path
    HAS_PDF2IMG = True
except Exception:
    HAS_PDF2IMG = False

# ── App config ───────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-me-in-production-12345')

BASE_DIR   = Path(__file__).parent
DB_PATH    = BASE_DIR / 'epaper.db'
UPLOAD_DIR = BASE_DIR / 'uploads'
PDF_DIR    = UPLOAD_DIR / 'pdfs'
PAGE_DIR   = UPLOAD_DIR / 'pages'
IMG_DIR    = BASE_DIR / 'static' / 'images'

for d in [PDF_DIR, PAGE_DIR, IMG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

ALLOWED_IMG = {'png', 'jpg', 'jpeg', 'webp'}
MAX_CONTENT = 16 * 1024 * 1024   # 16 MB

PAGE_LAYOUT = [
    (1, 'World & India',  ['world', 'india']),
    (2, 'District News',  ['district']),
    (3, 'State News',     ['state']),
    (4, 'Advertisements', ['ads']),
    (5, 'Sports',         ['sports']),
    (6, 'Movies & Entertainment', ['movies']),
]

# ── Database helpers ─────────────────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    # Initialize schema from SQL file
    with get_db() as db:
        with open(BASE_DIR / 'schema.sql') as f:
            db.executescript(f.read())

    # Ensure default admin user has a usable hashed password.
    # The shipped `schema.sql` contains a placeholder hash; replace it
    # with a proper hash for the default password `admin123` when necessary.
    admin = query('SELECT * FROM users WHERE username=?', ('admin',), one=True)
    if not admin:
        from werkzeug.security import generate_password_hash
        hashed = generate_password_hash('admin123')
        mutate(
            'INSERT INTO users (username, password, full_name, role) VALUES (?,?,?,?)',
            ('admin', hashed, 'System Admin', 'admin')
        )
    else:
        # If the existing password looks like the placeholder or is empty,
        # update it to a secure hash of `admin123` so README-specified login works.
        pw = admin['password'] if admin else None
        if not pw or pw.startswith('pbkdf2:sha256:260000$placeholder') or pw == 'placeholder':
            from werkzeug.security import generate_password_hash
            hashed = generate_password_hash('admin123')
            mutate('UPDATE users SET password=? WHERE id=?', (hashed, admin['id']))


def query(sql, args=(), one=False):
    with get_db() as db:
        cur = db.execute(sql, args)
        rows = cur.fetchall()
        return (rows[0] if rows else None) if one else rows


def mutate(sql, args=()):
    with get_db() as db:
        cur = db.execute(sql, args)
        db.commit()
        return cur.lastrowid

# ── Auth helpers ─────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def inner(*a, **kw):
        if 'user_id' not in session:
            flash('Please log in.', 'warning')
            return redirect(url_for('login'))
        return f(*a, **kw)
    return inner


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def inner(*a, **kw):
            if session.get('role') not in roles:
                flash('Access denied.', 'danger')
                return redirect(url_for('home'))
            return f(*a, **kw)
        return login_required(inner)
    return decorator


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMG

# ── AI helpers ───────────────────────────────────────────────────────────────
def ai_correct(text: str):
    """Return (corrected_text, score 0-100)."""
    if not HAS_LT or not text.strip():
        return text, 100.0
    matches = _lt.check(text)
    corrected = language_tool_python.utils.correct(text, matches)
    score = max(0.0, 100.0 - len(matches) * 2)
    return corrected, round(score, 1)

# ── PDF / page generation ────────────────────────────────────────────────────
def generate_edition(edition_id: int):
    """Build PDF from approved articles and convert to page images."""
    edition = query('SELECT * FROM editions WHERE id=?', (edition_id,), one=True)
    if not edition:
        return False

    pages_html = ''
    for page_no, page_title, categories in PAGE_LAYOUT:
        cat_placeholders = ','.join('?' * len(categories))
        articles = query(
            f"""SELECT a.*, u.full_name reporter_name
                FROM news_articles a JOIN users u ON a.reporter_id=u.id
                WHERE a.status='published'
                  AND a.category IN ({cat_placeholders})
                  AND (a.district_id=? OR a.district_id IS NULL)
                ORDER BY a.published_at DESC LIMIT 10""",
            (*categories, edition['district_id'])
        )
        pages_html += render_template(
            'pdf_page.html',
            page_no=page_no,
            page_title=page_title,
            articles=articles,
            edition=edition,
        )

    # Generate output file. Prefer PDF via WeasyPrint; otherwise save HTML fallback.
    pdf_path = PDF_DIR / f"edition_{edition_id}_{edition['edition_date']}"
    if HAS_WP:
        pdf_path = pdf_path.with_suffix('.pdf')
        try:
            WP_HTML(string=pages_html).write_pdf(str(pdf_path))
        except Exception:
            # If PDF generation fails, fall back to HTML
            pdf_path = pdf_path.with_suffix('.html')
            pdf_path.write_text(pages_html, encoding='utf-8')
    else:
        # fallback: save HTML using UTF-8 to avoid Windows encoding errors
        pdf_path = pdf_path.with_suffix('.html')
        pdf_path.write_text(pages_html, encoding='utf-8')

    mutate("UPDATE editions SET pdf_path=?, status='ready' WHERE id=?",
           (str(pdf_path), edition_id))

    # Convert pages → images (optional). If PDF exists and pdf2image/poppler available, convert.
    if pdf_path.suffix == '.pdf' and HAS_PDF2IMG:
        try:
            images = convert_from_path(str(pdf_path), dpi=150)
            for i, img in enumerate(images, 1):
                img_path = PAGE_DIR / f"ed{edition_id}_page{i}.jpg"
                img.save(str(img_path), 'JPEG', quality=85)
                mutate(
                    """INSERT OR REPLACE INTO edition_pages
                       (edition_id, page_no, page_title, image_path)
                       VALUES (?,?,?,?)""",
                    (edition_id, i, PAGE_LAYOUT[i-1][1] if i <= len(PAGE_LAYOUT) else f'Page {i}',
                     str(img_path))
                )
        except Exception:
            # Poppler/not installed or conversion failed — skip image generation
            pass
    return True

# ════════════════════════════════════════════════════════════════════════════
#  ROUTES — Public
# ════════════════════════════════════════════════════════════════════════════
@app.route('/')
def home():
    today = date.today().isoformat()
    districts = query('SELECT * FROM districts ORDER BY name')
    editions = query(
        """SELECT e.*, d.name district_name, d.code district_code
           FROM editions e JOIN districts d ON e.district_id=d.id
           WHERE e.edition_date=? AND e.status='ready'""",
        (today,)
    )
    # Build dict for quick lookup
    edition_map = {e['district_id']: e for e in editions}
    return render_template('index.html', districts=districts,
                           edition_map=edition_map, today=today)


@app.route('/viewer/<int:edition_id>')
def viewer(edition_id):
    edition = query(
        """SELECT e.*, d.name district_name
           FROM editions e JOIN districts d ON e.district_id=d.id
           WHERE e.id=?""", (edition_id,), one=True)
    if not edition:
        flash('Edition not found.', 'danger')
        return redirect(url_for('home'))
    pages = query(
        'SELECT * FROM edition_pages WHERE edition_id=? ORDER BY page_no',
        (edition_id,))
    # If no page images but an HTML fallback exists, render it inside an iframe
    if not pages and edition.get('pdf_path'):
        p = Path(edition['pdf_path'])
        if p.suffix == '.html' and p.exists():
            try:
                html = p.read_text(encoding='utf-8')
                return render_template('viewer_html.html', edition=edition, html=html)
            except Exception:
                pass
    return render_template('viewer.html', edition=edition, pages=pages)


@app.route('/download/<int:edition_id>')
def download_pdf(edition_id):
    edition = query('SELECT * FROM editions WHERE id=?', (edition_id,), one=True)
    if not edition or not edition['pdf_path']:
        flash('PDF not available.', 'warning')
        return redirect(url_for('home'))
    p = Path(edition['pdf_path'])
    if not p.exists():
        # Try resolving relative to PDF_DIR
        candidate = PDF_DIR / p.name
        if candidate.exists():
            p = candidate
        else:
            flash('PDF not available.', 'warning')
            return redirect(url_for('home'))

    # If it's an HTML fallback, send it for viewing; allow download as attachment
    if p.suffix == '.html':
        return send_from_directory(str(p.parent), p.name)
    return send_from_directory(str(p.parent), p.name, as_attachment=True)


@app.route('/admin/edition/<int:edition_id>/contents')
@role_required('editor', 'admin')
def edition_contents(edition_id):
    edition = query('SELECT * FROM editions WHERE id=?', (edition_id,), one=True)
    if not edition:
        flash('Edition not found.', 'warning')
        return redirect(url_for('admin_dashboard'))
    # Articles published for this edition's district and date
    articles = query(
        """SELECT a.*, u.full_name reporter_name
           FROM news_articles a JOIN users u ON a.reporter_id=u.id
           WHERE a.status='published' AND (a.district_id=? OR a.district_id IS NULL)
           ORDER BY a.published_at""",
        (edition['district_id'],)
    )
    # Load images for each article
    arts = []
    for a in articles:
        imgs = query('SELECT * FROM news_images WHERE article_id=?', (a['id'],))
        arts.append((a, imgs))
    district = query('SELECT name FROM districts WHERE id=?', (edition['district_id'],), one=True)
    edition_display = dict(edition)
    edition_display['district_name'] = district['name'] if district else None
    return render_template('edition_contents.html', edition=edition_display, arts=arts)


@app.route('/archive')
def archive():
    editions = query(
        """SELECT e.*, d.name district_name
           FROM editions e JOIN districts d ON e.district_id=d.id
           WHERE e.status='ready'
           ORDER BY e.edition_date DESC LIMIT 60""")
    return render_template('archive.html', editions=editions)

# ════════════════════════════════════════════════════════════════════════════
#  ROUTES — Auth
# ════════════════════════════════════════════════════════════════════════════
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        user = query('SELECT * FROM users WHERE username=?', (username,), one=True)
        if user and check_password_hash(user['password'], password):
            session.update(user_id=user['id'], username=user['username'],
                           role=user['role'], full_name=user['full_name'])
            flash(f'Welcome back, {user["full_name"]}!', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid credentials.', 'danger')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))


@app.route('/dashboard')
@login_required
def dashboard():
    role = session['role']
    if role == 'reporter':
        return redirect(url_for('reporter_dashboard'))
    if role in ('editor', 'admin'):
        return redirect(url_for('admin_dashboard'))
    return redirect(url_for('home'))

# ════════════════════════════════════════════════════════════════════════════
#  ROUTES — Reporter
# ════════════════════════════════════════════════════════════════════════════
@app.route('/reporter')
@role_required('reporter')
def reporter_dashboard():
    articles = query(
        """SELECT a.*, d.name district_name
           FROM news_articles a LEFT JOIN districts d ON a.district_id=d.id
           WHERE a.reporter_id=? ORDER BY a.created_at DESC""",
        (session['user_id'],))
    districts = query('SELECT * FROM districts ORDER BY name')
    return render_template('reporter_dashboard.html',
                           articles=articles, districts=districts)


@app.route('/reporter/submit', methods=['POST'])
@role_required('reporter')
def submit_article():
    title    = request.form['title'].strip()
    body     = request.form['body'].strip()
    category = request.form['category']
    district = request.form.get('district_id') or None

    if not title or not body:
        flash('Title and body are required.', 'warning')
        return redirect(url_for('reporter_dashboard'))

    corrected, score = ai_correct(body)

    article_id = mutate(
        """INSERT INTO news_articles
           (title, original_text, corrected_text, category, district_id,
            reporter_id, status, ai_score, submitted_at)
           VALUES (?,?,?,?,?,?,'submitted',?,?)""",
        (title, body, corrected, category, district,
         session['user_id'], score, datetime.utcnow())
    )

    # Handle image uploads
    for f in request.files.getlist('images'):
        if f and allowed_file(f.filename):
            fname = secure_filename(f.filename)
            fname = f"{article_id}_{fname}"
            save_path = IMG_DIR / fname
            f.save(str(save_path))
            mutate(
                'INSERT INTO news_images (article_id, filename) VALUES (?,?)',
                (article_id, fname))

    flash(f'Article submitted! AI Score: {score}/100', 'success')
    return redirect(url_for('reporter_dashboard'))


@app.route('/reporter/article/<int:article_id>/revive', methods=['POST'])
@role_required('reporter')
def revive_article(article_id):
    # Allow reporter to resubmit a rejected or draft article
    article = query('SELECT * FROM news_articles WHERE id=? AND reporter_id=?',
                    (article_id, session['user_id']), one=True)
    if not article:
        flash('Article not found.', 'warning')
        return redirect(url_for('reporter_dashboard'))
    if article['status'] in ('rejected', 'draft'):
        mutate("UPDATE news_articles SET status='submitted', submitted_at=? , rejection_note=NULL WHERE id=?",
               (datetime.utcnow(), article_id))
        flash('Article resubmitted for review.', 'success')
    else:
        flash('Article cannot be revived from its current state.', 'warning')
    return redirect(url_for('reporter_dashboard'))

# ════════════════════════════════════════════════════════════════════════════
#  ROUTES — Admin / Editor
# ════════════════════════════════════════════════════════════════════════════
@app.route('/admin')
@role_required('editor', 'admin')
def admin_dashboard():
    pending = query(
        """SELECT a.*, u.full_name reporter_name, d.name district_name
           FROM news_articles a
           JOIN users u ON a.reporter_id=u.id
           LEFT JOIN districts d ON a.district_id=d.id
           WHERE a.status='submitted'
           ORDER BY a.submitted_at""")
    editions = query(
        """SELECT e.*, d.name district_name
           FROM editions e JOIN districts d ON e.district_id=d.id
           ORDER BY e.edition_date DESC LIMIT 20""")
    districts = query('SELECT * FROM districts ORDER BY name')
    stats = {
        'submitted': query('SELECT COUNT(*) c FROM news_articles WHERE status="submitted"', one=True)['c'],
        'approved':  query('SELECT COUNT(*) c FROM news_articles WHERE status="approved"', one=True)['c'],
        'published': query('SELECT COUNT(*) c FROM news_articles WHERE status="published"', one=True)['c'],
    }
    return render_template('admin_dashboard.html',
                           pending=pending, editions=editions,
                           districts=districts, stats=stats)


@app.route('/admin/article/<int:article_id>/approve', methods=['POST'])
@role_required('editor', 'admin')
def approve_article(article_id):
    mutate(
        "UPDATE news_articles SET status='approved', approved_at=? WHERE id=?",
        (datetime.utcnow(), article_id))
    flash('Article approved.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/article/<int:article_id>/reject', methods=['POST'])
@role_required('editor', 'admin')
def reject_article(article_id):
    note = request.form.get('note', '')
    mutate(
        "UPDATE news_articles SET status='rejected', rejection_note=? WHERE id=?",
        (note, article_id))
    flash('Article rejected.', 'warning')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/article/<int:article_id>')
@role_required('editor', 'admin')
def view_article(article_id):
    article = query(
        """SELECT a.*, u.full_name reporter_name, d.name district_name
           FROM news_articles a
           JOIN users u ON a.reporter_id=u.id
           LEFT JOIN districts d ON a.district_id=d.id
           WHERE a.id=?""", (article_id,), one=True)
    images = query('SELECT * FROM news_images WHERE article_id=?', (article_id,))
    return render_template('article_detail.html', article=article, images=images)


@app.route('/admin/generate', methods=['POST'])
@role_required('admin')
def generate_edition_route():
    district_id  = int(request.form['district_id'])
    edition_date = request.form['edition_date']

    # Publish all approved articles for this district
    mutate(
        """UPDATE news_articles SET status='published', published_at=?
           WHERE status='approved'
             AND (district_id=? OR district_id IS NULL)""",
        (datetime.utcnow(), district_id))

    # Create edition record
    edition_id = mutate(
        """INSERT OR REPLACE INTO editions
           (edition_date, district_id, status, created_by)
           VALUES (?,?,'generating',?)""",
        (edition_date, district_id, session['user_id']))

    success = generate_edition(edition_id)
    if success:
        flash('Edition generated successfully!', 'success')
    else:
        flash('Edition created but PDF generation failed — check server logs.', 'warning')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/users')
@role_required('admin')
def manage_users():
    users = query('SELECT id, username, full_name, role, district, created_at FROM users ORDER BY role, full_name')
    districts = query('SELECT * FROM districts ORDER BY name')
    return render_template('manage_users.html', users=users, districts=districts)


@app.route('/admin/users/add', methods=['POST'])
@role_required('admin')
def add_user():
    data = request.form
    hashed = generate_password_hash(data['password'])
    try:
        mutate(
            'INSERT INTO users (username, password, full_name, role, district) VALUES (?,?,?,?,?)',
            (data['username'], hashed, data['full_name'], data['role'], data.get('district') or None))
        flash('User added.', 'success')
    except Exception as e:
        flash(f'Error: {e}', 'danger')
    return redirect(url_for('manage_users'))


@app.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@role_required('admin')
def delete_user(user_id):
    # Prevent deleting self
    if session.get('user_id') == user_id:
        flash('Cannot delete currently logged-in user.', 'warning')
        return redirect(url_for('manage_users'))
    try:
        mutate('DELETE FROM users WHERE id=?', (user_id,))
        flash('User deleted.', 'success')
    except Exception as e:
        flash(f'Error deleting user: {e}', 'danger')
    return redirect(url_for('manage_users'))


@app.route('/admin/users/<int:user_id>/edit', methods=['GET', 'POST'])
@role_required('admin')
def edit_user(user_id):
    user = query('SELECT * FROM users WHERE id=?', (user_id,), one=True)
    if not user:
        flash('User not found.', 'warning')
        return redirect(url_for('manage_users'))
    districts = query('SELECT * FROM districts ORDER BY name')
    if request.method == 'POST':
        data = request.form
        params = (data['full_name'], data['username'], data.get('district') or None, data['role'], user_id)
        try:
            mutate('UPDATE users SET full_name=?, username=?, district=?, role=? WHERE id=?', params)
            if data.get('password'):
                hashed = generate_password_hash(data['password'])
                mutate('UPDATE users SET password=? WHERE id=?', (hashed, user_id))
            flash('User updated.', 'success')
            return redirect(url_for('manage_users'))
        except Exception as e:
            flash(f'Error updating user: {e}', 'danger')
    return render_template('edit_user.html', user=user, districts=districts)


# ── API endpoints (JSON) ─────────────────────────────────────────────────────
@app.route('/api/articles')
@role_required('editor', 'admin')
def api_articles():
    status = request.args.get('status', 'submitted')
    rows = query('SELECT id, title, category, status, ai_score FROM news_articles WHERE status=?', (status,))
    return jsonify([dict(r) for r in rows])


@app.route('/api/ai-check', methods=['POST'])
@login_required
def api_ai_check():
    text = request.json.get('text', '')
    corrected, score = ai_correct(text)
    return jsonify({'corrected': corrected, 'score': score})


# ── Template context helpers ─────────────────────────────────────────────────
@app.context_processor
def inject_globals():
    # Provide a developer link placeholder for templates (can be overridden)
    return dict(now=datetime.utcnow(), today=date.today().isoformat(), developer_link=os.environ.get('DEVELOPER_LINK', '#'))


# ── Static file serving for uploads ─────────────────────────────────────────
@app.route('/uploads/pages/<path:filename>')
def serve_page(filename):
    return send_from_directory(str(PAGE_DIR), filename)


@app.route('/static/images/<path:filename>')
def serve_image(filename):
    return send_from_directory(str(IMG_DIR), filename)


# ════════════════════════════════════════════════════════════════════════════
if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
