#!/bin/bash
# ═══════════════════════════════════════════════════════════════
#  ePrabha ePaper System — Setup & Run Script
#  Author: Bhuvan G R · BDT College of Engineering, Davanagere
# ═══════════════════════════════════════════════════════════════

set -e

echo ""
echo "╔═══════════════════════════════════════╗"
echo "║   ePrabha ePaper System — Setup       ║"
echo "║   Bhuvan G R · BDT College, Davanagere║"
echo "╚═══════════════════════════════════════╝"
echo ""

# 1. Create virtual environment
if [ ! -d "venv" ]; then
  echo "→ Creating Python virtual environment…"
  python3 -m venv venv
fi

source venv/bin/activate
echo "→ Virtual environment active."

# 2. Install dependencies
echo "→ Installing Python packages…"
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "   ✔ Packages installed."

# 3. System deps reminder (for pdf2image / weasyprint)
echo ""
echo "⚠  If PDF generation fails, install system deps:"
echo "   Ubuntu/Debian:  sudo apt install poppler-utils libpango-1.0-0"
echo "   macOS:          brew install poppler pango"
echo ""

# 4. Initialize database
echo "→ Initializing database…"
python3 -c "
from app import init_db, mutate
from werkzeug.security import generate_password_hash
init_db()
# Reset admin password to 'admin123'
mutate(
  \"UPDATE users SET password=? WHERE username='admin'\",
  (generate_password_hash('admin123'),)
)
print('   ✔ Database ready. Admin → username: admin  password: admin123')
"

# 5. Create placeholder SVG
mkdir -p static/images
cat > static/images/placeholder.svg << 'SVGEOF'
<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200" viewBox="0 0 300 200">
  <rect width="300" height="200" fill="#f2ede3"/>
  <text x="150" y="95"  text-anchor="middle" font-family="Georgia" font-size="40" fill="#ccc">📰</text>
  <text x="150" y="125" text-anchor="middle" font-family="Georgia" font-size="12" fill="#aaa">Edition not published</text>
</svg>
SVGEOF
echo "   ✔ Placeholder image created."

# 6. Start
echo ""
echo "═══════════════════════════════════════"
echo "  Starting ePrabha on http://127.0.0.1:5000"
echo "  Press Ctrl+C to stop."
echo "═══════════════════════════════════════"
echo ""

python3 app.py
