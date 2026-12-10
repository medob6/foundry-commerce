'use strict';
const menu = document.querySelector('.menu-toggle');
const nav = document.querySelector('#primary-nav');
if (menu && nav) menu.addEventListener('click', () => {
  const expanded = menu.getAttribute('aria-expanded') === 'true';
  menu.setAttribute('aria-expanded', String(!expanded));
  nav.classList.toggle('open', !expanded);
});
document.querySelectorAll('form').forEach(form => form.addEventListener('submit', () => {
  const button = form.querySelector('button[type="submit"], button:not([type])');
  if (button && form.closest('main') && form.querySelector('[name="reference"]')) {
    button.disabled = true;
    button.textContent = 'PLACING ORDER…';
  }
}));
