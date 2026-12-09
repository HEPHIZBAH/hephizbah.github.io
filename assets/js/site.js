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

  /* Contact form: sends straight to Joy's inbox through FormSubmit (formsubmit.co).
     If the service cannot be reached, it falls back to the visitor's own email app. */
  var MAIL_TO = 'joyflourish2022@gmail.com';
  var form = document.querySelector('[data-mail-form]');
  if (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var err = form.querySelector('.err');
      var btn = form.querySelector('button[type="submit"]');
      var name = form.elements.name.value.trim();
      var email = form.elements.email.value.trim();
      var company = form.elements.company ? form.elements.company.value.trim() : '';
      var msg = form.elements.message.value.trim();
      if (!name || !email || !msg) { err.textContent = 'Add your name, email and a short message, then try again.'; return; }
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { err.textContent = 'That email address looks incomplete. Check it and try again.'; return; }
      if (form.elements._honey && form.elements._honey.value) return;
      err.textContent = '';
      btn.disabled = true; btn.textContent = 'Sending...';
      var subject = 'Portfolio enquiry from ' + name;

      function fallback() {
        var body = msg + '\n\n' + name + '\n' + email + (company ? '\n' + company : '');
        err.textContent = 'The form could not send just now, so your email app is opening with the message filled in.';
        btn.disabled = false; btn.textContent = 'Send message';
        window.location.href = 'mailto:' + MAIL_TO + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
      }

      fetch('https://formsubmit.co/ajax/' + MAIL_TO, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify({ name: name, email: email, company: company, message: msg, _subject: subject, _replyto: email, _template: 'table' })
      })
        .then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
        .then(function (data) {
          if (data && (data.success === true || data.success === 'true')) {
            var done = document.querySelector('[data-form-done]');
            form.hidden = true; form.style.display = 'none';
            if (done) { done.hidden = false; done.focus(); }
          } else { fallback(); }
        })
        .catch(fallback);
    });
  }

  document.querySelectorAll('[data-year]').forEach(function (el) { el.textContent = new Date().getFullYear(); });
})();
