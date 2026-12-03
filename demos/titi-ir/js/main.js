'use strict';

// یک شنوندهٔ سراسری تا کارت‌های تازه‌ساخته هم کار کنند
function bindGlobalEvents() {
  document.addEventListener('click', (e) => {
    const add = e.target.closest('[data-add]');
    if (add) {
      e.preventDefault();
      const src = add.dataset.qtySource ? $(add.dataset.qtySource) : null;
      const qty = src ? Number(src.dataset.value || 1) : 1;
      addToCart(add.dataset.add, qty, add);
      return;
    }

    const wish = e.target.closest('[data-wish]');
    if (wish) {
      e.preventDefault();
      toggleWish(wish.dataset.wish);
      return;
    }

    const qty = e.target.closest('[data-qty]');
    if (qty) {
      setQty(qty.dataset.id, Number(qty.dataset.qty));
      return;
    }

    const remove = e.target.closest('[data-remove]');
    if (remove) {
      removeLine(remove.dataset.remove);
      return;
    }

    if (e.target.closest('[data-open-cart]')) {
      e.preventDefault();
      openLayer('cartDrawer');
      return;
    }
    if (e.target.closest('[data-open-wish]')) {
      e.preventDefault();
      openLayer('wishDrawer');
      return;
    }
    if (e.target.closest('[data-open-menu]')) {
      e.preventDefault();
      openLayer('mobileMenu');
      return;
    }
    if (e.target.closest('[data-open-search]')) {
      e.preventDefault();
      renderSearchResults('');
      openLayer('searchOverlay');
      return;
    }
    if (e.target.closest('[data-close-all]')) {
      e.preventDefault();
      closeLayers();
      return;
    }
    if (e.target.id === 'overlay' || e.target.id === 'filtersBackdrop') {
      closeLayers();
      return;
    }
    if (e.target.id === 'searchOverlay' && !e.target.closest('.search-box')) {
      closeLayers();
      return;
    }

    const term = e.target.closest('[data-term]');
    if (term) {
      const input = $('#globalSearch');
      if (input) input.value = term.dataset.term;
      renderSearchResults(term.dataset.term);
      return;
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeLayers();
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      renderSearchResults('');
      openLayer('searchOverlay');
    }
  });

  // دکمهٔ سبد خرید فرم ثبت سفارش را باز می‌کند
  const checkout = $('#checkoutBtn');
  if (checkout) {
    checkout.addEventListener('click', openCheckout);
  }

  const wishAddAll = $('#wishAddAll');
  if (wishAddAll) {
    wishAddAll.addEventListener('click', () => {
      if (!state.wish.length) {
        toast('لیست علاقه‌مندی خالی است.', 'warn');
        return;
      }
      state.wish.forEach((id) => {
        const line = state.cart.find((l) => l.id === id);
        if (line) line.qty = clamp(line.qty + 1, 1, 10);
        else state.cart.push({ id, qty: 1 });
      });
      saveCart();
      renderCart();
      updateBadges();
      toast('همه محصولات ذخیره‌شده به سبد اضافه شدند');
      openLayer('cartDrawer');
    });
  }

  const clearWish = $('#clearWish');
  if (clearWish) {
    clearWish.addEventListener('click', () => {
      if (!state.wish.length) {
        toast('لیست علاقه‌مندی خالی است.', 'warn');
        return;
      }
      state.wish = [];
      saveWish();
      updateBadges();
      renderWishDrawer();
      renderWishRail();
      toast('لیست علاقه‌مندی پاک شد', 'warn');
    });
  }

  const globalSearch = $('#globalSearch');
  if (globalSearch) {
    globalSearch.addEventListener('input', (e) => renderSearchResults(e.target.value));
    globalSearch.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        const q = globalSearch.value.trim();
        if (q) location.href = `shop.html?q=${encodeURIComponent(q)}`;
      }
    });
  }

  const newsForm = $('#newsletterForm');
  if (newsForm) {
    newsForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const input = $('#newsEmail');
      const note = $('#newsNote');
      const value = input.value.trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
        note.textContent = 'ایمیل معتبر وارد کن؛ مثلاً name@example.com';
        note.style.color = '#ffb3bd';
        toast('ایمیل وارد شده معتبر نیست', 'warn');
        return;
      }
      note.textContent = `عضویت انجام شد! کد تخفیف به ${value} ارسال می‌شود.`;
      note.style.color = '#35e6c4';
      input.value = '';
      toast('به باشگاه چشمک خوش آمدی');
    });
  }
}

