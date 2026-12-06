(function () {
  "use strict";

  var PM = window.PM;
  var DATA = window.PADMIRA || { products: [], freeSend: [], categories: [] };
  var all = DATA.products.concat(DATA.freeSend);
  var key = new URLSearchParams(window.location.search).get("c") || "";
  var sortSelect = document.getElementById("cat-sort");
  var grid = document.getElementById("cat-grid");

  var MATCHERS = {
    "زنانه": /زنانه|دخترانه/,
    "مردانه": /مردانه|مردونه/,
    "بچه": /بچه|کودک|نوجوان/,
    "اسلیپر": /اسلیپر|دمپایی/,
    "صندل": /صندل/,
    "کفش": /کفش|کتونی|ونس|اسنیکر/
  };

  var LABELS = {
    "زنانه": "کفش زنانه",
    "مردانه": "کفش و صندل مردانه",
    "بچه": "کفش و صندل بچه‌گانه",
    "اسلیپر": "اسلیپر و دمپایی",
    "صندل": "صندل",
    "کفش": "کفش و کتونی"
  };

  var LEADS = {
    "زنانه": "کفش، کتونی و صندل‌های زنانه فروشگاه کدلاین.",
    "مردانه": "کفش، صندل، اسلیپر و کراکس‌های مردانه با قیمت روز.",
    "بچه": "کفش، بوت، پاپوش و کراکس بچگانه برای کودک و نوجوان.",
    "اسلیپر": "اسلیپر و دمپایی راحت برای خانه و بیرون.",
    "صندل": "صندل‌های زنانه و مردانه با مدل‌های دابل بند، هرمس و پلنگی.",
    "کفش": "کفش اسپرت، کتونی و ونس؛ از آدیداس و نیوبالانس تا پولو و وجا."
  };

  function label() {
    return LABELS[key] || "دسته‌بندی";
  }

  function sameCategory(product) {
    var matcher = MATCHERS[key];
    if (!matcher) return false;
    return matcher.test(PM.normalize(product.title));
  }

  function sorted(items) {
    var mode = sortSelect.value;
    var list = items.slice();

    if (mode === "cheap" || mode === "expensive") {
      list.sort(function (a, b) {
        var diff = PM.priceValue(a.price) - PM.priceValue(b.price);
        return mode === "cheap" ? diff : -diff;
      });
    }

    return list;
  }

  function chips() {
    var keys = Object.keys(LABELS);
    return keys
      .map(function (item) {
        var active = item === key;
        return (
          '<a class="chip' +
          (active ? " is-current" : "") +
          '" href="category.html?c=' +
          encodeURIComponent(item) +
          '"' +
          (active ? ' aria-current="page"' : "") +
          ">" +
          PM.esc(LABELS[item]) +
          "</a>"
        );
      })
      .join("");
  }

  function empty() {
    return (
      '<div class="empty-state"><p>محصولی در این دسته پیدا نشد.</p>' +
      '<a class="btn-primary btn-small" href="index.html">مشاهده همه محصولات</a></div>'
    );
  }

  function render() {
    var found = all.filter(sameCategory);
    var list = sorted(found);
    var title = label();

    document.title = title + " | فروشگاه اینترنتی کدلاین";
    document.getElementById("cat-crumb").textContent = title;
    document.getElementById("cat-title").textContent = title;
    document.getElementById("cat-lead").textContent = LEADS[key] || "محصولات این دسته‌بندی فروشگاه کدلاین.";
    document.getElementById("cat-chips").innerHTML = chips();
    document.getElementById("cat-count").textContent = found.length
      ? "نمایش " + PM.fa(list.length) + " کالا"
      : "کالایی در این دسته نیست.";

    grid.innerHTML = list.length
      ? list
          .map(function (product, index) {
            return PM.card(product, { lazy: index > 5 });
          })
          .join("")
      : empty();
  }

  sortSelect.addEventListener("change", render);
  render();
})();
