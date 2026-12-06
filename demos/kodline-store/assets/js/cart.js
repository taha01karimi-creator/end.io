(function () {
  "use strict";

  var PM = window.PM;
  var list = document.getElementById("cart-page-list");
  var summary = document.getElementById("cart-summary");
  var items = PM.getCart();

  function total() {
    return items.reduce(function (sum, item) {
      return sum + PM.priceValue(item.price) * item.qty;
    }, 0);
  }

  function emptyView() {
    list.innerHTML =
      '<div class="cart-empty cart-empty--page">' +
      '<svg class="cart-empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 8h15l-1.2 10.2a2 2 0 0 1-2 1.8H7.7a2 2 0 0 1-2-1.8Z"/><path d="M9 8V6.2a3 3 0 0 1 6 0V8"/></svg>' +
      "<p>هنوز محصولی به سبد خریدت اضافه نکردی !</p>" +
      '<a class="btn-primary btn-small" href="index.html">شروع خرید</a>' +
      "</div>";

    summary.innerHTML =
      '<div class="summary-row"><span>تعداد کالا</span><strong>۰</strong></div>' +
      '<div class="summary-row summary-total"><span>جمع کل</span><strong>۰ تومان</strong></div>' +
      '<p class="summary-note">برای ادامه، ابتدا محصولی به سبد اضافه کنید.</p>';
  }

  function itemView(item, index) {
    return (
      '<article class="cart-row">' +
      '<a class="cart-row-media" href="' +
      PM.productUrl(item.title) +
      '"><img src="assets/products/' +
      encodeURIComponent(item.img) +
      '" alt="' +
      PM.esc(item.title) +
      '"></a>' +
      '<div class="cart-row-info">' +
      '<h2 class="cart-row-title"><a href="' +
      PM.productUrl(item.title) +
      '">' +
      PM.esc(item.title) +
      "</a></h2>" +
      '<p class="cart-row-price">' +
      PM.esc(item.price) +
      "</p>" +
      '<div class="qty">' +
      '<button type="button" data-action="decrease" data-index="' +
      index +
      '" aria-label="کاهش">−</button>' +
      "<span>" +
      PM.fa(item.qty) +
      "</span>" +
      '<button type="button" data-action="increase" data-index="' +
      index +
      '" aria-label="افزایش">+</button>' +
      "</div>" +
      "</div>" +
      '<button type="button" class="cart-remove" data-action="remove" data-index="' +
      index +
      '" aria-label="حذف محصول">حذف ✕</button>' +
      "</article>"
    );
  }

  function render() {
    if (!items.length) {
      emptyView();
      PM.saveCart(items);
      PM.syncCartBadge();
      return;
    }

    list.innerHTML = items.map(itemView).join("");
    summary.innerHTML =
      '<div class="summary-row"><span>تعداد کالا</span><strong>' +
      PM.fa(PM.cartCount()) +
      "</strong></div>" +
      '<div class="summary-row"><span>هزینه ارسال</span><strong>محاسبه در مرحله بعد</strong></div>' +
      '<div class="summary-row summary-total"><span>جمع کل</span><strong>' +
      PM.money(total()) +
      "</strong></div>" +
      '<a class="btn-primary summary-cta" href="page.html?slug=checkout">ادامه فرآیند خرید</a>' +
      '<a class="summary-link" href="index.html">افزودن محصول دیگر</a>';

    PM.saveCart(items);
    PM.syncCartBadge();
  }

  list.addEventListener("click", function (event) {
    var button = event.target.closest("[data-action]");
    if (!button) return;

    var index = Number(button.getAttribute("data-index"));
    var action = button.getAttribute("data-action");

    if (action === "remove") items.splice(index, 1);
    if (action === "increase") items[index].qty += 1;
    if (action === "decrease") {
      items[index].qty -= 1;
      if (items[index].qty < 1) items.splice(index, 1);
    }

    render();
  });

  render();
})();
