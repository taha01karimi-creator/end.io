'use strict';

// انیمیشن پرواز فریم از کارت به دکمهٔ سبد خرید
function flyToCart(sourceEl, product) {
  const target = $('[data-open-cart]');
  if (!sourceEl || !target || !product) return;
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const from = sourceEl.getBoundingClientRect();
  const to = target.getBoundingClientRect();

  const fly = document.createElement('div');
  fly.style.cssText = `position:fixed;right:${window.innerWidth - from.right + from.width / 2 - 45}px;top:${from.top + from.height / 2 - 22}px;width:90px;height:44px;z-index:150;pointer-events:none;transition:transform .8s cubic-bezier(.3,.85,.2,1),opacity .8s ease;`;
  fly.innerHTML = glassesSVG(product.cat, product.colors);
  document.body.appendChild(fly);

  const dx = to.left + to.width / 2 - (from.left + from.width / 2);
  const dy = to.top + to.height / 2 - (from.top + from.height / 2);

  requestAnimationFrame(() => {
    fly.style.transform = `translate(${dx}px, ${dy}px) scale(.18) rotate(22deg)`;
    fly.style.opacity = '0';
  });
  setTimeout(() => fly.remove(), 850);
}

// سبد خرید
function addToCart(id, qty = 1, sourceEl = null) {
  const p = byId(id);
  if (!p) return;
  const line = state.cart.find((l) => l.id === id);
  if (line) line.qty = clamp(line.qty + qty, 1, 10);
  else state.cart.push({ id, qty: clamp(qty, 1, 10) });

  saveCart();
  renderCart();
  updateBadges();
  flyToCart(sourceEl || $(`[data-add="${id}"]`), p);

  const pill = $('#cartCount');
  if (pill) {
    pill.classList.remove('pop');
    void pill.offsetWidth;
    pill.classList.add('pop');
  }
  toast(`${p.name} به سبد خرید اضافه شد`);
}

function setQty(id, delta) {
  const line = state.cart.find((l) => l.id === id);
  if (!line) return;
  line.qty = clamp(line.qty + delta, 1, 10);
  saveCart();
  renderCart();
  updateBadges();
}

function removeLine(id) {
  state.cart = state.cart.filter((l) => l.id !== id);
  saveCart();
  renderCart();
  updateBadges();
  toast('محصول از سبد خرید حذف شد', 'warn');
}

function renderCart() {
  const list = $('#cartItems');
  if (!list) return;
  const empty = $('#cartEmpty');
  const lines = state.cart
    .map((l) => ({ product: byId(l.id), qty: l.qty }))
    .filter((l) => l.product);

  list.innerHTML = lines
    .map(
      ({ product: p, qty }) => `
    <div class="cart-item" data-line="${p.id}">
      <a class="cart-item__thumb" href="product.html?id=${p.id}">${glassesSVG(p.cat, p.colors)}</a>
      <div class="cart-item__main">
        <div>
          <div class="cart-item__brand">${p.brand}</div>
          <a class="cart-item__name" href="product.html?id=${p.id}">${p.name}</a>
        </div>
        <div class="cart-item__row">
          <div class="qty">
            <button data-qty="-1" data-id="${p.id}" aria-label="کاهش تعداد" ${qty <= 1 ? 'disabled' : ''}><svg><use href="#i-minus"/></svg></button>
            <span>${faNum(qty)}</span>
            <button data-qty="1" data-id="${p.id}" aria-label="افزایش تعداد" ${qty >= 10 ? 'disabled' : ''}><svg><use href="#i-plus"/></svg></button>
          </div>
          <span class="cart-item__price">${faNum(p.price * qty)} <small>تومان</small></span>
          <button class="cart-item__del" data-remove="${p.id}" aria-label="حذف ${p.name}"><svg><use href="#i-trash"/></svg></button>
        </div>
      </div>
    </div>`
    )
    .join('');

  if (empty) empty.hidden = lines.length > 0;
  list.hidden = lines.length === 0;

  const totals = cartTotals();
  const sub = $('#cartSubtotal');
  if (sub) sub.textContent = money(totals.subtotal);
  const disc = $('#cartDiscount');
  if (disc) disc.textContent = money(totals.discount);
  const total = $('#cartTotal');
  if (total) total.textContent = money(totals.total);

  const shipEl = $('#cartShip');
  if (shipEl) {
    if (totals.count === 0) {
      shipEl.textContent = '—';
      shipEl.classList.remove('free');
    } else if (totals.shipping === 0) {
      shipEl.textContent = 'رایگان';
      shipEl.classList.add('free');
    } else {
      shipEl.textContent = money(totals.shipping);
      shipEl.classList.remove('free');
    }
  }

  updateShippingMeter(totals.subtotal);
}

