'use strict';

const $ = (sel, ctx = document) => ctx.querySelector(sel);
const $$ = (sel, ctx = document) => Array.from(ctx.querySelectorAll(sel));

const FA = new Intl.NumberFormat('fa-IR');
const faNum = (n) => FA.format(n);
const money = (n) => `${FA.format(Math.round(n))} تومان`;

const clamp = (v, min, max) => Math.min(Math.max(v, min), max);
const byId = (id) => PRODUCTS.find((p) => p.id === id);
const catBySlug = (slug) => CATEGORIES.find((c) => c.slug === slug);

const FREE_SHIPPING = SHOP.freeShipping;
const SHIP_COST = 89000;
const PRICE_MAX = 6000000;
const GENDER_LABEL = { women: 'زنانه', men: 'مردانه', kids: 'بچگانه' };
const PAGE = document.body.dataset.page || 'home';

// در حالت مرور خصوصی ممکن است localStorage بسته باشد؛ هر دسترسی محافظت شده است
const Storage = {
  get(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch {
      return fallback;
    }
  },
  set(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      // اگر نوشتن رد شد، کاری لازم نیست
    }
  },
};

const state = {
  cart: Storage.get('cheshmak:cart', []),
  wish: Storage.get('cheshmak:wish', []),
  shop: {
    cats: [],
    gender: 'all',
    min: 0,
    max: PRICE_MAX,
    offers: false,
    q: '',
    sort: 'featured',
    limit: 12,
    wish: false,
  },
};

const saveCart = () => Storage.set('cheshmak:cart', state.cart);
const saveWish = () => Storage.set('cheshmak:wish', state.wish);

let svgSeq = 0;

// شکل فریم‌ها که هم در نسخهٔ SVG و هم در تصویرهای کوچک سبد استفاده می‌شود
const LENS_SHAPES = {
  classic: '<rect x="10" y="18" width="80" height="54" rx="15"/>',
  aviator: '<path d="M12 24H82c7 0 7 9 2 19-7 15-19 25-36 25S22 58 16 43C10 32 10 24 12 24Z"/>',
  cateye: '<path d="M10 34C16 20 42 15 64 18c14 2 24 6 26 12-4 16-16 34-40 36C26 68 8 52 10 34Z"/>',
  round: '<circle cx="50" cy="44" r="26"/>',
  oversize: '<rect x="6" y="14" width="86" height="62" rx="26"/>',
  square: '<rect x="12" y="20" width="78" height="52" rx="10"/>',
  retro: '<rect x="10" y="20" width="80" height="50" rx="21"/>',
  minimal: '<rect x="10" y="28" width="80" height="34" rx="17"/>',
  clear: '<rect x="10" y="20" width="80" height="50" rx="18"/>',
  mirror: '<path d="M12 24H82c7 0 7 9 2 19-7 15-19 25-36 25S22 58 16 43C10 32 10 24 12 24Z"/>',
  sport: '<rect x="6" y="24" width="188" height="46" rx="23"/>',
};

const METAL_SHAPES = ['aviator', 'round', 'minimal', 'mirror'];

