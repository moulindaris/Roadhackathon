/* ══════════════════════════════════════════════════════════════════════════════
   RoadWatch AI — Core JS Utilities
   ══════════════════════════════════════════════════════════════════════════════ */

// ── Navbar scroll effect ──────────────────────────────────────────────────────
const navbar = document.getElementById('navbar');
const annoBar = document.getElementById('announcement-bar');
window.addEventListener('scroll', () => {
  const scrolled = window.scrollY > 10;
  navbar.classList.toggle('scrolled', scrolled);
  document.body.classList.toggle('nav-scrolled', scrolled);
  if (annoBar) annoBar.style.opacity = scrolled ? '0' : '1';
}, { passive: true });

// ── Mobile hamburger ──────────────────────────────────────────────────────────
const hamburger  = document.getElementById('hamburger');
const mobileMenu = document.getElementById('mobile-menu');
hamburger?.addEventListener('click', () => {
  mobileMenu.classList.toggle('hidden');
});

// ── Toast notifications ───────────────────────────────────────────────────────
function showToast(message, type = 'info', duration = 3500) {
  const container = document.getElementById('toast-container');
  if (!container) return;

  const icons = { success: 'fa-circle-check', error: 'fa-circle-exclamation', info: 'fa-circle-info' };
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `<i class="fa-solid ${icons[type] || icons.info}"></i><span>${message}</span>`;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.animation = 'toastOut 0.25s ease forwards';
    setTimeout(() => toast.remove(), 250);
  }, duration);
}

// ── Animated counter ──────────────────────────────────────────────────────────
function animateCounter(el, target, duration = 1800) {
  const start = performance.now();
  const update = now => {
    const elapsed  = now - start;
    const progress = Math.min(elapsed / duration, 1);
    const ease     = 1 - Math.pow(1 - progress, 3); // ease-out cubic
    el.textContent = Math.floor(ease * target).toLocaleString('en-IN');
    if (progress < 1) requestAnimationFrame(update);
  };
  requestAnimationFrame(update);
}

// Trigger counters when in viewport
if ('IntersectionObserver' in window) {
  const io = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const el = entry.target;
        animateCounter(el, parseInt(el.dataset.target, 10) || 0);
        io.unobserve(el);
      }
    });
  }, { threshold: 0.3 });

  document.querySelectorAll('[data-target]').forEach(el => io.observe(el));
}

// ── Scroll-reveal animations (works on all pages) ────────────────────────────
if ('IntersectionObserver' in window) {
  const revealIO = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        revealIO.unobserve(entry.target);
      }
    });
  }, { threshold: 0.08, rootMargin: '0px 0px -40px 0px' });

  document.querySelectorAll('.reveal').forEach(el => revealIO.observe(el));
}

// ── Mouse-follow radial glow on .feature-card ─────────────────────────────────
document.querySelectorAll('.feature-card').forEach(card => {
  card.addEventListener('mousemove', e => {
    const r = card.getBoundingClientRect();
    card.style.setProperty('--mouse-x', ((e.clientX - r.left) / r.width  * 100) + '%');
    card.style.setProperty('--mouse-y', ((e.clientY - r.top)  / r.height * 100) + '%');
  });
});

// ── Expose globally ───────────────────────────────────────────────────────────
window.showToast       = showToast;
window.animateCounter  = animateCounter;
