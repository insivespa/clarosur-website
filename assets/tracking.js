'use strict';

(() => {
  const { hostname, protocol } = window.location;
  if (protocol !== 'https:' || !['www.clarosur.cl', 'clarosur.cl'].includes(hostname)) return;

  window.dataLayer = window.dataLayer || [];
  window.dataLayer.push({ 'gtm.start': Date.now(), event: 'gtm.js' });

  function loadScript(src) {
    const script = document.createElement('script');
    script.async = true;
    script.src = src;
    document.head.append(script);
  }

  loadScript('https://www.googletagmanager.com/gtm.js?id=GTM-PFK27GSR');

  window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
  window.gtag('js', new Date());
  window.gtag('config', 'G-5Z5NEBQM4L');
  loadScript('https://www.googletagmanager.com/gtag/js?id=G-5Z5NEBQM4L');

  window.clarity = window.clarity || function () { (window.clarity.q = window.clarity.q || []).push(arguments); };
  loadScript('https://www.clarity.ms/tag/zp5abiozdv');

  document.addEventListener('click', (event) => {
    const link = event.target.closest('a[href]');
    if (!link) return;
    const url = new URL(link.href, window.location.href);
    let method;
    if (url.protocol === 'tel:') method = 'phone';
    if (['wa.me', 'api.whatsapp.com', 'web.whatsapp.com'].includes(url.hostname)) method = 'whatsapp';
    if (method) window.gtag('event', 'contact', { method });
  });
})();