function glassesSVG(shape = 'classic', tint = ['#1b2235', '#38405c']) {
  const uid = `g${++svgSeq}`;
  const [c1, c2] = tint.length > 1 ? tint : [tint[0] || '#1b2235', '#4a5573'];
  const isMetal = METAL_SHAPES.includes(shape);
  const isSport = shape === 'sport';
  const isClear = shape === 'clear';
  const lens = LENS_SHAPES[shape] || LENS_SHAPES.classic;
  const lensOpacity = isClear ? 0.42 : 1;

  const frameStops = isMetal
    ? '<stop offset="0" stop-color="#f2f7ff"/><stop offset=".38" stop-color="#aab9cf"/><stop offset=".72" stop-color="#75859c"/><stop offset="1" stop-color="#dfe9f7"/>'
    : '<stop offset="0" stop-color="#4d5972"/><stop offset=".45" stop-color="#2a3446"/><stop offset="1" stop-color="#161d2a"/>';

  const rightLens = isSport
    ? ''
    : `<g transform="translate(200 0) scale(-1 1)" fill="url(#lens-${uid})" stroke="url(#fr-${uid})" stroke-width="${isMetal ? 3.4 : 4.6}" stroke-linejoin="round" opacity="${lensOpacity}">${lens}</g>`;

  return `
<svg class="glasses" viewBox="0 0 200 92" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <defs>
    <linearGradient id="lens-${uid}" x1="0" y1="0" x2=".9" y2="1">
      <stop offset="0" stop-color="${c1}"/><stop offset=".55" stop-color="${c2}"/><stop offset="1" stop-color="${c1}"/>
    </linearGradient>
    <linearGradient id="fr-${uid}" x1="0" y1="0" x2="0" y2="1">${frameStops}</linearGradient>
    <linearGradient id="sheen-${uid}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#ffffff" stop-opacity=".55"/><stop offset=".5" stop-color="#9fe9ff" stop-opacity=".18"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <path d="M9 34 2 24" stroke="url(#fr-${uid})" stroke-width="${isMetal ? 3 : 5}" stroke-linecap="round"/>
  <path d="M191 34 198 24" stroke="url(#fr-${uid})" stroke-width="${isMetal ? 3 : 5}" stroke-linecap="round"/>
  <path d="M88 37c6-8 18-8 24 0" stroke="url(#fr-${uid})" stroke-width="${isMetal ? 3.2 : 5}" stroke-linecap="round" fill="none"/>
  <g fill="url(#lens-${uid})" stroke="url(#fr-${uid})" stroke-width="${isMetal ? 3.4 : 4.6}" stroke-linejoin="round" opacity="${lensOpacity}">${lens}</g>
  ${rightLens}
  <path d="M24 31c10-7 22-9 34-6" stroke="url(#sheen-${uid})" stroke-width="4" stroke-linecap="round" opacity=".8"/>
  <path d="M176 31c-10-7-22-9-34-6" stroke="url(#sheen-${uid})" stroke-width="4" stroke-linecap="round" opacity=".6"/>
</svg>`;
}

// مشخصات فریم از دسته‌بندی حساب می‌شود تا برای هر محصول تکرار نشود
function productSpecs(p) {
  const metal = METAL_SHAPES.includes(p.cat);
  const width =
    p.gender === 'kids'
      ? '۱۲۴ mm'
      : p.cat === 'oversize'
        ? '۱۴۸ mm'
        : p.cat === 'sport'
          ? '۱۴۲ mm'
          : '۱۳۸ mm';
  return {
    material: metal ? 'تیتانیوم / استیل' : p.cat === 'clear' ? 'استات کریستال' : 'استات ایتالیایی',
    size: width,
    weight: p.gender === 'kids' ? '۱۸ گرم' : metal ? '۲۱ گرم' : '۲۶ گرم',
    lens:
      p.cat === 'mirror' ? 'آینه‌ای UV400' : p.cat === 'sport' ? 'پلاریزه UV400' : 'گرادیان UV400',
  };
}

const productImage = (p) => `assets/products/${p.id}.jpg`;

// فریم برداری فقط وقتی کشیده می‌شود که عکس محصول لود نشود
function imgFallback(img) {
  img.style.display = 'none';
  const art = img.parentNode && img.parentNode.querySelector('.p-card__art');
  if (!art || art.firstElementChild) return;
  const product = byId(img.dataset.id);
  if (product) art.innerHTML = glassesSVG(product.cat, product.colors);
}

const discountOf = (p) => (p.oldPrice ? Math.round((1 - p.price / p.oldPrice) * 100) : 0);