function updateShippingMeter(subtotal) {
  const box = $('#shipBox');
  const fill = $('#shipFill');
  const text = $('#shipText');
  const pctEl = $('#shipPct');
  const bar = $('#shipBar');
  if (!box || !fill) return;

  const ratio = clamp(subtotal / FREE_SHIPPING, 0, 1);
  const pct = Math.round(ratio * 100);
  const remaining = Math.max(FREE_SHIPPING - subtotal, 0);
  const done = subtotal >= FREE_SHIPPING;

  fill.style.width = `${ratio * 100}%`;
  box.classList.toggle('is-done', done);
  bar.setAttribute('aria-valuenow', String(pct));
  pctEl.textContent = `${faNum(pct)}٪`;

  if (done) text.innerHTML = '<b>ارسال رایگان فعال شد!</b> سفارش تو بدون هزینه ارسال می‌رسد.';
  else if (subtotal > 0) text.innerHTML = `تا ارسال رایگان <b>${money(remaining)}</b> باقی مانده`;
  else text.innerHTML = `خرید بالای <b>${money(FREE_SHIPPING)}</b> ارسال رایگان دارد`;

  const thresholds = [
    0,
    FREE_SHIPPING * 0.25,
    FREE_SHIPPING * 0.5,
    FREE_SHIPPING * 0.75,
    FREE_SHIPPING,
  ];
  $$('#shipMarks span').forEach((span, i) => {
    span.classList.toggle('is-reached', subtotal >= thresholds[i]);
  });
}

// علاقه‌مندی‌ها
function toggleWish(id) {
  const p = byId(id);
  if (!p) return;
  const exists = state.wish.includes(id);
  if (exists) {
    state.wish = state.wish.filter((w) => w !== id);
    toast('از علاقه‌مندی‌ها حذف شد', 'warn');
  } else {
    state.wish.push(id);
    toast(`${p.name} به علاقه‌مندی‌ها اضافه شد`);
  }
  saveWish();
  updateBadges();
  $$(`[data-wish="${id}"]`).forEach((btn) => {
    btn.classList.toggle('is-on', !exists);
    btn.setAttribute('aria-pressed', String(!exists));
  });
  renderWishDrawer();
  if (PAGE === 'home') renderWishRail();
  if (PAGE === 'shop' && state.shop.wish) renderShop();
}

function renderWishDrawer() {
  const box = $('#wishItems');
  if (!box) return;
  const empty = $('#wishEmpty');
  const items = state.wish.map(byId).filter(Boolean);

  box.innerHTML = items
    .map(
      (p) => `
    <div class="cart-item" data-wline="${p.id}">
      <a class="cart-item__thumb" href="product.html?id=${p.id}">${glassesSVG(p.cat, p.colors)}</a>
      <div class="cart-item__main">
        <div>
          <div class="cart-item__brand">${p.brand}</div>
          <a class="cart-item__name" href="product.html?id=${p.id}">${p.name}</a>
        </div>
        <div class="cart-item__row">
          <span class="cart-item__price">${faNum(p.price)} <small>تومان</small></span>
          <button class="p-card__add" data-add="${p.id}" aria-label="افزودن به سبد"><svg><use href="#i-cart"/></svg></button>
          <button class="cart-item__del" data-wish="${p.id}" aria-label="حذف از علاقه‌مندی"><svg><use href="#i-trash"/></svg></button>
        </div>
      </div>
    </div>`
    )
    .join('');

  if (empty) empty.hidden = items.length > 0;
  box.hidden = items.length === 0;
}

// کشوها و لایه‌های روی صفحه
const layerIds = ['cartDrawer', 'wishDrawer', 'searchOverlay', 'mobileMenu'];

function openLayer(id) {
  const el = document.getElementById(id);
  if (!el) return;
  closeLayers(id);
  el.classList.add('is-open');
  el.setAttribute('aria-hidden', 'false');
  const overlay = $('#overlay');
  if (overlay) overlay.classList.add('is-open');
  document.body.classList.add('is-locked');
  if (id === 'cartDrawer') renderCart();
  if (id === 'wishDrawer') renderWishDrawer();
  if (id === 'searchOverlay')
    setTimeout(() => {
      const i = $('#globalSearch');
      if (i) i.focus();
    }, 140);
}

function closeLayers(except = null) {
  layerIds.forEach((id) => {
    if (id === except) return;
    const el = document.getElementById(id);
    if (!el) return;
    el.classList.remove('is-open');
    el.setAttribute('aria-hidden', 'true');
  });
  if (!except) {
    const overlay = $('#overlay');
    if (overlay) overlay.classList.remove('is-open');
    document.body.classList.remove('is-locked');
  }
  closeFilters();
}

