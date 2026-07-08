/* ePrabha — reporter.js */

(function () {
  // ── Word count ──────────────────────────────────────────────
  const bodyArea  = document.getElementById('bodyArea');
  const wordCount = document.getElementById('wordCount');

  function updateCount() {
    const words = bodyArea.value.trim().split(/\s+/).filter(Boolean).length;
    wordCount.textContent = words + ' word' + (words !== 1 ? 's' : '');
  }

  bodyArea?.addEventListener('input', updateCount);

  // ── AI Grammar Check ────────────────────────────────────────
  const aiBtn    = document.getElementById('aiCheckBtn');
  const aiResult = document.getElementById('aiResult');

  aiBtn?.addEventListener('click', async () => {
    const text = bodyArea.value.trim();
    if (!text) { alert('Please write some content first.'); return; }

    aiBtn.disabled = true;
    aiBtn.textContent = '🤖 Checking…';

    try {
      const res  = await fetch('/api/ai-check', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      });
      const data = await res.json();

      aiResult.style.display = 'block';
      aiResult.innerHTML = `
        <strong>AI Score: ${data.score}/100</strong><br>
        <hr style="margin:.5rem 0">
        <p style="white-space:pre-wrap">${data.corrected}</p>
        <button id="applyAI" class="btn btn--sm btn--outline" style="margin-top:.5rem">
          ✅ Apply corrected text
        </button>
      `;

      document.getElementById('applyAI')?.addEventListener('click', () => {
        bodyArea.value = data.corrected;
        updateCount();
        aiResult.style.display = 'none';
      });
    } catch (e) {
      aiResult.style.display = 'block';
      aiResult.textContent   = 'AI check unavailable — please review manually.';
      aiResult.style.background = '#fdeaea';
    } finally {
      aiBtn.disabled   = false;
      aiBtn.textContent = '🤖 AI Grammar Check';
    }
  });

  // ── Image previews ──────────────────────────────────────────
  const imgInput    = document.getElementById('imgInput');
  const imgPreviews = document.getElementById('imgPreviews');

  imgInput?.addEventListener('change', function () {
    imgPreviews.innerHTML = '';
    Array.from(this.files).forEach(file => {
      const reader = new FileReader();
      reader.onload = e => {
        const img = document.createElement('img');
        img.src   = e.target.result;
        img.title = file.name;
        imgPreviews.appendChild(img);
      };
      reader.readAsDataURL(file);
    });
  });

  // Drag-over style for file drop
  const fileDrop = document.getElementById('fileDrop');
  fileDrop?.addEventListener('dragover', e => { e.preventDefault(); fileDrop.style.borderColor = '#111'; });
  fileDrop?.addEventListener('dragleave', ()  => { fileDrop.style.borderColor = ''; });
})();