// در ریل‌های صفحهٔ اصلی، ویترین و علاقه‌مندی‌ها استفاده می‌شود
function productCard(p) {
  const off = discountOf(p);
  const wished = state.wish.includes(p.id);
  const cat = catBySlug(p.cat);

  // قاب برداری فقط هنگام خطای تصویر ساخته می‌شود (imgFallback)؛
  // بنابراین هر کارت یک SVG کامل و گرادیان اضافه در DOM ندارد.
  return `
<article class="p-card" data-id="${p.id}">
  <div class="p-card__visual">
    <div class="p-card__art"></div>
    <img class="p-card__img" src="${productImage(p)}" alt="${p.name}" data-id="${p.id}" width="1024" height="1024" loading="lazy" decoding="async" onerror="imgFallback(this)">
    <div class="p-card__badges">
      ${off ? `<span class="tag tag--off">${faNum(off)}٪ تخفیف</span>` : ''}
      ${p.badge ? `<span class="tag ${p.badge === 'ویژه' ? 'tag--hot' : 'tag--new'}">${p.badge}</span>` : ''}
    </div>
    <button class="p-card__wish ${wished ? 'is-on' : ''}" data-wish="${p.id}" aria-label="افزودن به علاقه‌مندی‌ها" aria-pressed="${wished}">
      <svg><use href="#i-heart"/></svg>
    </button>
    <a class="p-card__open" href="product.html?id=${p.id}" aria-label="مشاهده ${p.name}"></a>
  </div>
  <div class="p-card__body">
    <div class="p-card__meta">
      <span class="p-card__brand">${p.brand}</span>
      <span class="p-card__cat">${cat ? cat.name : ''} · ${GENDER_LABEL[p.gender]}</span>
    </div>
    <h3 class="p-card__name"><a href="product.html?id=${p.id}">${p.name}</a></h3>
    <div class="p-card__foot">
      <div class="p-card__prices">
        <span class="p-card__price">${faNum(p.price)} <small>تومان</small></span>
        ${p.oldPrice ? `<span class="p-card__old">${faNum(p.oldPrice)}</span>` : ''}
      </div>
      <button class="p-card__add" data-add="${p.id}" aria-label="افزودن ${p.name} به سبد خرید">
        <svg><use href="#i-cart"/></svg>
      </button>
    </div>
  </div>
</article>`;
}

function railSection(cat, items) {
  return `
<section class="sec rail-sec" id="cat-${cat.slug}">
  <div class="shell">
    <div class="sec-head">
      <div class="sec-head__copy" data-reveal>
        <span class="eyebrow"><span class="pulse-dot"></span> ${cat.sub}</span>
        <h2 class="h2">عینک ${cat.name}</h2>
      </div>
      <div class="sec-head__side" data-reveal>
        <div class="rail-nav">
          <button class="icon-btn rail-nav__btn" data-rail="prev" aria-label="محصولات قبلی"><svg style="transform:scaleX(-1)"><use href="#i-chevron"/></svg></button>
          <button class="icon-btn rail-nav__btn" data-rail="next" aria-label="محصولات بعدی"><svg><use href="#i-chevron"/></svg></button>
        </div>
        <a href="shop.html?cat=${cat.slug}" class="btn btn--ghost btn--sm">دیدن همه <svg><use href="#i-arrow"/></svg></a>
      </div>
    </div>
    <div class="rail">
      <div class="rail__track" data-rail-track>
        ${items.map(productCard).join('')}
      </div>
    </div>
  </div>
</section>`;
}

function renderCatStrip() {
  const box = $('#catStrip');
  if (!box) return;
  box.innerHTML = CATEGORIES.map(
    (c) =>
      `<a href="shop.html?cat=${c.slug}" class="cat-strip__item"><i style="background:${c.tint[1]}"></i>${c.name}</a>`
  ).join('');
}

function renderHomeRails() {
  const groups = [
    ['#railsA', CATEGORIES.slice(0, 3)],
    ['#railsB', CATEGORIES.slice(3, 7)],
    ['#railsC', CATEGORIES.slice(7)],
  ];
  groups.forEach(([sel, cats]) => {
    const box = $(sel);
    if (!box) return;
    box.innerHTML = cats
      .map((cat) =>
        railSection(
          cat,
          PRODUCTS.filter((p) => p.cat === cat.slug)
        )
      )
      .join('');
  });
}

function renderOffers() {
  const track = $('#offerTrack');
  if (!track) return;
  const offers = PRODUCTS.filter((p) => p.oldPrice)
    .sort((a, b) => discountOf(b) - discountOf(a))
    .slice(0, 8);
  track.innerHTML = offers.map(productCard).join('');
}

