(function () {
  "use strict";

  var PM = window.PM;
  var DATA = window.PADMIRA || { products: [], freeSend: [] };
  var all = DATA.products.concat(DATA.freeSend);
  var title = new URLSearchParams(window.location.search).get("p");
  var product = all.find(function (item) {
    return item.title === title;
  });

  var root = document.getElementById("pdp-root");
  var relatedGrid = document.getElementById("related-grid");
  var breadcrumb = document.getElementById("crumb-product");
  var quantity = 1;

  function pillList(item) {
    var pills = [];
    if (item.freeShip) pills.push('<span class="pdp-pill pdp-pill--ship">ارسال رایگان</span>');
    if (item.recharge) pills.push('<span class="pdp-pill pdp-pill--green">شارژ شده</span>');
    if (item.count) {
      pills.push('<span class="pdp-pill pdp-pill--red">فقط ' + PM.fa(item.count) + " عدد باقی مانده</span>");
    }
    if (item.off) pills.push('<span class="pdp-pill pdp-pill--red">' + PM.fa(item.off) + "٪ تخفیف</span>");
    return pills.join("");
  }

  function galleryMarkup(item) {
    return [item.img].concat(item.minis || [])
      .map(function (image, index) {
        return (
          '<button type="button" class="pdp-thumb' +
          (index === 0 ? " is-active" : "") +
          '" data-image="' +
          encodeURIComponent(image) +
          '"><img src="assets/products/' +
          encodeURIComponent(image) +
          '" alt=""></button>'
        );
      })
      .join("");
  }

  function metaMarkup(item) {
    var code = item.title.match(/کد\s*([0-9۰-۹]{3,})/);
    var rows = [
      ["کد کالا", PM.fa(code ? code[1] : "—")],
      ["دسته", item.freeShip ? "پوشاک / شلوار جین" : "کفش و صندل"],
      ["وضعیت", item.count ? "موجود (محدود)" : "موجود در انبار"],
      ["ارسال", item.freeShip ? "ارسال رایگان" : "ارسال به سراسر کشور"]
    ];

    return (
      '<ul class="pdp-meta">' +
      rows
        .map(function (row) {
          return "<li><span>" + row[0] + "</span><strong>" + row[1] + "</strong></li>";
        })
        .join("") +
      "</ul>"
    );
  }

  function render() {
    if (!product) {
      root.innerHTML =
        '<div class="empty-state pdp-missing"><p>این محصول در ویترین فروشگاه پیدا نشد.</p>' +
        '<a class="btn-primary btn-small" href="index.html">بازگشت به ویترین</a></div>';
      relatedGrid.parentElement.hidden = true;
      return;
    }

    document.title = product.title + " | فروشگاه اینترنتی کدلاین";
    breadcrumb.textContent = product.title;

    root.innerHTML =
      '<div class="pdp">' +
      '<div class="pdp-media">' +
      (product.count
        ? '<span class="badge-count pdp-count">فقط ' + PM.fa(product.count) + " عدد باقی مانده</span>"
        : "") +
      '<img id="pdp-image" src="assets/products/' +
      encodeURIComponent(product.img) +
      '" alt="' +
      PM.esc(product.title) +
      '">' +
      '<div class="pdp-thumbs">' +
      galleryMarkup(product) +
      "</div>" +
      "</div>" +
      '<div class="pdp-info">' +
      '<div class="pdp-badges">' +
      pillList(product) +
      "</div>" +
      '<h1 class="pdp-title">' +
      PM.esc(product.title) +
      "</h1>" +
      '<div class="pdp-price">' +
      (product.oldPrice ? '<del class="old-price">' + PM.esc(product.oldPrice) + "</del>" : "") +
      '<span class="price">' +
      PM.esc(product.price) +
      "</span>" +
      "</div>" +
      metaMarkup(product) +
      '<div class="pdp-buy">' +
      '<div class="pdp-qty"><span>تعداد</span><div class="qty">' +
      '<button type="button" data-step="-1" aria-label="کاهش">−</button>' +
      '<span id="pdp-quantity">۱</span>' +
      '<button type="button" data-step="1" aria-label="افزایش">+</button>' +
      "</div></div>" +
      '<button type="button" class="btn-primary pdp-add" id="pdp-add">افزودن به سبد خرید</button>' +
      "</div>" +
      '<p class="pdp-note">' +
      PM.esc(product.title) +
      " از دسته کفش و صندل فروشگاه اینترنتی کدلاین؛ قیمت و تصاویر از صفحه دسته‌بندی همین فروشگاه گرفته شده است." +
      "</p>" +
      '<a class="pdp-back" href="index.html">‹ بازگشت به ویترین محصولات</a>' +
      "</div>" +
      "</div>";

    renderRelated();
  }

  function renderRelated() {
    var others = all.filter(function (item) {
      return item.title !== product.title;
    });
    var similar = others.filter(function (item) {
      return product.freeShip ? item.freeShip : !item.freeShip;
    });
    var list = (similar.length >= 4 ? similar : others).slice(0, 4);

    relatedGrid.innerHTML = list
      .map(function (item) {
        return PM.card(item, { tall: product.freeShip, lazy: true });
      })
      .join("");
  }

  function addToCart(item, amount) {
    var cart = PM.getCart();
    var existing = cart.find(function (row) {
      return row.title === item.title;
    });

    if (existing) existing.qty += amount;
    else cart.push({ title: item.title, img: item.img, price: item.price, qty: amount });

    PM.saveCart(cart);
    PM.syncCartBadge();
    window.location.href = "cart.html";
  }

  root.addEventListener("click", function (event) {
    var thumb = event.target.closest("[data-image]");
    if (thumb) {
      document.getElementById("pdp-image").src = "assets/products/" + thumb.getAttribute("data-image");
      root.querySelectorAll(".pdp-thumb").forEach(function (element) {
        element.classList.toggle("is-active", element === thumb);
      });
      return;
    }

    var step = event.target.closest("[data-step]");
    if (step) {
      quantity = Math.min(10, Math.max(1, quantity + Number(step.getAttribute("data-step"))));
      document.getElementById("pdp-quantity").textContent = PM.fa(quantity);
      return;
    }

    if (event.target.id === "pdp-add") addToCart(product, quantity);
  });

  render();
})();
