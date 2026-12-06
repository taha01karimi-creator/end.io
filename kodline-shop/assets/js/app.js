// Kodline shop initialization
import { products } from './data.js';

// Render product cards
function renderProducts(filter = 'all') {
  const grid = document.getElementById('productGrid');
  if (!grid) return;
  const filtered = products.filter(p => filter === 'all' || p.tags.includes(filter));
  if (!filtered.length) {
    grid.innerHTML = '<p class="empty-state" style="color:var(--muted);">محصولی در این دسته پیدا نشد.</p>';
    return;
  }
  grid.innerHTML = filtered.map(p => `
    <article class="product-card" tabindex="0" role="button" aria-label="محصول: ${p.title}">
      <img src="${p.img}" alt="${p.title}" loading="lazy" class="product-img" onerror="this.remove()" />
      <div class="product-info">
        <h3 class="product-title">${p.title}</h3>
        <p class="product-price">${(p.price / 1000000).toLocaleString()} میلیون تومان</p>
      </div>
    </article>
  `).join('');
}

// Activate filter chips
document.addEventListener('DOMContentLoaded', () => {
  renderProducts();
  const chips = document.querySelectorAll('.chip[data-cat]');
  chips.forEach(chip => {
    chip.addEventListener('click', () => {
      chips.forEach(c => c.classList.remove('active'));
      chip.classList.add('active');
      renderProducts(chip.dataset.cat);
    });
  });
});

/* ---------------------------------------------------------------
   اسلایدشوی تبلیغاتی: قاب ۱۰۸۰×۱۹۲۰ روی صفحه فیت می‌شود و صحنه‌ها
   به ترتیب پخش می‌شوند.
----------------------------------------------------------------*/
const frame = document.getElementById('frame');
const scenes = Array.from(document.querySelectorAll('.scene'));
const progressBar = document.getElementById('progressBar');
const flash = document.getElementById('flash');
const codeEl = document.getElementById('codeLines');
const counterEl = document.querySelector('[data-count]');

const CODE_LINES = [
  "import { cart } from './cart.js';",
  '',
  'export async function checkout(user) {',
  '  const order = await cart.create(user);',
  '  const paid = await payment.verify(order);',
  '  return paid ? secure(order) : null;',
  '}',
];
const CODE_TEXT = CODE_LINES.join('\n');

const DURATIONS = [4200, 5200, 6000, 5200, 7800, 5200, 6200, 6400];

let index = -1;
let sceneTimer = null;
let typeTimer = null;
let countTimer = null;

function fitFrame() {
  if (!frame) return;
  const scale = Math.min(window.innerWidth / 1080, window.innerHeight / 1920);
  const left = (window.innerWidth - 1080 * scale) / 2;
  const top = (window.innerHeight - 1920 * scale) / 2;
  frame.style.position = 'absolute';
  frame.style.left = `${left}px`;
  frame.style.top = `${top}px`;
  frame.style.transformOrigin = 'top left';
  frame.style.transform = `scale(${scale})`;
}

function setProgress(ratio) {
  if (progressBar) progressBar.style.width = `${Math.min(100, Math.max(0, ratio * 100))}%`;
}

function doFlash() {
  if (!flash) return;
  flash.classList.remove('is-on');
  void flash.offsetWidth;
  flash.classList.add('is-on');
}

function typeCode() {
  if (!codeEl) return;
  clearInterval(typeTimer);
  codeEl.textContent = '';
  let i = 0;
  typeTimer = setInterval(() => {
    i += 2;
    codeEl.textContent = CODE_TEXT.slice(0, i);
    if (i >= CODE_TEXT.length) {
      clearInterval(typeTimer);
      codeEl.textContent = CODE_TEXT;
    }
  }, 28);
}

function countUp() {
  if (!counterEl) return;
  clearInterval(countTimer);
  const target = Number(counterEl.dataset.count) || 0;
  const start = performance.now();
  const duration = 1300;
  counterEl.textContent = (0).toLocaleString('fa-IR');
  const step = now => {
    const t = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    const value = Math.round(target * eased);
    counterEl.textContent = value.toLocaleString('fa-IR');
    if (t < 1) requestAnimationFrame(step);
    else counterEl.textContent = target.toLocaleString('fa-IR');
  };
  requestAnimationFrame(step);
}

function scheduleNext() {
  clearTimeout(sceneTimer);
  const current = index;
  sceneTimer = setTimeout(() => {
    showScene((current + 1) % scenes.length);
  }, DURATIONS[current] || 5000);
}

function showScene(next) {
  if (next === index || !scenes.length) return;

  const prev = scenes[index];
  if (prev) {
    prev.classList.remove('is-active');
    prev.classList.add('is-out');
    setTimeout(() => prev.classList.remove('is-out'), 620);
  }

  index = next;
  const scene = scenes[index];
  scene.classList.add('is-active');
  doFlash();
  setProgress((index + 1) / scenes.length);

  const key = scene.dataset.scene;
  if (key === 's5') typeCode();
  if (key === 's7') countUp();

  scheduleNext();
}

function start() {
  if (!scenes.length) return;
  document.body.classList.add('is-live');
  fitFrame();
  showScene(0);
}

window.addEventListener('resize', fitFrame);
window.addEventListener('load', fitFrame);
document.addEventListener('click', () => {
  if (index < 0) return;
  showScene((index + 1) % scenes.length);
});
document.addEventListener('keydown', e => {
  if (index < 0) return;
  if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
    e.preventDefault();
    showScene((index + 1) % scenes.length);
  }
});

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', start);
} else {
  start();
}