function renderWishRail() {
  const track = $('#wishTrack');
  const empty = $('#wishlistEmpty');
  const count = $('#wishInlineCount');
  if (!track) return;
  const items = state.wish.map(byId).filter(Boolean);
  track.innerHTML = items.map(productCard).join('');
  if (empty) empty.hidden = items.length > 0;
  if (count)
    count.textContent = items.length
      ? `${faNum(items.length)} محصول ذخیره شده`
      : 'هیچ محصولی ذخیره نشده';
}

function renderTestimonials() {
  const track = $('#testiTrack');
  if (!track) return;
  track.innerHTML = TESTIMONIALS.map(
    (t) => `
    <article class="testi-card">
      <span class="quote-mark">”</span>
      <p>${t.text}</p>
      <div class="stars">${'<svg><use href="#i-star"/></svg>'.repeat(t.rating)}</div>
      <div class="testi-card__who">
        <span class="avatar">${t.name.charAt(0)}</span>
        <div><strong>${t.name}</strong><small>${t.role}</small></div>
      </div>
    </article>`
  ).join('');
}

function readShopParams() {
  const params = new URLSearchParams(location.search);
  const s = state.shop;
  const cat = params.get('cat');
  if (cat && catBySlug(cat)) s.cats = [cat];
  const gender = params.get('gender');
  if (['women', 'men', 'kids'].includes(gender)) s.gender = gender;
  if (params.get('sort') === 'off') s.offers = true;
  if (params.get('wish') === '1') s.wish = true;
  const q = params.get('q');
  if (q) s.q = q;
  const sort = params.get('sort');
  if (['cheap', 'expensive', 'rating', 'new'].includes(sort)) s.sort = sort;
  // لینک «تخفیف‌ها» هم فیلتر تخفیف را روشن می‌کند و هم مرتب‌سازی را تخفیف‌محور
  if (sort === 'off') s.sort = 'off';
}

function matchesShop(p) {
  const s = state.shop;
  if (s.wish && !state.wish.includes(p.id)) return false;
  if (s.cats.length && !s.cats.includes(p.cat)) return false;
  if (s.gender !== 'all' && p.gender !== s.gender) return false;
  if (p.price < s.min || p.price > s.max) return false;
  if (s.offers && !p.oldPrice) return false;
  if (s.q) {
    const cat = catBySlug(p.cat);
    const hay = `${p.name} ${p.brand} ${cat ? cat.name : ''} ${GENDER_LABEL[p.gender]}`;
    if (!hay.includes(s.q)) return false;
  }
  return true;
}

function sortShop(list) {
  const copy = list.slice();
  switch (state.shop.sort) {
    case 'cheap':
      copy.sort((a, b) => a.price - b.price);
      break;
    case 'expensive':
      copy.sort((a, b) => b.price - a.price);
      break;
    case 'rating':
      copy.sort((a, b) => b.rating - a.rating || b.reviews - a.reviews);
      break;
    case 'new':
      copy.sort(
        (a, b) => Number(b.badge === 'جدید') - Number(a.badge === 'جدید') || b.reviews - a.reviews
      );
      break;
    case 'off':
      copy.sort((a, b) => discountOf(b) - discountOf(a));
      break;
    default:
      copy.sort((a, b) => (b.badge ? 1 : 0) - (a.badge ? 1 : 0) || b.reviews - a.reviews);
  }
  return copy;
}

function shopTitle() {
  const s = state.shop;
  if (s.q) return `نتیجه جست‌وجو: «${s.q}»`;
  if (s.wish) return 'علاقه‌مندی‌های من';
  if (s.offers) return 'محصولات تخفیف‌دار';
  if (s.cats.length === 1) return `عینک ${catBySlug(s.cats[0]).name}`;
  if (s.gender !== 'all') return `کالکشن ${GENDER_LABEL[s.gender]}`;
  return `همه ${faNum(PRODUCTS.length)} عینک`;
}

