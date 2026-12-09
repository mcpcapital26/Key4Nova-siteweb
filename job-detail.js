/* Recheck a prerendered offer against the same public CRM view. The server-side
   rebuild remains responsible for removing expired pages from Google's HTML. */
(function () {
  'use strict';
  var page = document.querySelector('[data-job-detail]');
  if (!page) return;
  var lang = document.documentElement.lang;
  var notice = page.querySelector('[data-job-unavailable]');
  var words = {
    fr: ['Cette offre n’est plus disponible.', 'Disponibilité non vérifiée. Réessayez plus tard ou contactez info@key4nova.com.'],
    en: ['This vacancy is no longer available.', 'Availability could not be verified. Try later or contact info@key4nova.com.'],
    nl: ['Deze vacature is niet meer beschikbaar.', 'Beschikbaarheid niet geverifieerd. Probeer later opnieuw of contacteer info@key4nova.com.']
  }[lang];
  var controller = new AbortController();
  var timer = setTimeout(function () { controller.abort(); }, 8000);
  function disable(index) {
    page.querySelectorAll('[data-apply]').forEach(function (link) { link.hidden = true; });
    notice.textContent = words[index];
    notice.hidden = false;
    if (index === 0) {
      var schema = document.getElementById('job-posting');
      if (schema) schema.remove();
    }
  }
  var mode = document.documentElement.dataset.websiteApiMode;
  var crm = mode ? mode !== 'supabase' : !!(window.CRMWebsite && window.CRMWebsite.enabled);
  var load = crm ? Promise.resolve().then(function () { return window.CRMWebsite.offer(page.dataset.jobDetail, controller.signal); }).then(function (job) { return job ? [job] : []; }) : fetch('https://vouupibtbcxlcuwqrnhq.supabase.co/rest/v1/public_job_offers?select=*&id=eq.' + encodeURIComponent(page.dataset.jobDetail), {
    headers: { apikey: 'sb_publishable_rYbBlhO4y_hpiwNG3NggRQ_2ZjCtQVs' }, signal: controller.signal
  }).then(function (response) {
    if (!response.ok) throw new Error('Feed unavailable');
    return response.json();
  });
  load.then(function (offers) {
    if (!Array.isArray(offers)) throw new Error('Invalid feed');
    var job = offers[0];
    var expires = job && (job.valid_through || job.expires_at);
    if (!job || (expires && new Date(expires) <= new Date())) disable(0);
  }).catch(function () { disable(1); }).finally(function () { clearTimeout(timer); });
})();
