/*
 * Live job offers from Key4Nova's CRM on the careers pages (/offres/, /nl/vacatures/,
 * /en/careers/). Replaces the page's static "no offers right now" message with the offers
 * recruiters published ("Website: Published" on a job), newest first, in the site's card
 * markup, then asks site.js to rebuild its filters.
 *
 * The feed is a read-only Supabase view (public_job_offers) exposing title, sector, place,
 * contract details and the recruiter-reviewed text per language - never the client.
 * When the feed is empty, unreachable or too slow, the static message stays.
 */
(function () {
  'use strict';

  var FEED_URL = 'https://vouupibtbcxlcuwqrnhq.supabase.co/rest/v1/public_job_offers';
  // Supabase's publishable key: designed to sit in a web page. It can read the published
  // offers and nothing else in the CRM. Never put any other Supabase key in this site.
  var PUBLIC_KEY = 'sb_publishable_rYbBlhO4y_hpiwNG3NggRQ_2ZjCtQVs';
  var pageManifest = {};
  var locations = {};
  function localizeLocation(value) {
    var translations = locations[(value || "").trim().toLocaleLowerCase()];
    return translations ? translations[lang] || value : value;
  }
  var EXCERPT = 220;
  var TIMEOUT = 8000;

  var list = document.getElementById('job-list');
  if (!list || !window.fetch) return;

  var lang = document.documentElement.lang || 'fr';
  var words = {
    fr: { via: 'Via Key4Nova', read: 'Lire la suite', apply: 'Postuler', subject: 'Candidature', ref: 'réf.',
          modes: { Remote: 'Télétravail', Hybrid: 'Hybride', 'On-site': 'Sur site' } },
    nl: { via: 'Via Key4Nova', read: 'Meer lezen', apply: 'Solliciteren', subject: 'Sollicitatie', ref: 'ref.',
          modes: { Remote: 'Op afstand', Hybrid: 'Hybride', 'On-site': 'Op locatie' } },
    en: { via: 'Via Key4Nova', read: 'Read more', apply: 'Apply', subject: 'Application', ref: 'ref.',
          modes: {} },
  }[lang] || null;
  if (!words) return;

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    // textContent, never innerHTML: the feed is data, not markup.
    if (text) node.textContent = text;
    return node;
  }

  // The reviewed text in the page's language, else another language; texts exist only
  // once someone generated "Job content" for the job in the CRM.
  function textFor(offer) {
    var order = [lang, 'fr', 'nl', 'en'];
    for (var i = 0; i < order.length; i++) {
      var text = offer['text_' + order[i]];
      if (typeof text === 'string' && text.trim()) return text.trim();
    }
    return '';
  }

  function flat(text) {
    return text.replace(/\s+/g, ' ').trim();
  }

  // Short texts keep their line breaks; long ones become a one-paragraph excerpt.
  function excerpt(text) {
    if (flat(text).length <= EXCERPT) return text;
    var cut = flat(text).slice(0, EXCERPT);
    var space = cut.lastIndexOf(' ');
    return (space > 0 ? cut.slice(0, space) : cut) + '…';
  }

  function card(offer) {
    var place = localizeLocation(offer.location || offer.region || '');
    var mode = offer.work_mode ? words.modes[offer.work_mode] || offer.work_mode : '';
    var text = textFor(offer);
    var article = el('article', 'offer-card');
    article.setAttribute('data-job-card', '');
    article.dataset.sector = offer.sector || '';
    article.dataset.contract = offer.contract_type || '';
    article.dataset.search = [offer.title, place, offer.sector, offer.contract_type, mode, offer.seniority, text]
      .filter(Boolean).join(' ').toLocaleLowerCase(lang);

    var facts = [place, offer.sector, offer.contract_type, mode].filter(Boolean);
    if (facts.length) {
      var meta = el('div', 'offer-meta');
      facts.forEach(function (fact) { meta.appendChild(el('span', '', fact)); });
      article.appendChild(meta);
    }
    article.appendChild(el('h3', '', offer.title));
    article.appendChild(el('div', 'offer-company', words.via));
    if (text) {
      var contentLang = [lang, 'fr', 'nl', 'en'].filter(function (code) { return typeof offer['text_' + code] === 'string' && offer['text_' + code].trim(); })[0] || lang;
      var preview = el('p', 'offer-excerpt', excerpt(text));
      preview.lang = contentLang;
      article.appendChild(preview);
      if (flat(text).length > EXCERPT) {
        var details = el('details', 'offer-full');
        details.appendChild(el('summary', '', words.read));
        var fullText = el('p', 'offer-body', text);
        fullText.lang = contentLang;
        details.appendChild(fullText);
        article.appendChild(details);
      }
    }
    var versions = pageManifest[String(offer.id)];
    if (versions) {
      var actual = versions[lang] ? lang : Object.keys(versions)[0];
      var script = document.querySelector('script[src*="job-feed.js"]');
      var base = script ? new URL('.', script.src) : null;
      var detail = el('a', 'text-link', words.read + ' (' + actual.toUpperCase() + ') ↗');
      detail.href = base ? new URL(versions[actual].replace(/^\//, ''), base).href : versions[actual];
      detail.lang = actual;
      article.appendChild(detail);
    }
    var apply = el('a', 'text-link', words.apply + ' ');
    apply.href = 'mailto:info@key4nova.com?subject=' +
      encodeURIComponent(words.subject + ' – ' + offer.title + ' (' + words.ref + ' ' + offer.id + ')');
    // apply-form.js opens its form for this link; the mailto stays as the fallback.
    apply.setAttribute('data-apply', '');
    apply.setAttribute('data-apply-job', String(offer.id));
    apply.setAttribute('data-apply-title', offer.title);
    var arrow = el('span', '', '↗');
    arrow.setAttribute('aria-hidden', 'true');
    apply.appendChild(arrow);
    article.appendChild(apply);
    return article;
  }

  function render(offers) {
    if (!Array.isArray(offers)) throw new Error('Unexpected feed');
    offers = offers.filter(function (offer) { return offer && typeof offer.title === 'string' && offer.title; });
    offers = offers.filter(function (offer) {
      var expiry = offer.valid_through || offer.expires_at;
      return !expiry || new Date(expiry) > new Date();
    });
    if (!offers.length) {
      // A successful empty response must not leave old prerendered jobs visible.
      list.querySelectorAll('[data-job-card]').forEach(function (card) { card.remove(); });
      if (!list.querySelector('.offers-empty')) {
        var empty = el('div', 'offers-empty');
        empty.appendChild(el('p', '', {fr: 'Aucune offre ouverte pour le moment.', en: 'No open vacancies at the moment.', nl: 'Momenteel geen openstaande vacatures.'}[lang]));
        list.appendChild(empty);
      }
      document.dispatchEvent(new CustomEvent('key4nova:jobs-updated'));
      return;
    }
    // Cards are built first, so a bad entry cannot leave the list half emptied.
    var cards = document.createDocumentFragment();
    offers.forEach(function (offer) { cards.appendChild(card(offer)); });
    list.textContent = '';
    list.appendChild(cards);
    document.dispatchEvent(new CustomEvent('key4nova:jobs-updated'));
  }

  function done() {
    list.removeAttribute('aria-busy');
  }

  // Hidden while loading so the static message does not flash before the live offers.
  list.setAttribute('aria-busy', 'true');
  var controller = window.AbortController ? new AbortController() : null;
  var timer = setTimeout(function () {
    if (controller) controller.abort();
    done();
  }, TIMEOUT);

  var ownScript = document.querySelector('script[src*="job-feed.js"]');
  var manifestUrl = window.KEY4NOVA_JOB_PAGES ? null : new URL('job-pages.json', ownScript ? ownScript.src : location.href);
  var manifest = (window.KEY4NOVA_JOB_PAGES ? Promise.resolve({ok:true,json:function () { return Promise.resolve(window.KEY4NOVA_JOB_PAGES); }}) : fetch(manifestUrl, { signal: controller ? controller.signal : undefined })).then(function (response) {
    return response.ok ? response.json() : {};
  }).then(function (data) { pageManifest = data; }).catch(function () {});
  var locationUrl = new URL('job-locations.json', ownScript ? ownScript.src : location.href);
  var locationDictionary = fetch(locationUrl, { signal: controller ? controller.signal : undefined })
    .then(function (response) { return response.ok ? response.json() : {}; })
    .then(function (data) { locations = data; }).catch(function () {});
  var feed = fetch(FEED_URL + '?select=*&order=published_at.desc', {
    headers: { apikey: PUBLIC_KEY },
    signal: controller ? controller.signal : undefined,
  })
    .then(function (response) {
      if (!response.ok) throw new Error('HTTP ' + response.status);
      return response.json();
    })
    .then(function (offers) { return Promise.all([manifest, locationDictionary]).then(function () { render(offers); }); })
    .catch(function () { /* keep the static message */ })
    .then(function () {
      clearTimeout(timer);
      done();
    });
})();
