/* Joy Udoh portfolio: shared behaviour. No dependencies. */
(function () {
  'use strict';
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* Mobile navigation */
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.getElementById('site-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      var open = nav.classList.toggle('is-open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    nav.addEventListener('click', function (e) {
      if (e.target.closest('a')) { nav.classList.remove('is-open'); toggle.setAttribute('aria-expanded', 'false'); }
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && nav.classList.contains('is-open')) { nav.classList.remove('is-open'); toggle.setAttribute('aria-expanded', 'false'); toggle.focus(); }
    });
  }

  /* Header gets a rule once the page scrolls */
  var head = document.querySelector('.site-head');
  if (head) {
    var onScroll = function () { head.classList.toggle('is-scrolled', window.scrollY > 8); };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  /* Fleet board: one square per client site, lit in a single wave on load */
  var fleet = document.querySelector('[data-fleet]');
  if (fleet) {
    var grid = fleet.querySelector('.fleet-grid');
    var total = parseInt(fleet.getAttribute('data-fleet'), 10) || 90;
    
    var frag = document.createDocumentFragment();
    for (var i = 0; i < total; i++) {
      var sq = document.createElement('i');
      sq.style.setProperty('--n', i);
      frag.appendChild(sq);
    }
    grid.appendChild(frag);
    if (!reduce) {
      fleet.classList.add('is-booting');
      requestAnimationFrame(function () { requestAnimationFrame(function () { fleet.classList.remove('is-booting'); }); });
    }
  }

  /* Long screenshots scroll at a steady speed whatever their height */
  function setScrollSpeed(img) {
    var run = function () {
      if (!img.naturalWidth) return;
      var ratio = img.naturalHeight / img.naturalWidth;
      img.style.setProperty('--dur', Math.min(Math.max(ratio * 1.6, 3), 14).toFixed(1) + 's');
    };
    if (img.complete) run(); else img.addEventListener('load', run);
  }
  document.querySelectorAll('img.scrolls').forEach(setScrollSpeed);
  window.JU = window.JU || {};
  window.JU.setScrollSpeed = setScrollSpeed;

  /* Contact form composes an email in the visitor's own mail app */
  var form = document.querySelector('[data-mail-form]');
  if (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var err = form.querySelector('.err');
      var name = form.elements.name.value.trim();
      var email = form.elements.email.value.trim();
      var msg = form.elements.message.value.trim();
      if (!name || !email || !msg) { err.textContent = 'Add your name, email and a short message, then try again.'; return; }
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { err.textContent = 'That email address looks incomplete. Check it and try again.'; return; }
      err.textContent = '';
      var subject = 'Portfolio enquiry from ' + name;
      var body = msg + '\n\n' + name + '\n' + email + (form.elements.company && form.elements.company.value ? '\n' + form.elements.company.value : '');
      window.location.href = 'mailto:joyflourish2022@gmail.com?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
    });
  }

  document.querySelectorAll('[data-year]').forEach(function (el) { el.textContent = new Date().getFullYear(); });
})();
