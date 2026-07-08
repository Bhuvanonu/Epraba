# ePrabha — AI-Based ePaper Publishing System

> **Developed by:** Bhuvan G R  
> **Institution:** BDT College of Engineering, Davanagere  
> **Stack:** Python Flask · SQLite · HTML/CSS/JS · WeasyPrint · pdf2image · LanguageTool AI

---

## 📌 What It Is

A full-stack, production-ready digital newspaper (ePaper) system with:

| Feature | Details |
|---|---|
| 🗺 District-wise editions | Davanagere, Belagavi, Bengaluru, Mysuru, and 4 more |
| 📖 Full-page viewer | Slide-through pages with zoom, swipe, keyboard nav, fullscreen |
| 🤖 AI grammar correction | LanguageTool checks & corrects reporter submissions |
| 📄 PDF generation | WeasyPrint renders 6-page broadsheet PDFs automatically |
| 🖼 Image conversion | pdf2image converts each page → JPEG for the viewer |
| 🔐 Role-based access | Admin · Editor · Reporter — separate dashboards |
| ✅ Editorial workflow | Submit → Review → Approve/Reject → Publish |
| ⬇ PDF download | Users can download the full edition |
| 📚 Archive | Browse past editions by district & date |

---

## 🗂 Project Structure

```
epaper/
├── app.py                  ← Flask app (all routes + logic)
├── schema.sql              ← Database schema + seed data
├── requirements.txt        ← Python dependencies
├── run.sh                  ← One-command setup & start
│
├── templates/
│   ├── base.html           ← Shared masthead/footer
│   ├── index.html          ← Home — district edition grid
│   ├── viewer.html         ← Full-page newspaper viewer
│   ├── login.html          ← CMS login page
│   ├── reporter_dashboard.html
│   ├── admin_dashboard.html
│   ├── article_detail.html ← Admin review with side-by-side AI diff
│   ├── manage_users.html
│   ├── archive.html
│   └── pdf_page.html       ← WeasyPrint newspaper page template
│
├── static/
│   ├── css/style.css       ← Full design system (broadsheet editorial)
│   ├── js/main.js          ← Flash dismiss, marquee
│   ├── js/viewer.js        ← Slide viewer + zoom + touch
│   ├── js/reporter.js      ← Word count + AI check + image preview
│   └── images/             ← Uploaded article images + placeholders
│
└── uploads/
    ├── pdfs/               ← Generated edition PDFs
    └── pages/              ← Per-page JPEG images for viewer
```

---

## 🚀 Quick Start

### 1. Prerequisites

```bash
# Ubuntu / Debian
sudo apt install python3 python3-venv python3-pip poppler-utils libpango-1.0-0

# macOS
brew install python poppler pango
```

### 2. Setup & Run

```bash
cd epaper
chmod +x run.sh
./run.sh
```

This will:
- Create a Python virtual environment
- Install all packages
- Initialize the SQLite database with 8 Karnataka districts
- Set default admin credentials
- Start the server at **http://127.0.0.1:5000**

### 3. Default Login

| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `admin123` |

---

## 👤 User Roles & Workflow

```
Reporter                Editor/Admin               System
────────                ────────────               ──────
Submit article    →     Review article       →     AI corrects text
  + images              Approve / Reject           Score 0–100
                            ↓
                        Generate Edition     →     PDF created
                                                   Pages → images
                                                   Viewer ready
```

### Reporter Dashboard
- Write and submit articles with images
- Choose category: World / India / District / State / Sports / Movies / Ads
- One-click AI grammar check with diff preview

### Admin Dashboard
- See all pending articles with AI score
- Side-by-side original vs AI-corrected text
- Approve or reject with note
- Generate PDF edition per district per date
- Manage users (add reporter/editor/admin)

---

## 📰 Edition Page Layout (Auto-Generated)

| Page | Section |
|------|---------|
| 1 | 🌍 World + 🇮🇳 India |
| 2 | 📍 District News |
| 3 | 🏛️ State News |
| 4 | 📢 Advertisements |
| 5 | 🏏 Sports |
| 6 | 🎬 Movies & Entertainment |

---

## 🗄 Database Tables

| Table | Purpose |
|---|---|
| `users` | All system users with roles |
| `districts` | 8 Karnataka districts |
| `news_articles` | Articles with AI correction + status |
| `news_images` | Images linked to articles |
| `editions` | Published editions (date × district) |
| `edition_pages` | Per-page image paths |
| `advertisements` | Ad content with validity dates |

---

## ⚙️ Configuration

Edit these variables at the top of `app.py`:

```python
app.secret_key = 'your-secret-key-here'   # Change in production!
```

For production deployment (e.g., on Render / Railway / VPS):

```bash
export SECRET_KEY="your-secure-random-key"
gunicorn app:app --bind 0.0.0.0:8000
```

---

## 🔌 API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/articles?status=submitted` | List articles by status (JSON) |
| POST | `/api/ai-check` | Check text grammar, returns corrected + score |

---

## 📦 Key Dependencies

| Package | Purpose |
|---|---|
| `flask` | Web framework |
| `werkzeug` | Password hashing, file handling |
| `language-tool-python` | AI grammar correction |
| `weasyprint` | HTML → PDF (newspaper layout) |
| `pdf2image` | PDF pages → JPEG images |
| `Pillow` | Image processing |

---

## 🎨 UI Design

- **Theme:** Light editorial broadsheet (real newspaper feel)
- **Fonts:** Playfair Display (headings) + Source Serif 4 (body) + JetBrains Mono (meta)
- **Colors:** Ink black · warm paper · accent red
- **Viewer:** Dark cinema-style stage with white page slides
- **Responsive:** Works on desktop, tablet, mobile

---

## 📈 Future Enhancements

- [ ] Push notifications for new editions
- [ ] Subscription / email alerts
- [ ] Multi-language support (Kannada)
- [ ] Ad management with expiry billing
- [ ] Reporter mobile app (Flutter)
- [ ] Cloud storage (S3) for PDFs

---

*ePrabha — ಸತ್ಯ · ಸ್ಪಷ್ಟ · ಸಮಗ್ರ*  
*Developed by Bhuvan G R · BDT College of Engineering, Davanagere*
