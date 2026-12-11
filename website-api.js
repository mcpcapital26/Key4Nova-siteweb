/* Dedicated CRM transport. An unavailable CRM never falls back to another writer. */
(function () {
  'use strict';
  var config = window.CRM_WEBSITE_API || { mode: 'unconfigured' };
  var enabled = config.mode !== 'supabase';
  function endpoint(path) {
    if (config.mode !== 'crm' || !config.base) throw new Error('Website API is not configured');
    var base = new URL(config.base);
    if (base.username || base.password || base.search || base.hash || !base.pathname.endsWith('/api/public') ||
        (base.protocol !== 'https:' && !(base.protocol === 'http:' && ['localhost', '127.0.0.1', '[::1]'].includes(base.hostname)))) {
      throw new Error('Invalid website API URL');
    }
    return config.base.replace(/\/$/, '') + path;
  }
  function offers(signal) {
    var all = [], ids = new Set(), expected = null;
    function page(offset) {
      return fetch(endpoint('/job-offers?limit=200&offset=' + offset), { signal: signal, credentials: 'omit' }).then(function (response) {
        if (!response.ok) throw new Error('Vacancies unavailable');
        var header = response.headers.get('X-Total-Count');
        if (!header || !/^\d+$/.test(header)) throw new Error('Missing vacancy count');
        var total = Number(header);
        if (!Number.isSafeInteger(total) || total > 100000 || (expected !== null && total !== expected)) throw new Error('Vacancies changed during pagination');
        expected = total;
        return response.json();
      }).then(function (rows) {
        if (!Array.isArray(rows) || rows.length > 200 || (!rows.length && all.length < expected)) throw new Error('Incomplete vacancy page');
        rows.forEach(function (row) {
          if (!row || !/^[1-9]\d*$/.test(String(row.id)) || ids.has(String(row.id)) || typeof row.title !== 'string' || !row.title.trim()) throw new Error('Duplicate or invalid vacancy');
          ids.add(String(row.id)); all.push(row);
        });
        if (all.length > expected) throw new Error('Unexpected vacancy count');
        return all.length < expected ? page(all.length) : all;
      });
    }
    return Promise.resolve().then(function () { return page(0); });
  }
  function offer(id, signal) {
    return Promise.resolve().then(function () {
      return fetch(endpoint('/job-offers/' + encodeURIComponent(id)), { signal: signal, credentials: 'omit' });
    }).then(function (response) {
      if (response.status === 404) return null;
      if (!response.ok) throw new Error('Vacancy unavailable');
      return response.json().then(function (job) {
        if (!job || String(job.id) !== String(id)) throw new Error('Invalid vacancy');
        return job;
      });
    });
  }
  function submit(data, signal) {
    return Promise.resolve().then(function () {
      return fetch(endpoint('/applications'), { method: 'POST', body: data, signal: signal, credentials: 'omit' });
    });
  }
  window.CRMWebsite = Object.freeze({ enabled: enabled, offers: offers, offer: offer, submit: submit });
})();