function syncShopUrl() {
  const s = state.shop;
  const params = new URLSearchParams();
  if (s.cats.length === 1) params.set('cat', s.cats[0]);
  if (s.gender !== 'all') params.set('gender', s.gender);
  if (s.offers) params.set('sort', 'off');
  if (s.wish) params.set('wish', '1');
  if (s.q) params.set('q', s.q);
  if (s.sort !== 'featured' && !s.offers) params.set('sort', s.sort);
  const qs = params.toString();
  try {
    history.replaceState(null, '', qs ? `?${qs}` : location.pathname);
  } catch {
    // باز کردن shop.html مستقیم از دیسک اجازهٔ تغییر آدرس را نمی‌دهد
  }
}

function renderShopChips() {
  const cats = $('#shopCats');
  if (cats) {
    cats.innerHTML = [
      `<button class="chip ${state.shop.cats.length ? '' : 'is-active'}" data-shopcat="all">همه</button>`,
    ]
      .concat(
        CATEGORIES.map(
          (c) =>
            `<button class="chip ${state.shop.cats.includes(c.slug) ? 'is-active' : ''}" data-shopcat="${c.slug}">${c.name}</button>`
        )
      )
      .join('');
  }

  const panelCats = $('#filterCats');
  if (panelCats) {
    panelCats.innerHTML = CATEGORIES.map(
      (c) =>
        `<label class="opt"><input type="checkbox" value="${c.slug}" ${state.shop.cats.includes(c.slug) ? 'checked' : ''}><span>${c.name}</span><small>${faNum(PRODUCTS.filter((p) => p.cat === c.slug).length)}</small></label>`
    ).join('');
  }

  $$('#filterGenders .chip').forEach((chip) => {
    chip.classList.toggle('is-active', chip.dataset.gender === state.shop.gender);
  });

  const only = $('#onlyOffers');
  if (only) only.checked = state.shop.offers;

  const range = $('#priceRange');
  if (range) range.value = state.shop.max;
  const label = $('#priceLabel');
  if (label) label.textContent = `تا ${money(state.shop.max)}`;

  const search = $('#shopSearch');
  if (search) search.value = state.shop.q;
  const sort = $('#sortSelect');
  if (sort) sort.value = state.shop.offers ? 'off' : state.shop.sort;
}

function renderActiveFilters() {
  const box = $('#activeFilters');
  if (!box) return;
  const chips = [];
  state.shop.cats.forEach((slug) =>
    chips.push(
      `<button class="filter-pill" data-remove-cat="${slug}">${catBySlug(slug).name} <svg><use href="#i-close"/></svg></button>`
    )
  );
  if (state.shop.gender !== 'all')
    chips.push(
      `<button class="filter-pill" data-remove-gender>${GENDER_LABEL[state.shop.gender]} <svg><use href="#i-close"/></svg></button>`
    );
  if (state.shop.offers)
    chips.push(
      '<button class="filter-pill" data-remove-offers>فقط تخفیف‌دار <svg><use href="#i-close"/></svg></button>'
    );
  if (state.shop.max < PRICE_MAX)
    chips.push(
      `<button class="filter-pill" data-remove-price>تا ${money(state.shop.max)} <svg><use href="#i-close"/></svg></button>`
    );
  if (state.shop.q)
    chips.push(
      `<button class="filter-pill" data-remove-q>«${state.shop.q}» <svg><use href="#i-close"/></svg></button>`
    );
  if (state.shop.wish)
    chips.push(
      '<button class="filter-pill" data-remove-wish>علاقه‌مندی‌ها <svg><use href="#i-close"/></svg></button>'
    );
  box.innerHTML = chips.join('');
  box.hidden = chips.length === 0;
}

