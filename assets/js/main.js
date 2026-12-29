// Huizhong Wire Mesh - English site (v3)
(function () {
  var body = document.body;
  var root = body.getAttribute('data-root') || '';
  var gaId = body.getAttribute('data-ga4') || '';
  var waLink = document.querySelector('.wa-float');
  var waHref = waLink ? waLink.href : '#';

  // ---------- mobile nav
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.querySelector('.main-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  // ---------- product gallery
  var main = document.getElementById('galleryMain');
  if (main) {
    document.querySelectorAll('.thumb').forEach(function (btn) {
      btn.addEventListener('click', function () {
        document.querySelectorAll('.thumb').forEach(function (b) { b.classList.remove('is-active'); });
        btn.classList.add('is-active');
        main.src = btn.getAttribute('data-src');
        var badge = document.getElementById('renderBadge');
        if (badge) { badge.style.display = btn.getAttribute('data-src').indexOf('/render/') > -1 ? '' : 'none'; }
      });
    });
  }

  // ---------- back to top
  var top = document.querySelector('.to-top');
  if (top) {
    top.addEventListener('click', function (ev) {
      ev.preventDefault();
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }

  // ---------- analytics (loaded only after consent)
  function loadGA(id) {
    if (!id || window.__hzGaLoaded) return;
    window.__hzGaLoaded = true;
    window['ga-disable-' + id] = false;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', id, { anonymize_ip: true });
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id);
    document.head.appendChild(s);
  }

  // ---------- cookie consent
  var KEY = 'hz_consent';
  var banner = document.getElementById('cookieBanner');
  function getConsent() {
    try { return window.localStorage.getItem(KEY); } catch (e) { return null; }
  }
  function setConsent(v) {
    try { window.localStorage.setItem(KEY, v); } catch (e) {}
  }
  function showBanner(show) {
    if (banner) banner.hidden = !show;
  }
  if (banner) {
    var c = getConsent();
    if (c === 'all') {
      loadGA(gaId);
    } else if (c !== 'essential') {
      showBanner(true);
    }
    banner.querySelectorAll('[data-consent]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var v = btn.getAttribute('data-consent');
        setConsent(v);
        showBanner(false);
        if (v === 'all') {
          loadGA(gaId);
        } else if (gaId) {
          window['ga-disable-' + gaId] = true;
        }
      });
    });
  }
  document.querySelectorAll('[data-cookie-settings]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      try { window.localStorage.removeItem(KEY); } catch (e) {}
      if (gaId) window['ga-disable-' + gaId] = true;
      showBanner(true);
    });
  });

  // ---------- inquiry form (AJAX, progressive)
  document.querySelectorAll('form[data-ajax]').forEach(function (form) {
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var status = form.querySelector('.form-status');
      if (!form.checkValidity()) {
        form.reportValidity();
        return;
      }
      var fileInput = form.querySelector('input[type="file"]');
      if (fileInput && fileInput.files && fileInput.files.length) {
        var maxBytes = parseInt(fileInput.getAttribute('data-max') || '8388608', 10);
        if (fileInput.files[0].size > maxBytes) {
          if (status) { status.className = 'form-status err'; status.textContent = 'The file is larger than 8 MB. Please upload a smaller file or send it by email / WhatsApp.'; }
          return;
        }
      }
      var btn = form.querySelector('button[type="submit"]');
      var orig = btn ? btn.textContent : '';
      if (btn) { btn.disabled = true; btn.textContent = 'Sending…'; }
      if (status) { status.className = 'form-status'; status.textContent = ''; }

      function fail(msg) {
        if (!status) return;
        status.className = 'form-status err';
        status.innerHTML = msg + ' You can also message us on <a href="' + waHref + '" target="_blank" rel="noopener">WhatsApp</a>.';
      }

      if (window.location.protocol === 'file:') {
        if (btn) { btn.disabled = false; btn.textContent = orig; }
        fail('This is a local preview, so the form cannot send yet. It works once the site is published on Cloudflare Pages with the /api/inquiry function enabled.');
        return;
      }

      fetch(form.action, { method: 'POST', body: new FormData(form), headers: { 'Accept': 'application/json' } })
        .then(function (r) {
          return r.text().then(function (t) {
            var j = null;
            try { j = JSON.parse(t); } catch (e) {}
            if ((r.status === 404 || r.status === 405 || r.status === 501) && !j) {
              var e404 = new Error('endpoint missing');
              e404.endpointMissing = true;
              throw e404;
            }
            if (!r.ok || !j || !j.ok) { throw new Error((j && j.message) || ('HTTP ' + r.status)); }
            return j;
          });
        })
        .then(function (j) {
          if (status) {
            status.className = 'form-status ok';
            status.textContent = j.message || 'Thank you — your inquiry has been sent. We will reply within 24 working hours.';
          }
          form.reset();
          if (window.gtag) { window.gtag('event', 'generate_lead', { form_id: form.id || 'inquiry' }); }
        })
        .catch(function (err) {
          if (err && err.endpointMissing) {
            fail('The online form service is not active on this address yet, so your message was not sent. Please contact us on');
            return;
          }
          fail('Sorry, the message could not be sent (' + String((err && err.message) || err).replace(/[<>]/g, '') + ').');
        })
        .then(function () {
          if (btn) { btn.disabled = false; btn.textContent = orig; }
        });
    });
  });

  // ---------- v3: sticky header shadow
  var headerEl = document.querySelector('.site-header');
  if (headerEl) {
    var onScroll = function () { headerEl.classList.toggle('is-stuck', window.scrollY > 8); };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  // ---------- v3: scroll reveal
  var reveals = document.querySelectorAll('[data-reveal]');
  if (reveals.length && 'IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add('is-in'); io.unobserve(en.target); }
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add('is-in'); });
  }

  // ---------- v3: stat count-up
  var counters = document.querySelectorAll('[data-count]');
  function animateCount(el) {
    var target = parseInt(el.getAttribute('data-count'), 10) || 0;
    var suffix = el.getAttribute('data-suffix') || '';
    var dur = 1100, t0 = null;
    function step(ts) {
      if (!t0) t0 = ts;
      var k = Math.min(1, (ts - t0) / dur);
      var eased = 1 - Math.pow(1 - k, 3);
      var val = Math.round(target * eased);
      el.textContent = val.toLocaleString('en-US') + suffix;
      if (k < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }
  if (counters.length && 'IntersectionObserver' in window && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    var cio = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { animateCount(en.target); cio.unobserve(en.target); }
      });
    }, { threshold: 0.4 });
    counters.forEach(function (el) { cio.observe(el); });
  }

  // ---------- v3: hero parallax (pointer only, subtle)
  var pv = document.querySelector('[data-parallax]');
  if (pv && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    pv.addEventListener('pointermove', function (ev) {
      var r = pv.getBoundingClientRect();
      var mx = ((ev.clientX - r.left) / r.width - 0.5) * 2;
      var my = ((ev.clientY - r.top) / r.height - 0.5) * 2;
      pv.style.setProperty('--mx', mx.toFixed(3));
      pv.style.setProperty('--my', my.toFixed(3));
      pv.querySelectorAll('.hv-card').forEach(function (c) {
        c.style.setProperty('--depth', (parseFloat(c.getAttribute('data-depth')) * -0.9).toFixed(1));
      });
    });
    pv.addEventListener('pointerleave', function () {
      pv.style.setProperty('--mx', 0);
      pv.style.setProperty('--my', 0);
    });
  }
})();
