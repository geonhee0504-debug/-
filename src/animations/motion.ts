import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

gsap.registerPlugin(ScrollTrigger);

let activeContext: gsap.Context | null = null;
let pointerListeners: Array<{ el: HTMLElement; fn: (e: MouseEvent) => void }> = [];

export function cleanupMotion(): void {
  if (activeContext) {
    activeContext.revert();
    activeContext = null;
  }
  ScrollTrigger.getAll().forEach((st) => st.kill());
  for (const { el, fn } of pointerListeners) {
    el.removeEventListener('mousemove', fn);
  }
  pointerListeners = [];
}

export function initStudioMotion(): void {
  cleanupMotion();

  // Pointer glow tracking on interactive panels (lightweight CSS variable update)
  document.querySelectorAll<HTMLElement>('.studio-panel-interactive').forEach((el) => {
    const onMove = (e: MouseEvent) => {
      const rect = el.getBoundingClientRect();
      el.style.setProperty('--mx', `${e.clientX - rect.left}px`);
      el.style.setProperty('--my', `${e.clientY - rect.top}px`);
    };
    el.addEventListener('mousemove', onMove, { passive: true });
    pointerListeners.push({ el, fn: onMove });
  });

  const mm = gsap.matchMedia();

  mm.add('(prefers-reduced-motion: no-preference)', () => {
    activeContext = gsap.context(() => {
      // 1. Hero single orchestrated entrance
      const heroItems = document.querySelectorAll<HTMLElement>('[data-anim="hero"]');
      if (heroItems.length > 0) {
        gsap.from(heroItems, {
          y: 20,
          autoAlpha: 0,
          duration: 0.65,
          stagger: 0.08,
          ease: 'power3.out',
          clearProps: 'transform,opacity,visibility',
        });
      }

      // 2. Bento grid batch entrance (single orchestrated trigger)
      const bentoCards = document.querySelectorAll<HTMLElement>('[data-anim="bento"]');
      if (bentoCards.length > 0) {
        gsap.set(bentoCards, { y: 18, autoAlpha: 0 });
        ScrollTrigger.batch(bentoCards, {
          start: 'top 90%',
          once: true,
          onEnter: (batch) => {
            gsap.to(batch, {
              y: 0,
              autoAlpha: 1,
              duration: 0.55,
              stagger: 0.06,
              ease: 'power2.out',
              clearProps: 'transform,opacity,visibility',
            });
          },
        });
      }

      // 3. Timeline vertical progress line scrub
      const progressBar = document.querySelector<HTMLElement>('[data-anim="timeline-progress"]');
      const timelineWrap = document.querySelector<HTMLElement>('[data-anim="timeline-wrap"]');
      if (progressBar && timelineWrap) {
        gsap.fromTo(
          progressBar,
          { scaleY: 0, transformOrigin: 'top center' },
          {
            scaleY: 1,
            ease: 'none',
            scrollTrigger: {
              trigger: timelineWrap,
              start: 'top 30%',
              end: 'bottom 70%',
              scrub: 0.4,
            },
          }
        );
      }

      // 4. Parallax subtle image scrub on gallery / spotlight media
      document.querySelectorAll<HTMLElement>('[data-anim="parallax"]').forEach((el) => {
        gsap.fromTo(
          el,
          { yPercent: -4, scale: 1.04 },
          {
            yPercent: 4,
            scale: 1,
            ease: 'none',
            scrollTrigger: {
              trigger: el,
              start: 'top bottom',
              end: 'bottom top',
              scrub: true,
            },
          }
        );
      });
    });

    return () => {
      activeContext?.revert();
      activeContext = null;
    };
  });
}
