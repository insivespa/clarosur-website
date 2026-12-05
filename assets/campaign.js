'use strict';

const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');

document.querySelectorAll('.reviews-group-2').forEach((carousel) => {
  const list = carousel.querySelector('.slick-list');
  const slides = [...carousel.querySelectorAll('.slick-slide')];
  const dots = [...carousel.querySelectorAll('.slick-dots button')];

  function leftInCarousel(slide) {
    return slide.getBoundingClientRect().left - list.getBoundingClientRect().left;
  }

  function updateDots() {
    const firstVisible = slides.findIndex((slide) => leftInCarousel(slide) >= -2);
    dots.forEach((dot, index) => {
      const active = index === firstVisible;
      dot.parentElement.classList.toggle('slick-active', active);
      dot.setAttribute('aria-current', String(active));
    });
  }

  dots.forEach((dot, index) => {
    dot.addEventListener('click', () => {
      list.scrollTo({ left: list.scrollLeft + leftInCarousel(slides[index]), behavior: reduceMotion.matches ? 'instant' : 'smooth' });
    });
  });
  list.addEventListener('scroll', updateDots, { passive: true });
});

document.querySelectorAll('[data-gallery-image]').forEach((image) => {
  const photos = image.dataset.photos.split(' ');
  let shown = 0;
  image.parentElement.querySelectorAll('[data-gallery-direction]').forEach((button) => {
    button.addEventListener('click', () => {
      shown = (shown + Number(button.dataset.galleryDirection) + photos.length) % photos.length;
      image.src = photos[shown];
      image.setAttribute('aria-label', `${image.alt}, foto ${shown + 1} de ${photos.length}`);
    });
    button.hidden = false;
  });
});

document.querySelectorAll('[data-comparison]').forEach((comparison) => {
  const slider = comparison.querySelector('[role="slider"]');

  function reveal(value) {
    const percent = Math.round(Math.max(0, Math.min(100, value)));
    comparison.style.setProperty('--reveal', `${percent}%`);
    slider.setAttribute('aria-valuenow', String(percent));
  }

  function followPointer(event) {
    const bounds = comparison.getBoundingClientRect();
    reveal((event.clientX - bounds.left) / bounds.width * 100);
  }

  comparison.addEventListener('pointerdown', (event) => {
    if (event.button !== 0) return;
    comparison.setPointerCapture(event.pointerId);
    followPointer(event);
  });
  comparison.addEventListener('pointermove', (event) => {
    if (comparison.hasPointerCapture(event.pointerId)) followPointer(event);
  });
  slider.addEventListener('keydown', (event) => {
    const current = Number(slider.getAttribute('aria-valuenow'));
    const requested = {
      ArrowLeft: current - 5,
      ArrowRight: current + 5,
      Home: 0,
      End: 100,
    }[event.key];
    if (requested === undefined) return;
    event.preventDefault();
    reveal(requested);
  });
});

document.querySelectorAll('.benefits-article').forEach((benefit) => {
  const toggles = [...benefit.querySelectorAll('[aria-controls]')];
  const panel = document.getElementById(toggles[0]?.getAttribute('aria-controls'));
  if (!panel) return;

  function toggle() {
    panel.hidden = !panel.hidden;
    toggles.forEach((button) => button.setAttribute('aria-expanded', String(!panel.hidden)));
  }

  toggles.forEach((button) => {
    button.addEventListener('click', toggle);
    if (button.tagName === 'BUTTON') return;
    button.addEventListener('keydown', (event) => {
      if (event.key !== 'Enter' && event.key !== ' ') return;
      event.preventDefault();
      toggle();
    });
  });
});
