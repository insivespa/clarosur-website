'use strict';

const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');

const campaignNav = document.querySelector('.campaign-nav');

if (campaignNav) {
  new ResizeObserver(() => {
    document.body.style.setProperty('--campaign-nav-height', `${campaignNav.offsetHeight}px`);
  }).observe(campaignNav);
}

document.querySelectorAll('[data-hero-quote]').forEach((link) => {
  link.addEventListener('click', (event) => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const closing = document.getElementById('closing');
    if (!closing) return;
    event.preventDefault();
    closing.tabIndex = -1;
    closing.focus({ preventScroll: true });
    closing.scrollIntoView({ behavior: reduceMotion.matches ? 'instant' : 'smooth' });
  });
});

const steps = document.querySelector('.step-wrapper');

if (steps?.firstElementChild) {
  const line = new ResizeObserver(() => {
    const bounds = steps.getBoundingClientRect();
    const first = steps.firstElementChild.getBoundingClientRect();
    const last = steps.lastElementChild.getBoundingClientRect();
    steps.style.setProperty('--line-left', `${first.left + first.width / 2 - bounds.left}px`);
    steps.style.setProperty('--line-right', `${bounds.right - last.left - last.width / 2}px`);
  });
  [steps, steps.firstElementChild, steps.lastElementChild].forEach((element) => line.observe(element));
}

document.querySelectorAll('.reviews-group-2').forEach((carousel) => {
  const list = carousel.querySelector('.slick-list');
  const track = list.querySelector('.slick-track');
  const slides = [...carousel.querySelectorAll('.slick-slide')];
  const dots = [...carousel.querySelectorAll('.slick-dots button')];
  const edgeCount = 2;
  let shown = 0;
  let settleTimer;
  let drag;
  let blockClick = false;

  function cloneSlide(slide) {
    const clone = slide.cloneNode(true);
    clone.setAttribute('aria-hidden', 'true');
    clone.querySelectorAll('a[href]').forEach((link) => {
      link.tabIndex = -1;
      link.addEventListener('mousedown', (event) => event.preventDefault());
    });
    return clone;
  }

  const before = slides.slice(-edgeCount).map(cloneSlide);
  const after = slides.slice(0, edgeCount).map(cloneSlide);
  const sequence = [...before, ...slides, ...after];
  track.prepend(...before);
  track.append(...after);
  carousel.classList.add('is-looping');

  function offset(slide) {
    const image = slide.getBoundingClientRect();
    const window = list.getBoundingClientRect();
    return image.left + image.width / 2 - (window.left + window.width / 2);
  }

  function scrollToSlide(index, instant = false) {
    list.scrollTo({
      left: list.scrollLeft + offset(sequence[index + edgeCount]),
      behavior: instant || reduceMotion.matches ? 'instant' : 'smooth',
    });
  }

  function select(index) {
    shown = (index + slides.length) % slides.length;
    dots.forEach((dot, index) => {
      const active = index === shown;
      dot.parentElement.classList.toggle('slick-active', active);
      dot.setAttribute('aria-current', String(active));
    });
  }

  function syncPosition() {
    if (drag?.moved) return;
    const closest = sequence.reduce((best, slide, index) =>
      Math.abs(offset(slide)) < Math.abs(offset(sequence[best])) ? index : best, 0) - edgeCount;
    select(closest);
    if (closest < 0 || closest >= slides.length) scrollToSlide(shown, true);
  }

  scrollToSlide(0, true);
  list.addEventListener('scroll', () => {
    clearTimeout(settleTimer);
    settleTimer = setTimeout(syncPosition, 100);
  }, { passive: true });
  dots.forEach((dot, index) => dot.addEventListener('click', () => scrollToSlide(index)));
  new ResizeObserver(() => scrollToSlide(shown, true)).observe(list);

  list.addEventListener('dragstart', (event) => event.preventDefault());
  list.addEventListener('pointerdown', (event) => {
    if (event.pointerType === 'mouse' && event.button === 0) {
      drag = { x: event.clientX, scroll: list.scrollLeft, moved: false };
    }
  });
  list.addEventListener('pointermove', (event) => {
    if (!drag || event.buttons !== 1) return;
    const distance = event.clientX - drag.x;
    if (!drag.moved && Math.abs(distance) < 8) return;
    if (!drag.moved) {
      drag.moved = true;
      list.setPointerCapture(event.pointerId);
      list.classList.add('is-dragging');
    }
    list.scrollLeft = drag.scroll - distance;
  });
  function endDrag() {
    if (drag?.moved) {
      blockClick = true;
      list.classList.remove('is-dragging');
      drag = undefined;
      syncPosition();
      scrollToSlide(shown);
      setTimeout(() => { blockClick = false; }, 0);
    }
    drag = undefined;
  }
  list.addEventListener('pointerup', endDrag);
  list.addEventListener('pointercancel', endDrag);
  list.addEventListener('click', (event) => {
    if (blockClick) event.preventDefault();
  }, true);

  setInterval(() => {
    if (!reduceMotion.matches && !document.hidden && !carousel.matches(':hover, :focus-within')) {
      scrollToSlide(shown + 1);
    }
  }, 4000);
});

