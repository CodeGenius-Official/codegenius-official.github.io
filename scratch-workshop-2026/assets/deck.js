/* Tiny slide engine: ←/→ or Space to move, F full screen, N notes, Home/End. */
(function () {
  const stage = document.querySelector('.stage');
  const slides = Array.from(document.querySelectorAll('.slide'));
  const bar = document.querySelector('.bar');
  const counter = document.querySelector('.counter');
  const panel = document.querySelector('.notes-panel');
  let i = 0;

  function fit() {
    const s = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    stage.style.transform = `translate(-50%, -50%) scale(${s})`;
  }

  function show(n, revealAll) {
    i = Math.max(0, Math.min(slides.length - 1, n));
    slides.forEach((s, k) => s.classList.toggle('active', k === i));
    slides[i].querySelectorAll('.frag').forEach(f => f.classList.toggle('on', !!revealAll));
    counter.textContent = `${i + 1} / ${slides.length}`;
    bar.style.width = `${((i + 1) / slides.length) * 100}%`;
    const notes = slides[i].querySelector('.notes');
    panel.innerHTML = notes ? notes.innerHTML : '<i>(no notes)</i>';
    history.replaceState(null, '', '#' + (i + 1));
  }

  function next() {
    const f = slides[i].querySelector('.frag:not(.on)');
    if (f) { f.classList.add('on'); return; }
    if (i < slides.length - 1) show(i + 1);
  }
  function prev() { if (i > 0) show(i - 1, true); }

  document.addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    const k = e.key;
    if (k === 'ArrowRight' || k === 'PageDown' || k === ' ' || k === 'Enter') { e.preventDefault(); next(); }
    else if (k === 'ArrowLeft' || k === 'PageUp' || k === 'Backspace') { e.preventDefault(); prev(); }
    else if (k === 'Home') show(0);
    else if (k === 'End') show(slides.length - 1, true);
    else if (k === 'n' || k === 'N') panel.classList.toggle('open');
    else if (k === 'f' || k === 'F') toggleFull();
  });
  stage.addEventListener('click', e => { if (!e.target.closest('a, button')) next(); });

  function toggleFull() {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen().catch(() => {});
    else document.exitFullscreen();
  }
  document.querySelector('[data-act=prev]').onclick = prev;
  document.querySelector('[data-act=next]').onclick = next;
  document.querySelector('[data-act=notes]').onclick = () => panel.classList.toggle('open');
  document.querySelector('[data-act=full]').onclick = toggleFull;

  window.addEventListener('resize', fit);
  fit();
  const start = parseInt((location.hash || '#1').slice(1), 10);
  show(isNaN(start) ? 0 : start - 1);

  // Render Scratch block code when the scratchblocks library is available (needs internet).
  if (window.scratchblocks) {
    window.scratchblocks.renderMatching('pre.blocks', { style: 'scratch3', languages: ['en'], scale: 1.0 });
  }

  // Layout self-check: open the page with ?check to list slides whose content runs past the bottom margin.
  if (location.search.includes('check')) {
    setTimeout(() => {
      const out = [];
      slides.forEach((s, k) => {
        show(k, true);
        const top = s.getBoundingClientRect().top;
        const scale = s.getBoundingClientRect().height / 1080;
        let maxBottom = 0;
        s.querySelectorAll('*').forEach(el => {
          if (el.closest('.notes')) return;
          const r = el.getBoundingClientRect();
          if (r.height) maxBottom = Math.max(maxBottom, (r.bottom - top) / scale);
        });
        out.push(`slide ${k + 1}: bottom ${Math.round(maxBottom)}${maxBottom > 1040 ? '  <-- OVERFLOW' : ''}`);
      });
      const pre = document.createElement('pre');
      pre.id = 'check';
      pre.textContent = out.join('\n');
      document.body.appendChild(pre);
    }, 1500);
  }
})();