function renderCollection() {
  const key = new URLSearchParams(location.search).get('c') === 'bestsellers' ? 'bestsellers' : 'budget';
  const meta = COLLECTIONS[key];
  const items = collectionItems(key);
  const stats = collectionStats(items);

  document.title = `${meta.name} | چشمک`;
  const crumb = $('#collectionCrumb');
  if (crumb) crumb.textContent = `کالکشن ${meta.name}`;
  const title = $('#collectionTitle');
  if (title) title.textContent = `کالکشن ${meta.name}`;
  const sub = $('#collectionSub');
  if (sub) sub.textContent = meta.lead;

  const grid = $('#collectionGrid');
  if (grid) grid.innerHTML = items.map(productCard).join('');

  const statsBox = $('#collectionStats');
  if (statsBox) {
    statsBox.innerHTML = `
      <div><b>${faNum(items.length)}</b><span>قاب</span></div>
      <div><b>${faNum(stats.min)}</b><span>ارزان‌ترین (تومان)</span></div>
      <div><b>${faNum(stats.max)}</b><span>گران‌ترین (تومان)</span></div>
      <div><b>${faNum(stats.avg)}</b><span>میانگین قیمت</span></div>`;
  }

  const note = $('#collectionNote');
  if (note) {
    note.textContent = stats.saved
      ? `در این کالکشن ${money(stats.saved)} تخفیف روی قیمت قبلی محصولات هست.`
      : 'همهٔ قیمت‌ها به‌روز و بدون تخفیف قبلی ثبت شده‌اند.';
  }
}

function renderShop(reset = false) {
  const grid = $('#shopGrid');
  if (!grid) return;
  if (reset) state.shop.limit = 12;

  const all = sortShop(PRODUCTS.filter(matchesShop));
  const shown = all.slice(0, state.shop.limit);

  grid.innerHTML = shown.map(productCard).join('');
  grid.hidden = all.length === 0;

  const empty = $('#shopEmpty');
  if (empty) empty.hidden = all.length !== 0;

  const more = $('#loadMore');
  if (more) {
    more.hidden = all.length <= state.shop.limit;
    more.innerHTML = `نمایش ${faNum(Math.min(12, all.length - state.shop.limit))} محصول بیشتر <svg><use href="#i-plus"/></svg>`;
  }

  const count = $('#resultCount');
  if (count) count.innerHTML = `<b>${faNum(all.length)}</b> محصول`;

  const title = $('#shopTitle');
  if (title) title.textContent = shopTitle();

  const crumb = $('#shopCrumb');
  if (crumb) crumb.textContent = shopTitle();

  // عددهای هدر ویترین از همان داده‌های واقعی خوانده می‌شود، نه متن ثابت
  const heroCount = $('.shop-hero__stats div b');
  if (heroCount) heroCount.textContent = faNum(PRODUCTS.length);

  const docTitle = shopTitle();
  document.title = `${docTitle} | چشمک`;

  renderShopChips();
  renderActiveFilters();
  syncShopUrl();
}