// جست‌وجوی زنده
function renderSearchResults(term) {
  const box = $('#searchResults');
  if (!box) return;
  const q = term.trim();
  let list = q
    ? PRODUCTS.filter((p) => {
        const cat = catBySlug(p.cat);
        return `${p.name} ${p.brand} ${cat ? cat.name : ''} ${GENDER_LABEL[p.gender]}`.includes(q);
      })
    : PRODUCTS.slice()
        .sort((a, b) => b.rating - a.rating)
        .slice(0, 4);

  if (!list.length) {
    box.innerHTML = `<div class="empty-state"><svg><use href="#i-search"/></svg><strong>نتیجه‌ای پیدا نشد</strong><p>عبارت کوتاه‌تری امتحان کن؛ مثلاً «گرد» یا «هوانوردی».</p></div>`;
    return;
  }

  box.innerHTML = list
    .slice(0, 6)
    .map(
      (p) => `
    <a class="search-hit" href="product.html?id=${p.id}">
      <span class="search-hit__art">${glassesSVG(p.cat, p.colors)}</span>
      <span>
        <span class="search-hit__name">${p.name}</span>
        <span class="search-hit__meta">${p.brand} · ${catBySlug(p.cat).name}</span>
      </span>
      <span class="search-hit__price">${faNum(p.price)}</span>
    </a>`
    )
    .join('');

  const all = $('#searchAll');
  if (all) all.href = q ? `shop.html?q=${encodeURIComponent(q)}` : 'shop.html';
}

// فیلترهای ویترین
function openFilters() {
  const panel = $('#filterPanel');
  const backdrop = $('#filtersBackdrop');
  if (!panel) return;
  panel.classList.add('is-open');
  if (backdrop) backdrop.classList.add('is-open');
  document.body.classList.add('is-locked');
}

function closeFilters() {
  const panel = $('#filterPanel');
  const backdrop = $('#filtersBackdrop');
  if (!panel) return;
  panel.classList.remove('is-open');
  if (backdrop) backdrop.classList.remove('is-open');
  document.body.classList.remove('is-locked');
}

function setShop(patch, { reset = true } = {}) {
  Object.assign(state.shop, patch);
  renderShop(reset);
}

// اسلایدر صفحهٔ اصلی
function initHero() {
  const slides = $$('.hero-slide');
  const stage = $('#heroStage');
  const dotsBox = $('#heroDots');
  if (!slides.length || !stage || !dotsBox) return;

  let index = 0;
  let timer = null;
  let paused = false;
  const DURATION = 7000;

  slides.forEach((s, i) => {
    const dot = document.createElement('button');
    dot.className = `dot${i === 0 ? ' is-active' : ''}`;
    dot.setAttribute('role', 'tab');
    dot.setAttribute('aria-label', `اسلاید ${faNum(i + 1)}`);
    dot.setAttribute('aria-selected', i === 0 ? 'true' : 'false');
    dot.addEventListener('click', () => go(i));
    dotsBox.appendChild(dot);
  });

  function go(next) {
    const target = (next + slides.length) % slides.length;
    if (target === index) return;
    slides.forEach((slide, i) => {
      slide.classList.remove('is-active', 'is-out');
      if (i === index) slide.classList.add('is-out');
      if (i === target) slide.classList.add('is-active');
    });
    $$('.dot', dotsBox).forEach((d, i) => {
      d.classList.toggle('is-active', i === target);
      d.setAttribute('aria-selected', i === target ? 'true' : 'false');
    });
    index = target;
    restart();
  }

  const next = () => go(index + 1);
  const prev = () => go(index - 1);

  function restart() {
    clearInterval(timer);
    if (!paused) timer = setInterval(next, DURATION);
  }
  function pause() {
    paused = true;
    clearInterval(timer);
  }
  function resume() {
    paused = false;
    restart();
  }

  const nextBtn = $('#heroNext');
  const prevBtn = $('#heroPrev');
  if (nextBtn) nextBtn.addEventListener('click', next);
  if (prevBtn) prevBtn.addEventListener('click', prev);

  stage.addEventListener('mouseenter', pause);
  stage.addEventListener('mouseleave', resume);
  stage.addEventListener('focusin', pause);
  stage.addEventListener('focusout', resume);

  let startX = null;
  stage.addEventListener('pointerdown', (e) => {
    if (e.target.closest('button, a')) return;
    startX = e.clientX;
  });
  stage.addEventListener('pointerup', (e) => {
    if (startX === null) return;
    const dx = e.clientX - startX;
    startX = null;
    if (Math.abs(dx) > 55) {
      if (dx > 0) prev();
      else next();
    }
  });

  restart();
}