document.querySelectorAll('[data-gallery-image]').forEach((image) => {
  const photos = image.dataset.photos.split(' ');
  const frame = image.parentElement;
  const autoplay = image.hasAttribute('data-autoplay');
  let current = image;
  let requested = 0;
  let pending;
  let timer;
  let animation;
  let inView = false;

  async function show(direction) {
    const index = (requested + direction + photos.length) % photos.length;
    requested = index;
    pending?.removeAttribute('src');
    const next = current.cloneNode(false);
    next.src = photos[index];
    next.loading = 'eager';
    pending = next;

    // Keep the current image in the frame until the latest request is ready to paint.
    const ready = await next.decode().then(() => true, () => false);
    if (pending !== next) return;
    pending = undefined;
    if (!ready) return;

    next.setAttribute('aria-label', `${next.alt}, foto ${index + 1} de ${photos.length}`);
    animation?.cancel();
    current.replaceWith(next);
    current = next;
    if (!reduceMotion.matches) {
      animation = current.animate([
        { opacity: 0, transform: `translateX(${110 * direction}%)` },
        { opacity: 1, transform: 'translateX(0)' },
      ], { duration: 300, easing: 'ease-out' });
    }
  }

  function restart() {
    clearInterval(timer);
    if (inView && autoplay) {
      timer = setInterval(() => {
        if (!pending && !document.hidden && !reduceMotion.matches) show(1);
      }, 3000);
    }
  }

  new IntersectionObserver(([entry]) => {
    inView = entry.isIntersecting;
    restart();
  }).observe(frame);

  frame.querySelectorAll('[data-gallery-direction]').forEach((button) => {
    button.addEventListener('click', () => {
      show(Number(button.dataset.galleryDirection));
      restart();
    });
    button.hidden = false;
  });
});

document.querySelectorAll('[data-comparison]').forEach((comparison) => {
  const slider = comparison.querySelector('[role="slider"]');
  let touch;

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
    if (!event.isPrimary || event.button !== 0) return;
    comparison.setPointerCapture(event.pointerId);
    if (event.pointerType === 'touch') {
      touch = { id: event.pointerId, x: event.clientX, y: event.clientY };
    } else {
      followPointer(event);
    }
  });
  comparison.addEventListener('pointermove', (event) => {
    if (!event.isPrimary || !comparison.hasPointerCapture(event.pointerId)) return;
    if (touch?.id === event.pointerId) {
      const x = Math.abs(event.clientX - touch.x);
      const y = Math.abs(event.clientY - touch.y);
      if (!touch.axis && Math.max(x, y) >= 8) touch.axis = x > y ? 'horizontal' : 'vertical';
      if (touch.axis !== 'horizontal') return;
    }
    followPointer(event);
  });
  comparison.addEventListener('pointerup', (event) => {
    if (touch?.id !== event.pointerId) return;
    const movement = Math.max(Math.abs(event.clientX - touch.x), Math.abs(event.clientY - touch.y));
    if (touch.axis === 'horizontal' || (!touch.axis && movement < 8)) followPointer(event);
    touch = undefined;
  });
  comparison.addEventListener('lostpointercapture', (event) => {
    if (touch?.id === event.pointerId) touch = undefined;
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
    if (!panel.hidden && !reduceMotion.matches) {
      panel.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 350, easing: 'ease-in-out' });
    }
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