function renderProduct() {
  const root = $('#productRoot');
  if (!root) return;

  const params = new URLSearchParams(location.search);
  const p = byId(params.get('id')) || PRODUCTS[0];
  const cat = catBySlug(p.cat);
  const off = discountOf(p);
  const specs = productSpecs(p);
  const wished = state.wish.includes(p.id);
  const related = PRODUCTS.filter((x) => x.cat === p.cat && x.id !== p.id).slice(0, 4);
  const alsoLike = PRODUCTS.filter((x) => x.cat !== p.cat && x.gender === p.gender).slice(0, 8);

  document.title = `${p.name} | چشمک`;

  const crumbs = $('#productCrumbs');
  if (crumbs) {
    crumbs.innerHTML = `
      <a href="index.html">خانه</a><span>/</span>
      <a href="shop.html">فروشگاه</a><span>/</span>
      <a href="shop.html?cat=${p.cat}">${cat ? cat.name : ''}</a><span>/</span>
      <b>${p.name}</b>`;
  }

  root.innerHTML = `
  <div class="product">
    <div class="product__media">
      <div class="product__stage" id="productStage">
        ${glassesSVG(p.cat, p.colors)}
        <img src="${productImage(p)}" alt="${p.name}" onerror="this.style.display='none'">
        ${off ? `<span class="tag tag--off product__off">${faNum(off)}٪ تخفیف</span>` : ''}
      </div>
      <div class="product__thumbs" role="tablist" aria-label="نمای محصول">
        <button class="product__thumb is-active" data-zoom="1" aria-label="نمای کامل"><img src="${productImage(p)}" alt="" onerror="this.style.display='none'"></button>
        <button class="product__thumb" data-zoom="1.5" aria-label="نمای نزدیک"><img src="${productImage(p)}" alt="" style="transform:scale(1.5)" onerror="this.style.display='none'"></button>
        <button class="product__thumb" data-zoom="2" aria-label="جزئیات فریم"><img src="${productImage(p)}" alt="" style="transform:scale(2)" onerror="this.style.display='none'"></button>
      </div>
    </div>

    <div class="product__info">
      <div class="product__brand">${p.brand} <span>·</span> ${cat ? cat.name : ''} <span>·</span> ${GENDER_LABEL[p.gender]}</div>
      <h1 class="product__title">${p.name}</h1>
      <div class="product__rating">
        <span class="stars"><svg><use href="#i-star"/></svg> ${faNum(p.rating)}</span>
        <span class="muted">از ${faNum(p.reviews)} نظر ثبت‌شده</span>
        ${p.badge ? `<span class="tag tag--new">${p.badge}</span>` : ''}
      </div>

      <div class="product__price-row">
        <span class="product__price">${faNum(p.price)} <small>تومان</small></span>
        ${p.oldPrice ? `<span class="product__old">${faNum(p.oldPrice)}</span>` : ''}
      </div>

      <p class="product__desc">قاب ${cat ? cat.name : ''} با لنز ${specs.lens}، پوشش ضدخش و فریم ${specs.material}. مناسب استفاده روزانه، رانندگی و سفر. همراه با کیف چرمی، دستمال مخصوص و گارانتی ۱۸ ماهه فریم.</p>

      <div class="product__colors">
        <span class="product__label">رنگ فریم</span>
        <div class="swatches">
          ${p.colors.map((c, i) => `<button class="swatch swatch--lg ${i === 0 ? 'is-active' : ''}" style="background:${c}" aria-label="رنگ ${faNum(i + 1)}"></button>`).join('')}
        </div>
      </div>

      <div class="product__specs">
        <div class="spec"><small>جنس فریم</small><b>${specs.material}</b></div>
        <div class="spec"><small>عرض فریم</small><b>${specs.size}</b></div>
        <div class="spec"><small>وزن</small><b>${specs.weight}</b></div>
        <div class="spec"><small>نوع لنز</small><b>${specs.lens}</b></div>
        <div class="spec"><small>رده سنی</small><b>${GENDER_LABEL[p.gender]}</b></div>
        <div class="spec"><small>گارانتی</small><b>۱۸ ماه</b></div>
      </div>

      <div class="product__buy">
        <div class="qty qty--lg">
          <button data-pqty="-1" aria-label="کاهش تعداد"><svg><use href="#i-minus"/></svg></button>
          <span id="pqty">۱</span>
          <button data-pqty="1" aria-label="افزایش تعداد"><svg><use href="#i-plus"/></svg></button>
        </div>
        <button class="btn btn--primary product__add" data-add="${p.id}" data-qty-source="#pqty">افزودن به سبد <svg><use href="#i-cart"/></svg></button>
        <button class="icon-btn product__wish ${wished ? 'is-on' : ''}" data-wish="${p.id}" aria-pressed="${wished}" aria-label="علاقه‌مندی">
          <svg><use href="#i-heart"/></svg>
        </button>
      </div>

      <ul class="product__perks">
        <li><svg><use href="#i-truck"/></svg> ارسال رایگان بالای ۵ میلیون تومان</li>
        <li><svg><use href="#i-refresh"/></svg> ۷ روز بازگشت بی‌قید و شرط</li>
        <li><svg><use href="#i-shield"/></svg> ضمانت اصالت کالا</li>
        <li><svg><use href="#i-clock"/></svg> تحویل ۱ تا ۳ روز کاری</li>
      </ul>

      <div class="product__accordion">
        <details open><summary>توضیحات و جنس</summary><p>فریم ${specs.material} با لولای فنری و پدهای بینی سیلیکونی؛ لنز ${specs.lens} با پوشش ضدخش و ضدآب. وزن ${specs.weight} برای استفاده طولانی بدون فشار روی گوش و بینی.</p></details>
        <details><summary>راهنمای اندازه</summary><p>عرض فریم ${specs.size} است. برای صورت‌های پهن، قاب اورسایز و مربعی انتخاب بهتری است؛ صورت‌های زاویه‌دار با گرد و مینیمال هماهنگ‌تر می‌شوند.</p></details>
        <details><summary>ارسال و بازگشت</summary><p>سفارش‌های ثبت‌شده تا ساعت ۱۴ همان روز ارسال می‌شوند. بالای ۵ میلیون تومان ارسال رایگان است و تا ۷ روز می‌توانی کالا را بازگردانی.</p></details>
      </div>
    </div>
  </div>

  <section class="sec product__related">
    <div class="sec-head">
      <div class="sec-head__copy">
        <span class="eyebrow"><span class="pulse-dot"></span> همان سبک</span>
        <h2 class="h2">${related.length ? `مدل‌های دیگر ${cat ? cat.name : ''}` : 'پیشنهاد چشمک'}</h2>
      </div>
      <div class="sec-head__side">
        <a href="shop.html?cat=${p.cat}" class="btn btn--ghost btn--sm">دیدن همه <svg><use href="#i-arrow"/></svg></a>
      </div>
    </div>
    <div class="rail"><div class="rail__track">${(related.length ? related : alsoLike.slice(0, 4)).map(productCard).join('')}</div></div>
  </section>`;

  const stage = $('#productStage');
  $$('.product__thumb').forEach((thumb) => {
    thumb.addEventListener('click', () => {
      $$('.product__thumb').forEach((t) => t.classList.remove('is-active'));
      thumb.classList.add('is-active');
      const img = $('img', stage);
      if (img) img.style.transform = `scale(${thumb.dataset.zoom})`;
    });
  });

  const buyQty = $('#pqty');
  $$('[data-pqty]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const next = clamp(Number(buyQty.dataset.value || 1) + Number(btn.dataset.pqty), 1, 10);
      buyQty.dataset.value = String(next);
      buyQty.textContent = faNum(next);
    });
  });

  $$('.swatch--lg').forEach((sw) => {
    sw.addEventListener('click', () => {
      $$('.swatch--lg').forEach((s) => s.classList.remove('is-active'));
      sw.classList.add('is-active');
    });
  });

  $$('[data-reveal]').forEach((el) => el.classList.add('is-in'));
}

