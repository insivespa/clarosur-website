'use strict';

(() => {
  const { hostname, protocol } = window.location;
  if (protocol !== 'https:' || !['www.clarosur.cl', 'clarosur.cl'].includes(hostname)) return;

  window.dataLayer = window.dataLayer || [];
  window.dataLayer.push({ 'gtm.start': Date.now(), event: 'gtm.js' });

  const script = document.createElement('script');
  script.async = true;
  script.src = 'https://www.googletagmanager.com/gtm.js?id=GTM-PFK27GSR';
  document.head.append(script);
})();
