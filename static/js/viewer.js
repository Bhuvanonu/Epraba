/* ePrabha — viewer.js */

(function () {
  const track      = document.getElementById('viewerTrack');
  const stage      = document.getElementById('viewerStage');
  const thumbBtns  = document.querySelectorAll('.thumb-btn');
  const zoomLabel  = document.getElementById('zoomLabel');
  const btnPrev    = document.getElementById('btnPrev');
  const btnNext    = document.getElementById('btnNext');
  const btnZoomIn  = document.getElementById('btnZoomIn');
  const btnZoomOut = document.getElementById('btnZoomOut');
  const btnFull    = document.getElementById('btnFullscreen');

  const slides = document.querySelectorAll('.viewer-slide');
  let current = 0;
  let zoom = 1.0;

  function goTo(idx) {
    if (idx < 0 || idx >= slides.length) return;
    current = idx;

    // Slide to correct position
    const slideWidth = slides[0].offsetWidth + 32; // gap
    track.style.transform = `translateX(-${current * slideWidth}px) scale(${zoom})`;
    track.style.transformOrigin = 'top center';

    // Update thumb active state
    thumbBtns.forEach((b, i) => b.classList.toggle('thumb-btn--active', i === current));

    // Disable prev/next
    btnPrev.disabled = current === 0;
    btnNext.disabled = current === slides.length - 1;
    btnPrev.style.opacity = current === 0 ? '.4' : '1';
    btnNext.style.opacity = current === slides.length - 1 ? '.4' : '1';
  }

  function applyZoom() {
    const slideWidth = slides[0].offsetWidth + 32;
    track.style.transform = `translateX(-${current * slideWidth}px) scale(${zoom})`;
    track.style.transformOrigin = 'top center';
    zoomLabel.textContent = Math.round(zoom * 100) + '%';
  }

  // Thumb clicks
  thumbBtns.forEach((btn, i) => btn.addEventListener('click', () => goTo(i)));

  // Prev / Next
  btnPrev.addEventListener('click', () => goTo(current - 1));
  btnNext.addEventListener('click', () => goTo(current + 1));

  // Keyboard navigation
  document.addEventListener('keydown', e => {
    if (e.key === 'ArrowRight') goTo(current + 1);
    if (e.key === 'ArrowLeft')  goTo(current - 1);
    if (e.key === '+')          { zoom = Math.min(zoom + 0.15, 2.5); applyZoom(); }
    if (e.key === '-')          { zoom = Math.max(zoom - 0.15, 0.4); applyZoom(); }
  });

  // Zoom buttons
  btnZoomIn.addEventListener('click',  () => { zoom = Math.min(zoom + 0.15, 2.5); applyZoom(); });
  btnZoomOut.addEventListener('click', () => { zoom = Math.max(zoom - 0.15, 0.4); applyZoom(); });

  // Fullscreen
  btnFull.addEventListener('click', () => {
    const el = document.getElementById('viewerShell');
    if (!document.fullscreenElement) el.requestFullscreen?.();
    else document.exitFullscreen?.();
  });

  // Touch swipe support
  let touchStartX = 0;
  stage.addEventListener('touchstart', e => { touchStartX = e.touches[0].clientX; }, { passive: true });
  stage.addEventListener('touchend', e => {
    const dx = e.changedTouches[0].clientX - touchStartX;
    if (dx < -50)  goTo(current + 1);
    if (dx > 50)   goTo(current - 1);
  });

  // Init
  goTo(0);
})();