function cartTotals() {
  let count = 0;
  let subtotal = 0;
  let discount = 0;
  state.cart.forEach((line) => {
    const p = byId(line.id);
    if (!p) return;
    count += line.qty;
    subtotal += p.price * line.qty;
    if (p.oldPrice) discount += (p.oldPrice - p.price) * line.qty;
  });
  const shipping = subtotal === 0 || subtotal >= FREE_SHIPPING ? 0 : SHIP_COST;
  return { count, subtotal, discount, shipping, total: subtotal + shipping };
}

function updateBadges() {
  const { count } = cartTotals();
  [$('#cartCount'), $('#cartCountMob')].forEach((el) => {
    if (!el) return;
    el.textContent = faNum(count);
    el.classList.toggle('is-visible', count > 0);
  });
  [$('#wishCount'), $('#wishCountMob')].forEach((el) => {
    if (!el) return;
    el.textContent = faNum(state.wish.length);
    el.classList.toggle('is-visible', state.wish.length > 0);
  });
  const wd = $('#wishDrawerCount');
  if (wd) wd.textContent = faNum(state.wish.length);
  const cd = $('#cartDrawerCount');
  if (cd) cd.textContent = `${faNum(count)} کالا`;
}

function toast(message, type = 'ok') {
  const wrap = $('#toasts');
  if (!wrap) return;
  const el = document.createElement('div');
  el.className = `toast ${type === 'warn' ? 'toast--warn' : ''}`;
  el.innerHTML = `
    <span class="toast__icon"><svg><use href="#${type === 'warn' ? 'i-heart' : 'i-check'}"/></svg></span>
    <span>${message}</span>`;
  wrap.appendChild(el);
  setTimeout(() => {
    el.classList.add('is-out');
    setTimeout(() => el.remove(), 400);
  }, 2600);
}
