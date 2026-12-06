(function () {
  "use strict";

  var PM = window.PM;
  var DATA = window.PADMIRA || { products: [], freeSend: [] };
  var all = DATA.products.concat(DATA.freeSend);
  var query = (new URLSearchParams(window.location.search).get("q") || "").trim();
  var input = document.getElementById("page-search-input");
  var summary = document.getElementById("search-summary");
  var grid = document.getElementById("search-grid");

  function matches(product, words) {
    var title = PM.normalize(product.title);
    return words.every(function (word) {
      return title.indexOf(word) !== -1;
    });
  }

  function empty(message, action) {
    return (
      '<div class="empty-state"><p>' +
      message +
      "</p>" +
      '<a class="btn-primary btn-small" href="' +
      action.href +
      '">' +
      action.label +
      "</a></div>"
    );
  }

  function render() {
    if (!query) {
      summary.textContent = "برای دیدن محصولات، عبارتی را جستجو کنید.";
      grid.innerHTML = empty("عبارتی وارد نشده است.", { href: "index.html", label: "بازگشت به ویترین" });
      return;
    }

    input.value = query;
    var words = PM.normalize(query).split(" ").filter(Boolean);
    var found = all.filter(function (product) {
      return matches(product, words);
    });

    document.title = "جستجو: " + query + " | فروشگاه اینترنتی کدلاین";
    summary.textContent = found.length
      ? PM.fa(found.length) + " کالا برای «" + query + "» پیدا شد"
      : "نتیجه‌ای برای «" + query + "» پیدا نشد";

    grid.innerHTML = found.length
      ? found
          .map(function (product) {
            return PM.card(product, { tall: Boolean(product.freeShip), lazy: true });
          })
          .join("")
      : empty("محصولی با این مشخصات پیدا نشد.", { href: "index.html", label: "مشاهده همه محصولات" });
  }

  render();
})();
