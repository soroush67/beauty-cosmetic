// Mobile menu toggle
const toggle = document.getElementById('navToggle');
const mobileMenu = document.getElementById('mobileMenu');
if (toggle && mobileMenu) {
  toggle.addEventListener('click', () => mobileMenu.classList.toggle('open'));
}

// Navbar scroll shadow
window.addEventListener('scroll', () => {
  const navbar = document.querySelector('.navbar');
  if (navbar) {
    navbar.style.boxShadow = window.scrollY > 10
      ? '0 4px 24px rgba(0,0,0,0.08)'
      : 'none';
  }
});

// Animated counter
function animateCounter(el) {
  const target = parseFloat(el.dataset.target);
  const suffix = el.dataset.suffix || '';
  const prefix = el.dataset.prefix || '';
  const isFloat = el.dataset.float === 'true';
  const duration = 2000;
  const steps = 60;
  const stepTime = duration / steps;
  let current = 0;
  const increment = target / steps;
  const timer = setInterval(() => {
    current += increment;
    if (current >= target) {
      current = target;
      clearInterval(timer);
    }
    el.textContent = prefix + (isFloat ? current.toFixed(1) : Math.floor(current)) + suffix;
  }, stepTime);
}

// Intersection Observer for counters
const counters = document.querySelectorAll('[data-target]');
if (counters.length) {
  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting && !entry.target.dataset.animated) {
        entry.target.dataset.animated = 'true';
        animateCounter(entry.target);
      }
    });
  }, { threshold: 0.5 });
  counters.forEach(c => observer.observe(c));
}

// Service type toggle (home vs in-salon)
const serviceToggles = document.querySelectorAll('.service-toggle-btn');
serviceToggles.forEach(btn => {
  btn.addEventListener('click', () => {
    serviceToggles.forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
  });
});

// Search focus enhancement
const searchInputs = document.querySelectorAll('.hero-search-input input');
searchInputs.forEach(input => {
  input.addEventListener('focus', () => {
    input.closest('.hero-search').style.boxShadow = '0 0 0 3px rgba(124,58,237,0.25)';
  });
  input.addEventListener('blur', () => {
    input.closest('.hero-search').style.boxShadow = 'var(--shadow-lg)';
  });
});

// Smooth scroll for anchor links
document.querySelectorAll('a[href^="#"]').forEach(a => {
  a.addEventListener('click', e => {
    const target = document.querySelector(a.getAttribute('href'));
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      if (mobileMenu) mobileMenu.classList.remove('open');
    }
  });
});

// Scroll reveal
const revealEls = document.querySelectorAll('.feature-card, .salon-card, .step-card, .testimonial-card, .b2b-card, .revenue-card, .trust-card');
const revealObserver = new IntersectionObserver(entries => {
  entries.forEach((entry, i) => {
    if (entry.isIntersecting) {
      setTimeout(() => {
        entry.target.style.opacity = '1';
        entry.target.style.transform = 'translateY(0)';
      }, i * 80);
      revealObserver.unobserve(entry.target);
    }
  });
}, { threshold: 0.1 });

revealEls.forEach(el => {
  el.style.opacity = '0';
  el.style.transform = 'translateY(24px)';
  el.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
  revealObserver.observe(el);
});