function initCountdown() {
  const hEl = $('#cdH');
  if (!hEl) return;
  const end = Date.now() + (47 * 60 * 60 + 12 * 60 + 40) * 1000;
  const mEl = $('#cdM');
  const sEl = $('#cdS');
  const pad = (n) => faNum(n).padStart(2, '۰');

  function tick() {
    const diff = Math.max(end - Date.now(), 0);
    const totalSec = Math.floor(diff / 1000);
    hEl.textContent = pad(Math.floor(totalSec / 3600));
    mEl.textContent = pad(Math.floor((totalSec % 3600) / 60));
    sEl.textContent = pad(totalSec % 60);
    if (diff <= 0) clearInterval(timer);
  }
  tick();
  const timer = setInterval(tick, 1000);
}

function initReveal() {
  const items = $$('[data-reveal]');
  if (!('IntersectionObserver' in window)) {
    items.forEach((el) => el.classList.add('is-in'));
    return;
  }
  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-in');
          io.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.1, rootMargin: '0px 0px -40px' }
  );
  items.forEach((el) => io.observe(el));
}

function initTilt() {
  if (!window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;
  let raf = null;
  document.addEventListener(
    'pointermove',
    (e) => {
      const card = e.target.closest('.p-card');
      if (!card) return;
      if (raf) return;
      raf = requestAnimationFrame(() => {
        raf = null;
        const r = card.getBoundingClientRect();
        const px = (e.clientX - r.left) / r.width - 0.5;
        const py = (e.clientY - r.top) / r.height - 0.5;
        card.style.transform = `perspective(950px) rotateX(${(-py * 5).toFixed(2)}deg) rotateY(${(px * 6).toFixed(2)}deg) translateY(-4px)`;
      });
    },
    { passive: true }
  );

  document.addEventListener('pointerout', (e) => {
    const card = e.target.closest('.p-card');
    if (!card) return;
    if (e.relatedTarget && card.contains(e.relatedTarget)) return;
    card.style.transform = '';
  });
}

function initCounters() {
  const els = $$('[data-count]');
  if (!els.length || !('IntersectionObserver' in window)) return;
  const animate = (el) => {
    const target = Number(el.dataset.count);
    const suffix = el.dataset.suffix || '';
    const start = performance.now();
    function frame(now) {
      const t = clamp((now - start) / 1500, 0, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      el.textContent = faNum(Math.round(target * eased)) + suffix;
      if (t < 1) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  };
  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          animate(entry.target);
          io.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.5 }
  );
  els.forEach((el) => io.observe(el));
}

function initTestimonials() {
  const track = $('#testiTrack');
  if (!track) return;
  let index = 0;
  const perView = () => (window.innerWidth >= 1060 ? 3 : window.innerWidth >= 760 ? 2 : 1);
  const maxIndex = () => Math.max(TESTIMONIALS.length - perView(), 0);

  function apply() {
    const card = $('.testi-card', track);
    if (!card) return;
    const step = card.getBoundingClientRect().width + 16;
    index = clamp(index, 0, maxIndex());
    track.style.transform = `translateX(${index * step}px)`;
  }

  const nx = $('#testiNext');
  const pv = $('#testiPrev');
  if (nx)
    nx.addEventListener('click', () => {
      index = index >= maxIndex() ? 0 : index + 1;
      apply();
    });
  if (pv)
    pv.addEventListener('click', () => {
      index = index <= 0 ? maxIndex() : index - 1;
      apply();
    });
  window.addEventListener('resize', () => setTimeout(apply, 150));
  apply();
}

// دکمه‌های ریل محصولات
function initRails() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-rail]');
    if (!btn) return;
    const section = btn.closest('.rail-sec') || btn.closest('section');
    const track = section && $('[data-rail-track]', section);
    if (!track) return;
    const card = track.firstElementChild;
    const step = card ? card.getBoundingClientRect().width + 14 : 280;
    track.scrollBy({ left: (btn.dataset.rail === 'next' ? -1 : 1) * step * 2, behavior: 'smooth' });
  });
}

function initScrollUI() {
  const head = $('#siteHead');
  const bar = $('#scrollBar');
  const toTop = $('#toTop');

  function onScroll() {
    const y = window.scrollY;
    if (head) head.classList.toggle('is-stuck', y > 12);
    if (toTop) toTop.classList.toggle('is-visible', y > 600);
    if (bar) {
      const docH = document.documentElement.scrollHeight - window.innerHeight;
      bar.style.width = `${docH > 0 ? clamp((y / docH) * 100, 0, 100) : 0}%`;
    }
  }

  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
  if (toTop) toTop.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
}
