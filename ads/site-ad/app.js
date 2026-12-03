'use strict';

// تایم‌لاین از timeline.json می‌آید تا صدا و تصویر از یک منبع زمان‌بندی شوند
let TIMELINE = { total: 40, scenes: [] };
const scenes = () => Array.from(document.querySelectorAll('.scene'));

const CODE = [
  [{ t: 'const ', c: 'tok-key' }, { t: 'shop', c: '' }, { t: ' = ' }, { t: '"custom"', c: 'tok-str' }, { t: ';' }],
  [{ t: 'app', c: 'tok-fn' }, { t: '.get(' }, { t: '"/api/orders"', c: 'tok-str' }, { t: ', ' }, { t: 'auth', c: 'tok-fn' }, { t: ');' }],
  [{ t: 'db', c: 'tok-fn' }, { t: '.save(' }, { t: 'validate', c: 'tok-fn' }, { t: '(' }, { t: 'order', c: '' }, { t: '));' }],
  [{ t: '// deploy ok', c: 'tok-com' }],
];

function buildCode() {
  const box = document.getElementById('codeLines');
  if (!box) return;
  box.innerHTML = '';
  CODE.forEach((tokens, index) => {
    const line = document.createElement('span');
    line.className = 'code-line';
    tokens.forEach((token) => {
      const span = document.createElement('span');
      span.className = token.c || '';
      span.textContent = token.t;
      line.appendChild(span);
    });
    const chars = tokens.reduce((sum, token) => sum + token.t.length, 0);
    line.style.animation = `typeLine ${Math.max(0.35, chars * 0.045).toFixed(2)}s steps(${chars}) ${
      0.5 + index * 0.55
    }s forwards`;
    box.appendChild(line);
  });
  const caret = document.getElementById('caret');
  if (caret) caret.style.display = 'none';
}

const typeStyle = document.createElement('style');
typeStyle.textContent = `
.code-line { display: block; width: 0; overflow: hidden; white-space: pre; }
@keyframes typeLine { to { width: 100%; } }
`;
document.head.appendChild(typeStyle);

function startAd() {
  if (window.__adStarted) return;
  window.__adStarted = true;

  document.body.classList.add('is-live');
  const flash = document.getElementById('flash');
  if (flash) {
    flash.classList.add('is-on');
    setTimeout(() => flash.classList.remove('is-on'), 500);
  }

  const bar = document.getElementById('progressBar');
  const total = TIMELINE.total || 40;
  const t0 = performance.now();

  function tick(now) {
    const t = (now - t0) / 1000;
    if (bar) bar.style.width = `${Math.min(100, (t / total) * 100).toFixed(2)}%`;
    if (t < total + 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);

  TIMELINE.scenes.forEach((scene) => {
    const el = document.querySelector(`[data-scene="${scene.id}"]`);
    if (!el) return;
    setTimeout(() => {
      scenes().forEach((item) => {
        if (item !== el) {
          item.classList.remove('is-active');
          if (item.dataset.scene === scene.id) return;
          item.classList.add('is-out');
        }
      });
      el.classList.remove('is-out');
      // اجرای دوبارهٔ انیمیشن‌های ورودی هر صحنه
      void el.offsetWidth;
      el.classList.add('is-active');
      // تایپ کد دقیقاً وقتی صحنهٔ کد باز می‌شود اجرا شود، نه در ابتدای ویدیو
      if (scene.id === 's5') buildCode();
    }, scene.start * 1000);
  });

  const priceNum = document.querySelector('[data-count]');
  const priceScene = TIMELINE.scenes.find((scene) => scene.id === 's7');
  if (priceNum && priceScene) {
    setTimeout(() => countUp(priceNum, Number(priceNum.dataset.count) || 8, 1100), priceScene.start * 1000 + 500);
  }
}

function countUp(el, target, duration) {
  const start = performance.now();
  function frame(now) {
    const progress = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - progress, 3);
    const value = Math.round(target * eased);
    el.textContent = new Intl.NumberFormat('fa-IR').format(value);
    if (progress < 1) requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}

async function boot() {
  try {
    const response = await fetch('timeline.json', { cache: 'no-store' });
    if (response.ok) TIMELINE = await response.json();
  } catch {
    /* بدون تایم‌لاین هم صفحه بالا می‌آید */
  }
  buildCode();
  document.documentElement.classList.add('is-ready');
  window.__adReady = true;
}

window.startAd = startAd;
boot();
