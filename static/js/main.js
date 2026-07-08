/* ePrabha — main.js */

// ── Auto-dismiss flash messages ──────────────────────────────
document.querySelectorAll('.flash').forEach(el => {
  setTimeout(() => el.style.opacity = '0', 4000);
  setTimeout(() => el.remove(), 4400);
  Object.assign(el.style, { transition: 'opacity .4s', cursor: 'pointer' });
  el.addEventListener('click', () => el.remove());
});

// ── Latest strip duplicator (seamless marquee fallback) ──────
(function() {
  const strip = document.getElementById('latestItems');
  if (!strip) return;
  strip.innerHTML += strip.innerHTML;
})();

// ── Set today's date on date inputs ─────────────────────────
document.querySelectorAll('input[type="date"]').forEach(el => {
  if (!el.value) el.value = new Date().toISOString().split('T')[0];
});

// ── Pass today to template via data attr ─────────────────────
// (handled in Jinja; no action needed here)
