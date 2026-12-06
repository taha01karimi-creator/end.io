(function () {
  "use strict";

  var CART_KEY = "padmira_cart";
  var USER_KEY = "padmira_user";
  var FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹";

  function fa(value) {
    return String(value).replace(/[0-9]/g, function (digit) {
      return FA_DIGITS[Number(digit)];
    });
  }

  function esc(value) {
    return String(value).replace(/[&<>"]/g, function (char) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[char];
    });
  }

  function toEnglishDigits(value) {
    return String(value)
      .replace(/[۰-۹]/g, function (digit) {
        return String(FA_DIGITS.indexOf(digit));
      })
      .replace(/[٠-٩]/g, function (digit) {
        return String("٠١٢٣٤٥٦٧٨٩".indexOf(digit));
      });
  }

  function normalize(value) {
    return toEnglishDigits(value)
      .replace(/[يى]/g, "ی")
      .replace(/ك/g, "ک")
      .replace(/‌/g, " ")
      .replace(/\s+/g, " ")
      .trim()
      .toLowerCase();
  }

  function priceValue(price) {
    return Number(normalize(price).replace(/\D/g, "")) || 0;
  }

  function money(value) {
    return fa(String(value).replace(/\B(?=(\d{3})+(?!\d))/g, ",")) + " تومان";
  }

  function productUrl(title) {
    return "product.html?p=" + encodeURIComponent(title);
  }

  function getCart() {
    var saved;
    try {
      saved = JSON.parse(localStorage.getItem(CART_KEY) || "[]");
    } catch (error) {
      return [];
    }

    if (!Array.isArray(saved)) return [];

    return saved
      .filter(function (item) {
        return item && item.title && item.price;
      })
      .map(function (item) {
        return {
          title: item.title,
          img: item.img || "",
          price: item.price,
          qty: Number(item.qty) > 0 ? Math.floor(Number(item.qty)) : 1,
        };
      });
  }

  function saveCart(items) {
    try {
      localStorage.setItem(CART_KEY, JSON.stringify(items));
    } catch (error) {
      return;
    }
  }

  function cartCount() {
    return getCart().reduce(function (sum, item) {
      return sum + item.qty;
    }, 0);
  }

  function syncCartBadge() {
    var count = cartCount();
    document.querySelectorAll("[data-cart-count]").forEach(function (badge) {
      badge.textContent = fa(count);
      badge.hidden = count === 0;
    });
  }

  function badges(product) {
    var items = [];
    if (product.off) items.push('<span class="badge-off">' + fa(product.off) + " %</span>");
    if (product.recharge) items.push('<span class="badge-recharge">شارژ شده</span>');
    if (product.count) {
      items.push('<span class="badge-count">فقط ' + fa(product.count) + " عدد باقی مانده</span>");
    }
    if (product.freeShip) {
      items.push(
        '<span class="badge-ship"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 6.5h9v10h-9z"/><path d="M11.5 10h4l3 3v3.5h-3"/><circle cx="6.5" cy="17.5" r="1.8"/><circle cx="16" cy="17.5" r="1.8"/></svg>ارسال رایگان</span>'
      );
    }
    return items.join("");
  }

  function thumbs(product) {
    var minis = (product.minis || []).slice(0, 4);
    var images = minis
      .map(function (image) {
        return '<img class="thumb" src="assets/products/' + encodeURIComponent(image) + '" alt="" loading="lazy">';
      })
      .join("");
    var rest = Number(product.colorsMore || 0) - minis.length;
    if (rest > 0) images += '<span class="thumb-plus">+' + fa(rest) + "</span>";
    return '<div class="thumbs">' + images + "</div>";
  }

  function card(product, options) {
    var settings = options || {};
    var price =
      (product.oldPrice ? '<del class="old-price">' + esc(product.oldPrice) + "</del>" : "") +
      '<span class="price">' + esc(product.price) + "</span>";

    return (
      '<a class="product-card' +
      (settings.tall ? " product-card--tall" : "") +
      '" href="' +
      productUrl(product.title) +
      '">' +
      '<div class="product-media">' +
      badges(product) +
      '<img src="assets/products/' +
      encodeURIComponent(product.img) +
      '" alt="' +
      esc(product.title) +
      '"' +
      (settings.lazy ? ' loading="lazy"' : "") +
      ">" +
      "</div>" +
      '<div class="product-body">' +
      thumbs(product) +
      '<h3 class="product-title">' +
      esc(product.title) +
      "</h3>" +
      '<div class="product-price">' +
      price +
      "</div>" +
      "</div>" +
      "</a>"
    );
  }

  var HEADER =
    '<div class="yalda-strip">' +
    '<a href="page.html?slug=yalda" aria-label="مشاهده کالکشن یلدا">' +
    '<img src="assets/img/orginal_1796197169.gif" alt="مشاهده کالکشن یلدا">' +
    "</a>" +
    "</div>" +
    '<div class="digipay-bar">' +
    '<a class="digipay-inner" href="page.html?slug=digipay">' +
    '<span class="dp-logo" aria-hidden="true">' +
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="2.5" y="5" width="19" height="14" rx="2.5"/><path d="M2.5 10h19"/><path d="M6.5 15h4"/></svg>' +
    "</span>" +
    '<span class="dp-text">خرید با حساب دیجی‌کالات:</span>' +
    '<span class="dp-pill">۴ قسط با دیجی‌پی</span>' +
    "</a>" +
    "</div>" +
    '<header class="site-header">' +
    '<div class="container">' +
    '<div class="header-row">' +
    '<a class="logo" href="index.html" aria-label="کدلاین">' +
    '<svg class="logo-mark" viewBox="0 0 40 40" aria-hidden="true"><path d="M4 16h12a3 3 0 0 1 3 3v2a6 6 0 0 1-6 6H9a5 5 0 0 1-5-5zM36 16H24a3 3 0 0 0-3 3v2a6 6 0 0 0 6 6h4a5 5 0 0 0 5-5zM19 19h2M4 16l2-5M36 16l-2-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" /></svg>' +
    "</a>" +
    '<form class="header-search" role="search" action="search.html" method="get">' +
    '<input type="search" name="q" placeholder="جستجوی محصول ..." aria-label="جستجوی محصول">' +
    '<button type="submit" aria-label="جستجو">' +
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.6-3.6"/></svg>' +
    "</button>" +
    "</form>" +
    '<div class="header-actions">' +
    '<a class="icon-btn only-mobile" href="search.html" aria-label="جستجو">' +
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><circle cx="11" cy="11" r="6.7"/><path d="M20 20l-4.1-4.1"/></svg>' +
    "</a>" +
    '<a class="icon-btn" href="page.html?slug=contact" aria-label="تماس با پشتیبانی">' +
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M6.6 3.5h-2A1.6 1.6 0 0 0 3 5.2C3 13.4 9.6 20 17.8 20a1.6 1.6 0 0 0 1.7-1.6v-2a1.4 1.4 0 0 0-1.1-1.4l-2.7-.6a1.4 1.4 0 0 0-1.4.5l-.9 1.2a12.4 12.4 0 0 1-5.5-5.5l1.2-.9a1.4 1.4 0 0 0 .5-1.4l-.6-2.7a1.4 1.4 0 0 0-1.4-1.1Z"/></svg>' +
    "</a>" +
    '<a class="icon-btn cart-btn" href="cart.html" aria-label="سبد خرید">' +
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 8h15l-1.2 10.2a2 2 0 0 1-2 1.8H7.7a2 2 0 0 1-2-1.8Z"/><path d="M9 8V6.2a3 3 0 0 1 6 0V8"/></svg>' +
    '<span class="cart-count" data-cart-count hidden>۰</span>' +
    "</a>" +
    '<a class="login-link" href="login.html">ورود / عضویت</a>' +
    "</div>" +
    "</div>" +
    '<nav class="main-nav" aria-label="دسته‌بندی‌ها">' +
    '<a href="index.html" class="nav-home">' +
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"><path d="M3.5 10.5 12 3.5l8.5 7"/><path d="M5.5 9.5V20h13V9.5"/></svg>' +
    "خانه" +
    "</a>" +
    '<a href="categories.html">دسته‌بندی‌ها</a>' +
    '<a href="index.html">کفش و صندل</a>' +
    '<a href="category.html?c=%D8%B2%D9%86%D8%A7%D9%86%D9%87">زنانه</a>' +
    '<a href="category.html?c=%D9%85%D8%B1%D8%AF%D8%A7%D9%86%D9%87">مردانه</a>' +
    '<a href="category.html?c=%D8%A8%DA%86%D9%87">بچگانه</a>' +
    '<a href="page.html?slug=home-kitchen">خانه و آشپزخانه</a>' +
    '<a href="page.html?slug=health-care">بهداشتی و مراقبتی</a>' +
    '<a href="index.html?off=1" class="nav-special">تخفیفای امروز</a>' +
    '<a href="page.html?slug=free-send" class="nav-special">ارسالتو رایگان کن</a>' +
    "</nav>" +
    "</div>" +
    "</header>";

  var FOOTER =
    '<footer class="site-footer">' +
    '<div class="container footer-grid">' +
    '<div class="footer-col">' +
    "<h3>لینک های کاربردی</h3>" +
    "<ul>" +
    '<li><a href="page.html?slug=free-send">ارسال رایگان کدلاین</a></li>' +
    '<li><a href="page.html?slug=brand-owner">پرستو شهیدی مالک برند کدلاین</a></li>' +
    '<li><a href="page.html?slug=news">اخبار کدلاین</a></li>' +
    '<li><a href="page.html?slug=blog">کدلاین مگ</a></li>' +
    '<li><a href="login.html">ورود/ثبت نام</a></li>' +
    "</ul>" +
    "</div>" +
    '<div class="footer-col">' +
    "<h3>راهنمای مشتریان</h3>" +
    "<ul>" +
    '<li><a href="page.html?slug=discount-club">تخفیف همراهی کدلاین</a></li>' +
    '<li><a href="page.html?slug=digikala">خرید از کدلاین با دیجی کالا</a></li>' +
    '<li><a href="page.html?slug=contact">ارتباط با ما</a></li>' +
    '<li><a href="page.html?slug=reserve">امکان رزرو سفارش تا ۷۲ ساعت</a></li>' +
    '<li><a href="page.html?slug=returns">مرجوعی بی دردسر</a></li>' +
    '<li><a href="page.html?slug=rules">قوانین ساده ما</a></li>' +
    "</ul>" +
    "</div>" +
    '<div class="footer-col">' +
    "<h3>تماس با ما</h3>" +
    '<p>پیامک ربات تلگرام: <a href="https://t.me/TiTi_02460_bot">@TiTi_02460_bot</a></p>' +
    '<p>نمونه‌کارها: titi.ir · پشتیبانی مستقیم</p>' +
    '<p><a href="page.html?slug=about">درباره کدلاین</a> · <a href="page.html?slug=privacy">حریم خصوصی</a></p>' +
    "</div>" +
    "</div>" +
    '<div class="footer-bottom">' +
    '<div class="container">© تمامی حقوق متعلق به کدلاین است.</div>' +
    "</div>" +
    "</footer>";

  var BOTTOM_NAV =
    '<nav class="bottom-nav" aria-label="منوی پایین">' +
    '<a href="index.html" class="bn-item" data-nav-page="index">' +
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><path d="M3.5 10.5 12 3.5l8.5 7"/><path d="M5.5 9.5V20h13V9.5"/></svg>' +
    "<span>خانه</span>" +
    "</a>" +
    '<a href="categories.html" class="bn-item" data-nav-page="categories">' +
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><rect x="3.5" y="3.5" width="7" height="7" rx="1.6"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.6"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.6"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.6"/></svg>' +
    "<span>دسته بندی</span>" +
    "</a>" +
    '<a href="cart.html" class="bn-item" data-nav-page="cart">' +
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><path d="M3.5 8h17l-1.3 11.2a2 2 0 0 1-2 1.8H6.8a2 2 0 0 1-2-1.8Z"/><path d="M8.5 8V6a3.5 3.5 0 0 1 7 0v2"/></svg>' +
    "<span>سبد خرید</span>" +
    "</a>" +
    '<a href="login.html" class="bn-item" data-nav-page="login">' +
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><circle cx="12" cy="8" r="3.6"/><path d="M4.8 20.5a7.2 7.2 0 0 1 14.4 0"/></svg>' +
    "<span>ورود / عضویت</span>" +
    "</a>" +
    '<a href="page.html?slug=webapp" class="bn-item" data-nav-page="webapp">' +
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><path d="M4 9.5 12 4l8 5.5V20H4Z"/><path d="M4 13h16"/></svg>' +
    "<span>وب اپ</span>" +
    "</a>" +
    "</nav>";

  function renderShell() {
    var header = document.getElementById("site-header");
    var footer = document.getElementById("site-footer");
    var bottomNav = document.getElementById("site-bottomnav");
    var page = document.body.getAttribute("data-page") || "";

    if (header) header.outerHTML = HEADER;
    if (footer) footer.innerHTML = FOOTER;
    if (bottomNav) bottomNav.outerHTML = BOTTOM_NAV;

    var current = document.querySelector('[data-nav-page="' + page + '"]');
    if (current) current.classList.add("is-active");

    if (page === "index") {
      var home = document.querySelector(".main-nav .nav-home");
      if (home) home.classList.add("is-active");
    }

    var user = null;
    try {
      user = localStorage.getItem(USER_KEY);
    } catch (error) {
      user = null;
    }
    var loginLink = document.querySelector(".login-link");
    if (user && loginLink) loginLink.textContent = "پروفایل";

    syncCartBadge();
  }

  var warmed = {};

  function pageTarget(link) {
    if (!link || link.target === "_blank" || link.hasAttribute("download")) return null;

    var href = link.getAttribute("href") || "";
    if (!href || href.charAt(0) === "#" || /^(mailto:|tel:|javascript:)/.test(href)) return null;

    var url = new URL(href, window.location.href);
    if (url.origin !== window.location.origin) return null;
    if (/\.(png|jpe?g|webp|gif|svg|woff2?|pdf)$/i.test(url.pathname)) return null;
    return url.href;
  }

  function warm(url) {
    if (!url || warmed[url]) return;
    warmed[url] = true;

    var link = document.createElement("link");
    link.rel = "prefetch";
    link.as = "document";
    link.href = url;
    document.head.appendChild(link);
  }

  ["pointerover", "pointerdown", "touchstart", "focusin"].forEach(function (type) {
    document.addEventListener(
      type,
      function (event) {
        var link = event.target.closest ? event.target.closest("a[href]") : null;
        warm(pageTarget(link));
      },
      { passive: true, capture: true }
    );
  });

  window.PM = {
    fa: fa,
    esc: esc,
    normalize: normalize,
    toEnglishDigits: toEnglishDigits,
    priceValue: priceValue,
    money: money,
    productUrl: productUrl,
    getCart: getCart,
    saveCart: saveCart,
    cartCount: cartCount,
    syncCartBadge: syncCartBadge,
    card: card,
    renderShell: renderShell,
  };

  renderShell();
})();