// کنترل‌های صفحهٔ ویترین
function bindShopEvents() {
  const cats = $('#shopCats');
  if (cats) {
    cats.addEventListener('click', (e) => {
      const chip = e.target.closest('[data-shopcat]');
      if (!chip) return;
      const slug = chip.dataset.shopcat;
      setShop({ cats: slug === 'all' ? [] : [slug] });
    });
  }

  const panelCats = $('#filterCats');
  if (panelCats) {
    panelCats.addEventListener('change', () => {
      const picked = $$('#filterCats input:checked').map((i) => i.value);
      setShop({ cats: picked });
    });
  }

  const genders = $('#filterGenders');
  if (genders) {
    genders.addEventListener('click', (e) => {
      const chip = e.target.closest('[data-gender]');
      if (!chip) return;
      setShop({ gender: chip.dataset.gender });
    });
  }

  const range = $('#priceRange');
  if (range) {
    range.addEventListener('input', () => {
      const label = $('#priceLabel');
      if (label) label.textContent = `تا ${money(Number(range.value))}`;
    });
    range.addEventListener('change', () => setShop({ max: Number(range.value) }));
  }

  const onlyOffers = $('#onlyOffers');
  if (onlyOffers)
    onlyOffers.addEventListener('change', () => setShop({ offers: onlyOffers.checked }));

  const reset = () => {
    setShop({
      cats: [],
      gender: 'all',
      min: 0,
      max: PRICE_MAX,
      offers: false,
      q: '',
      sort: 'featured',
      wish: false,
    });
    const sortSel = $('#sortSelect');
    if (sortSel) sortSel.value = 'featured';
  };
  ['#resetFilters', '#resetFilters2'].forEach((sel) => {
    const btn = $(sel);
    if (btn) btn.addEventListener('click', reset);
  });

  const apply = $('#applyFilters');
  if (apply)
    apply.addEventListener('click', () => {
      closeFilters();
    });

  const open = $('#openFilters');
  if (open) open.addEventListener('click', openFilters);
  const close = $('#closeFilters');
  if (close) close.addEventListener('click', closeFilters);

  const sortSel = $('#sortSelect');
  if (sortSel) {
    sortSel.addEventListener('change', () => {
      const value = sortSel.value;
      setShop(value === 'off' ? { offers: true, sort: 'off' } : { offers: false, sort: value });
    });
  }

  let searchTimer = null;
  const search = $('#shopSearch');
  if (search) {
    search.addEventListener('input', () => {
      clearTimeout(searchTimer);
      const value = search.value.trim();
      searchTimer = setTimeout(() => setShop({ q: value }), 200);
    });
  }

  const more = $('#loadMore');
  if (more) {
    more.addEventListener('click', () => {
      state.shop.limit += 12;
      renderShop();
    });
  }

  const active = $('#activeFilters');
  if (active) {
    active.addEventListener('click', (e) => {
      if (e.target.closest('[data-remove-cat]')) {
        const slug = e.target.closest('[data-remove-cat]').dataset.removeCat;
        setShop({ cats: state.shop.cats.filter((c) => c !== slug) });
      } else if (e.target.closest('[data-remove-gender]')) setShop({ gender: 'all' });
      else if (e.target.closest('[data-remove-offers]')) setShop({ offers: false, sort: 'featured' });
      else if (e.target.closest('[data-remove-price]')) setShop({ max: PRICE_MAX });
      else if (e.target.closest('[data-remove-q]')) setShop({ q: '' });
      else if (e.target.closest('[data-remove-wish]')) setShop({ wish: false });
    });
  }
}

document.addEventListener('DOMContentLoaded', async () => {
  // اگر بک‌اند روشن باشد، محصولات از دیتابیس خوانده می‌شوند؛
  // در حالت استاتیک همان دادهٔ js/data.js استفاده می‌شود.
  await loadCatalogFromServer();

  renderCart();
  renderWishDrawer();
  updateBadges();

  const announce = $('#announceTrack');
  if (announce) announce.innerHTML += announce.innerHTML;

  initScrollUI();
  initRails();
  bindGlobalEvents();

  if (PAGE === 'home') {
    renderCatStrip();
    renderHomeRails();
    renderOffers();
    renderWishRail();
    renderTestimonials();
    initHero();
    initCountdown();
    initCounters();
    initTestimonials();
  }

  if (PAGE === 'shop') {
    readShopParams();
    renderShop(true);
    bindShopEvents();
  }

  if (PAGE === 'collection') {
    renderCollection();
  }

  if (PAGE === 'product') {
    renderProduct();
  }

  initReveal();
  initTilt();
});
