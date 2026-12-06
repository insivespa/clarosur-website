'use strict';

const menuToggle = document.querySelector('[data-menu-toggle]');

if (menuToggle) {
  const menu = document.getElementById(menuToggle.getAttribute('aria-controls'));
  const icon = menuToggle.querySelector('svg');
  const mobile = matchMedia(document.body.classList.contains('campaign')
    ? '(max-width: 1160px)' : '(max-width: 1000px)');

  function setMenu(open, restoreFocus = false) {
    menuToggle.setAttribute('aria-expanded', String(open));
    menuToggle.setAttribute('aria-label', open ? 'Cerrar menú' : 'Abrir menú');
    icon.classList.toggle('active', open);
    menu.classList.toggle('on', open);
    menu.inert = !open;
    document.body.classList.toggle('menu-open', open);
    if (open) menu.querySelector('a')?.focus();
    if (restoreFocus) menuToggle.focus();
  }

  menuToggle.addEventListener('click', () => {
    setMenu(menu.inert, !menu.inert);
  });
  menu.addEventListener('click', (event) => {
    if (event.target.closest('a, [data-menu-close]')) setMenu(false, true);
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !menu.inert) setMenu(false, true);
    if (event.key !== 'Tab' || menu.inert) return;
    const items = [menuToggle, ...menu.querySelectorAll('a[href], button:not([disabled])')]
      .filter((item) => item.getClientRects().length);
    const first = items[0];
    const last = items.at(-1);
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  });
  mobile.addEventListener('change', () => {
    if (!mobile.matches) setMenu(false);
  });
}
