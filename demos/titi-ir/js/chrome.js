(function () {
  'use strict';

  // هدر، کشوها و فوتر مشترک همهٔ صفحه‌ها
  // اسپرایت آیکون‌ها در icons.js است و همراه هدر تزریق می‌شود
  const page = document.body.dataset.page || 'home';
  const navClass = (name) => (page === name ? 'nav__link is-active' : 'nav__link');

  const announce = `
  <div class="announce">
    <div class="announce__track" id="announceTrack">
      <span><svg><use href="#i-truck"/></svg> ارسال رایگان برای خریدهای بالای ۵ میلیون تومان</span>
      <span><svg><use href="#i-shield"/></svg> ضمانت اصالت و ۱۸ ماه گارانتی فریم</span>
      <span><svg><use href="#i-gift"/></svg> با کد <b>CHESHM20</b> بیست درصد تخفیف اولین خرید</span>
      <span><svg><use href="#i-refresh"/></svg> هفت روز بازگشت بی‌قید و شرط</span>
    </div>
  </div>`;

  const header = `
  <header class="site-head" id="siteHead">
    <div class="shell head-inner">
      <a href="index.html" class="brand" aria-label="چشمک، خانه">
        <span class="brand__mark"><svg><use href="#i-glasses"/></svg></span>
        <span class="brand__text">
          <span class="brand__name">چشمک</span>
          <span class="brand__tag">EYEWEAR HOUSE</span>
        </span>
      </a>

      <nav class="nav" aria-label="ناوبری اصلی">
        <a href="index.html" class="${navClass('home')}">خانه</a>
        <div class="nav__item">
          <a href="shop.html" class="${navClass('shop')}">ویترین عینک <svg><use href="#i-chevron"/></svg></a>
          <div class="mega" id="megaMenu">
            <a href="shop.html" class="mega__all">هر ۱۱ سبک عینک در یک صفحه</a>
          </div>
        </div>
        <a href="shop.html?gender=women" class="nav__link">زنانه</a>
        <a href="shop.html?gender=men" class="nav__link">مردانه</a>
        <a href="shop.html?gender=kids" class="nav__link">بچگانه</a>
        <a href="shop.html?sort=off" class="nav__link hot">تخفیف‌ها</a>
        <a href="index.html#testimonials" class="nav__link">نظرات</a>
      </nav>

      <div class="head-actions">
        <button class="icon-btn" data-open-search aria-label="جست‌وجوی محصولات"><svg><use href="#i-search"/></svg></button>
        <button class="icon-btn" data-open-wish aria-label="علاقه‌مندی‌ها">
          <svg><use href="#i-heart"/></svg><span class="count-pill" id="wishCount">۰</span>
        </button>
        <button class="icon-btn" data-open-cart aria-label="سبد خرید">
          <svg><use href="#i-cart"/></svg><span class="count-pill" id="cartCount">۰</span>
        </button>
        <button class="icon-btn hamburger" data-open-menu aria-label="منو" aria-expanded="false">
          <span></span><span></span><span></span>
        </button>
      </div>
    </div>
  </header>`;

  const cartDrawer = `
  <aside class="drawer" id="cartDrawer" aria-hidden="true" aria-label="سبد خرید">
    <div class="drawer__head">
      <div class="drawer__title"><svg><use href="#i-cart"/></svg> سبد خرید <small id="cartDrawerCount">۰ کالا</small></div>
      <button class="icon-btn" data-close-all aria-label="بستن"><svg><use href="#i-close"/></svg></button>
    </div>
    <div class="drawer__body">
      <div class="ship" id="shipBox">
        <span class="ship__pct" id="shipPct">۰٪</span>
        <div class="ship__head">
          <svg><use href="#i-truck"/></svg>
          <span id="shipText">خرید بالای <b>۵٬۰۰۰٬۰۰۰ تومان</b> ارسال رایگان دارد</span>
        </div>
        <div class="ship__track" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0" id="shipBar">
          <div class="ship__fill" id="shipFill"></div>
        </div>
        <div class="ship__marks" id="shipMarks">
          <span>۰</span><span>۱٬۲۵۰٬۰۰۰</span><span>۲٬۵۰۰٬۰۰۰</span><span>۳٬۷۵۰٬۰۰۰</span><span>۵٬۰۰۰٬۰۰۰</span>
        </div>
      </div>
      <div id="cartItems"></div>
      <div class="empty-state" id="cartEmpty">
        <svg><use href="#i-cart"/></svg>
        <strong>سبد خرید خالی است</strong>
        <p>از ویترین یک قاب انتخاب کن؛ ارسال بالای ۵ میلیون تومان رایگان می‌شود.</p>
        <a href="shop.html" class="btn btn--ghost btn--sm" data-close-all>انتخاب عینک</a>
      </div>
    </div>
    <div class="drawer__foot">
      <div class="sum-row"><span>جمع کالاها</span><b id="cartSubtotal">۰ تومان</b></div>
      <div class="sum-row"><span>سود شما از تخفیف</span><b id="cartDiscount" class="free">۰ تومان</b></div>
      <div class="sum-row"><span>هزینه ارسال</span><b id="cartShip">—</b></div>
      <div class="sum-row sum-row--total"><span>مبلغ قابل پرداخت</span><b id="cartTotal">۰ تومان</b></div>
      <button class="btn btn--primary btn--block" id="checkoutBtn">ادامه فرآیند خرید <svg><use href="#i-arrow"/></svg></button>
    </div>
  </aside>`;

  const wishDrawer = `
  <aside class="drawer" id="wishDrawer" aria-hidden="true" aria-label="علاقه‌مندی‌ها">
    <div class="drawer__head">
      <div class="drawer__title"><svg><use href="#i-heart"/></svg> علاقه‌مندی‌ها <small id="wishDrawerCount">۰</small></div>
      <button class="icon-btn" data-close-all aria-label="بستن"><svg><use href="#i-close"/></svg></button>
    </div>
    <div class="drawer__body">
      <div id="wishItems"></div>
      <div class="empty-state" id="wishEmpty">
        <svg><use href="#i-heart"/></svg>
        <strong>لیست خالی است</strong>
        <p>محصولات موردعلاقه‌ات را با آیکون قلب ذخیره کن تا بعداً راحت پیدایشان کنی.</p>
        <a href="shop.html" class="btn btn--ghost btn--sm" data-close-all>مشاهده محصولات</a>
      </div>
    </div>
    <div class="drawer__foot">
      <button class="btn btn--primary btn--block" id="wishAddAll">افزودن همه به سبد خرید</button>
      <a href="shop.html?wish=1" class="btn btn--ghost btn--block" data-close-all>فقط علاقه‌مندی‌ها</a>
    </div>
  </aside>`;

  const mobileMenu = `
  <div class="mobile-menu" id="mobileMenu" aria-hidden="true">
    <div class="mobile-menu__head">
      <a href="index.html" class="brand">
        <span class="brand__mark"><svg><use href="#i-glasses"/></svg></span>
        <span class="brand__text"><span class="brand__name">چشمک</span><span class="brand__tag">EYEWEAR HOUSE</span></span>
      </a>
      <button class="icon-btn" data-close-all aria-label="بستن"><svg><use href="#i-close"/></svg></button>
    </div>
    <div class="mobile-menu__nav">
      <a href="shop.html">همه محصولات <svg><use href="#i-chevron"/></svg></a>
      <a href="shop.html?gender=women">زنانه <svg><use href="#i-chevron"/></svg></a>
      <a href="shop.html?gender=men">مردانه <svg><use href="#i-chevron"/></svg></a>
      <a href="shop.html?gender=kids">بچگانه <svg><use href="#i-chevron"/></svg></a>
      <a href="shop.html?sort=off">تخفیف‌های فعال <svg><use href="#i-chevron"/></svg></a>
      <a href="index.html#testimonials">نظرات مشتریان <svg><use href="#i-chevron"/></svg></a>
    </div>
    <span class="mobile-menu__label">۱۱ سبک عینک</span>
    <div class="mobile-cats" id="mobileCats"></div>
  </div>`;

  const search = `
  <div class="search-overlay" id="searchOverlay" aria-hidden="true">
    <div class="search-box">
      <div class="search-box__field">
        <svg><use href="#i-search"/></svg>
        <input type="search" id="globalSearch" placeholder="نام محصول، سبک یا برند…" aria-label="جست‌وجو">
        <button class="icon-btn" data-close-all aria-label="بستن"><svg><use href="#i-close"/></svg></button>
      </div>
      <div class="search-suggest" id="searchSuggest">
        <button class="chip" data-term="هوانوردی">هوانوردی</button>
        <button class="chip" data-term="کت‌آی">کت‌آی</button>
        <button class="chip" data-term="بچگانه">بچگانه</button>
        <button class="chip" data-term="آینه‌ای">آینه‌ای</button>
        <button class="chip" data-term="اورسایز">اورسایز</button>
      </div>
      <div class="search-results" id="searchResults"></div>
      <a href="shop.html" id="searchAll" class="btn btn--ghost btn--block">دیدن همه نتایج در فروشگاه <svg><use href="#i-arrow"/></svg></a>
    </div>
  </div>`;

  const bottomNav = `
  <nav class="mob-nav" aria-label="ناوبری موبایل">
    <a href="index.html" class="mob-nav__item"><svg><use href="#i-home"/></svg> خانه</a>
    <a href="shop.html" class="mob-nav__item"><svg><use href="#i-grid"/></svg> فروشگاه</a>
    <button class="mob-nav__item" data-open-search><svg><use href="#i-search"/></svg> جست‌وجو</button>
    <button class="mob-nav__item" data-open-wish><svg><use href="#i-heart"/></svg> علاقه
      <span class="count-pill" id="wishCountMob">۰</span>
    </button>
    <button class="mob-nav__item" data-open-cart><svg><use href="#i-cart"/></svg> سبد
      <span class="count-pill" id="cartCountMob">۰</span>
    </button>
  </nav>`;

  const footer = `
  <footer class="site-foot">
    <div class="shell">
      <div class="foot-grid">
        <div class="foot-brand">
          <a href="index.html" class="brand">
            <span class="brand__mark"><svg><use href="#i-glasses"/></svg></span>
            <span class="brand__text"><span class="brand__name">چشمک</span><span class="brand__tag">EYEWEAR HOUSE</span></span>
          </a>
          <p>خانه‌ی عینک‌های خاص. از سال ۱۳۹۳ قاب‌های اورجینال را با مشاوره تخصصی و ضمانت واقعی به دست شما می‌رسانیم.</p>
          <div class="socials">
            <a href="https://instagram.com/codelaine_dev" target="_blank" rel="noopener noreferrer" aria-label="اینستاگرام کدلاین"><svg><use href="#i-instagram"/></svg></a>
            <a href="https://t.me/TiTi_02460_bot" target="_blank" rel="noopener noreferrer" aria-label="ربات تلگرام کدلاین"><svg><use href="#i-telegram"/></svg></a>
          </div>
        </div>
        <div class="foot-col">
          <h4>فروشگاه</h4>
          <ul>
            <li><a href="shop.html">همه محصولات</a></li>
            <li><a href="shop.html?sort=off">تخفیف‌های فعال</a></li>
            <li><a href="shop.html?gender=women">زنانه</a></li>
            <li><a href="shop.html?gender=men">مردانه</a></li>
            <li><a href="shop.html?gender=kids">بچگانه</a></li>
            <li><a href="shop.html?wish=1">علاقه‌مندی‌ها</a></li>
          </ul>
        </div>
        <div class="foot-col">
          <h4>راهنما</h4>
          <ul>
            <li><a href="shop.html">راهنمای انتخاب فریم</a></li>
            <li><a href="shop.html">نحوه ارسال و تحویل</a></li>
            <li><a href="shop.html?sort=off">شرایط تخفیف</a></li>
            <li><a href="index.html#testimonials">نظرات مشتریان</a></li>
            <li><a href="index.html#faq">سوالات متداول</a></li>
          </ul>
        </div>
        <div class="foot-col foot-col--contact">
          <h4>تماس با ما</h4>
          <ul class="foot-contact">
            <li><svg><use href="#i-instagram"/></svg> <a href="https://instagram.com/codelaine_dev" target="_blank" rel="noopener noreferrer" style="color:inherit;text-decoration:none">اینستاگرام @codelaine_dev</a></li>
            <li><svg><use href="#i-telegram"/></svg> <a href="https://t.me/TiTi_02460_bot" target="_blank" rel="noopener noreferrer" style="color:inherit;text-decoration:none">ربات تلگرام @TiTi_02460_bot</a></li>
            <li><svg><use href="#i-clock"/></svg> شنبه تا پنجشنبه، ۹ تا ۲۱</li>
          </ul>
        </div>
      </div>
      <div class="foot-bottom">
        <span>© ۱۴۰۵ چشمک — تمام حقوق محفوظ است. · نمونه‌کار طراحی و توسعه: کدلاین</span>
        <div class="pay-badges">
          <span class="pay-badge">پرداخت امن</span>
          <span class="pay-badge">درگاه بانکی</span>
          <span class="pay-badge">خرید اقساطی</span>
        </div>
      </div>
    </div>
  </footer>`;

  const overlay = `
  <div class="overlay" id="overlay"></div>
  <div class="toasts" id="toasts" aria-live="polite" aria-atomic="false"></div>
  <button class="to-top" id="toTop" aria-label="بازگشت به بالا"><svg><use href="#i-top"/></svg></button>`;

  const topSlot = document.querySelector('[data-chrome="top"]');
  if (topSlot) topSlot.innerHTML = ICON_SPRITE + announce + header;

  const bottomSlot = document.querySelector('[data-chrome="bottom"]');
  if (bottomSlot)
    bottomSlot.innerHTML =
      cartDrawer + wishDrawer + mobileMenu + search + overlay + bottomNav + footer;

  const mega = document.getElementById('megaMenu');
  if (mega) {
    const all = mega.querySelector('.mega__all');
    CATEGORIES.forEach((c) => {
      const a = document.createElement('a');
      a.href = `shop.html?cat=${c.slug}`;
      a.className = 'mega__link';
      a.innerHTML = `<i></i>${c.name}`;
      mega.insertBefore(a, all);
    });
  }

  const mobileCats = document.getElementById('mobileCats');
  if (mobileCats) {
    mobileCats.innerHTML = CATEGORIES.map(
      (c) => `<a href="shop.html?cat=${c.slug}"><i></i>${c.name}</a>`
    ).join('');
  }

  const pageToHref = { home: 'index.html', shop: 'shop.html' };
  document.querySelectorAll('.mob-nav__item').forEach((a) => {
    if (a.getAttribute('href') === pageToHref[page]) a.classList.add('is-active');
  });
})();
