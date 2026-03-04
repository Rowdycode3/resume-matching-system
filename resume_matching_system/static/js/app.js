/**
 * ResuMatch AI — Global App JavaScript
 * Handles: sidebar toggle, live stats polling, score-ring rendering
 */

'use strict';

// ── Sidebar toggle ────────────────────────────────────────────────────────────
(function initSidebar() {
  const sidebar  = document.getElementById('sidebar');
  const toggle   = document.getElementById('sidebarToggle');
  const main     = document.getElementById('mainContent');

  if (!toggle || !sidebar) return;

  toggle.addEventListener('click', () => {
    sidebar.classList.toggle('open');
  });

  // Close sidebar when clicking main content on mobile
  main && main.addEventListener('click', () => {
    if (window.innerWidth <= 900 && sidebar.classList.contains('open')) {
      sidebar.classList.remove('open');
    }
  });
})();

// ── Live Stat Counter (topbar) ────────────────────────────────────────────────
(function pollStats() {
  const elResumes = document.getElementById('statResumes');
  const elJobs    = document.getElementById('statJobs');

  if (!elResumes && !elJobs) return;

  async function fetchStats() {
    try {
      const resp = await fetch('/api/stats');
      if (!resp.ok) return;
      const data = await resp.json();
      if (elResumes) elResumes.textContent = data.total_resumes ?? '—';
      if (elJobs)    elJobs.textContent    = data.total_jobs    ?? '—';
    } catch (_) {/* network error — silent */}
  }

  fetchStats();
  setInterval(fetchStats, 30_000);
})();

// ── Score ring renderer ───────────────────────────────────────────────────────
/**
 * Draws an SVG arc ring around .score-circle elements.
 * Usage: each element should have data-score="72.5" attribute.
 */
function renderScoreRings() {
  document.querySelectorAll('.score-circle[data-score]').forEach(el => {
    const score = parseFloat(el.dataset.score) || 0;
    const color = scoreColor(score);
    const r = 32, cx = 36, cy = 36, circ = 2 * Math.PI * r;
    const offset = circ - (score / 100) * circ;

    el.style.background = 'none';
    el.innerHTML = `
      <svg width="72" height="72" style="position:absolute;inset:0;transform:rotate(-90deg)">
        <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="rgba(255,255,255,.06)" stroke-width="5"/>
        <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${color}"
                stroke-width="5" stroke-linecap="round"
                stroke-dasharray="${circ}" stroke-dashoffset="${offset}"
                style="transition:stroke-dashoffset .8s cubic-bezier(.4,0,.2,1)"/>
      </svg>
      <div class="score-circle-inner" style="position:relative">
        <div style="font-size:14px;font-weight:800;color:${color}">${Math.round(score)}%</div>
        <div class="score-circle-label">match</div>
      </div>`;
  });
}

function scoreColor(score) {
  if (score >= 80) return '#34d399';  // green
  if (score >= 60) return '#60a5fa';  // blue
  if (score >= 40) return '#fb923c';  // orange
  return '#f87171';                   // red
}

function scoreClass(score) {
  if (score >= 80) return 'excellent';
  if (score >= 60) return 'good';
  if (score >= 40) return 'fair';
  return 'poor';
}

// ── Toast helper ──────────────────────────────────────────────────────────────
function showToast(message, type = 'success') {
  const existing = document.getElementById('rma-toast');
  if (existing) existing.remove();

  const toast = document.createElement('div');
  toast.id = 'rma-toast';
  toast.style.cssText = `
    position:fixed; bottom:24px; right:24px; z-index:9999;
    padding:12px 20px; border-radius:10px;
    font-size:13px; font-weight:600;
    display:flex; align-items:center; gap:10px;
    animation: fadeInUp .3s ease;
    box-shadow: 0 8px 24px rgba(0,0,0,.4);
    max-width:340px;
  `;
  const isSuccess = type === 'success';
  toast.style.background = isSuccess ? 'rgba(52,211,153,.15)' : 'rgba(248,113,113,.15)';
  toast.style.border      = `1px solid ${isSuccess ? 'rgba(52,211,153,.35)' : 'rgba(248,113,113,.35)'}`;
  toast.style.color       = isSuccess ? '#34d399' : '#f87171';

  toast.innerHTML = `
    <i class="bi bi-${isSuccess ? 'check-circle-fill' : 'exclamation-triangle-fill'}" style="font-size:16px"></i>
    <span>${message}</span>`;

  document.body.appendChild(toast);
  setTimeout(() => { toast.style.opacity = '0'; toast.style.transition = 'opacity .4s'; }, 3500);
  setTimeout(() => toast.remove(), 4000);
}

// ── Expose globally ───────────────────────────────────────────────────────────
window.RMA = { renderScoreRings, scoreColor, scoreClass, showToast };

// Run rings on DOMContentLoaded
document.addEventListener('DOMContentLoaded', () => {
  renderScoreRings();
});
