/* S.LEAGUE NOW: progressive enhancement; content stays readable without JS. */
(() => {
  'use strict';
  if (window.top !== window.self || document.getElementById('sleague-scroll-progress')) return;

  const bar = document.createElement('div');
  bar.id = 'sleague-scroll-progress';
  bar.setAttribute('aria-hidden', 'true');
  document.body.append(bar);

  let frame = 0;
  const update = () => {
    frame = 0;
    const root = document.scrollingElement || document.documentElement;
    const distance = root.scrollHeight - root.clientHeight;
    const progress = distance > 0 ? Math.max(0, Math.min(1, root.scrollTop / distance)) : 0;
    bar.style.transform = 'scaleX(' + progress + ')';
  };
  const schedule = () => { if (!frame) frame = requestAnimationFrame(update); };
  addEventListener('scroll', schedule, {passive: true});
  addEventListener('resize', schedule, {passive: true});
  addEventListener('pageshow', schedule);
  if ('ResizeObserver' in window) new ResizeObserver(schedule).observe(document.body);
  update();

  if (!('IntersectionObserver' in window) || !Element.prototype.animate) return;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  if (reduced.matches) return;

  const cards = '.home-hero,.home-next,.home-upcoming-item,.home-video,.event-card,.ranking-summary,.ranking-table__wrapper,.contact-intro,.contact-thanks,.empty-state,.event-page__official-link';
  const sections = '.home-section';
  const running = new Set();
  const cancel = () => {
    for (const animation of running) animation.cancel();
    running.clear();
  };
  if (reduced.addEventListener) reduced.addEventListener('change', event => { if (event.matches) cancel(); });

  const observer = new IntersectionObserver(entries => {
    let stagger = 0;
    for (const {target, isIntersecting} of entries) {
      if (!isIntersecting) continue;
      observer.unobserve(target);
      if (reduced.matches || target.matches(':focus-within') || target.closest('[hidden]')) continue;
      const style = getComputedStyle(target);
      if (style.opacity !== '1' || style.visibility !== 'visible' || style.animationName !== 'none' ||
          style.transform !== 'none' || (style.translate && style.translate !== 'none')) continue;
      const delay = Math.min(stagger++, 3) * 55;
      const animation = target.animate([
        {opacity: .2, transform: 'translateY(15px)'},
        {opacity: 1, transform: 'translateY(0)'}
      ], {duration: 500, delay, easing: 'cubic-bezier(.22,.61,.36,1)', fill: 'backwards'});
      running.add(animation);
      animation.finished.then(() => running.delete(animation), () => running.delete(animation));
    }
  }, {threshold: 0});

  for (const element of document.querySelectorAll('main :is(' + cards + ',' + sections + ')')) {
    if (element.parentElement.closest(cards) ||
        (!element.matches(cards) && element.querySelector(cards)) ||
        element.getBoundingClientRect().top < innerHeight * .8) continue;
    observer.observe(element);
  }
})();
