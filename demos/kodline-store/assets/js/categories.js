(function () {
  "use strict";

  var PM = window.PM;
  var DATA = window.PADMIRA || { categories: [], products: [], freeSend: [] };
  var products = DATA.products.concat(DATA.freeSend);
  var grid = document.getElementById("cat-page-grid");

  var MATCHERS = {
    "بچه": /بچه|کودک|نوجوان|بوت/,
    "مردانه": /مردانه|مردونه/,
    "زنانه": /زنانه|دخترانه/,
    "اسلیپر": /اسلیپر|دمپایی/
  };

  function countFor(key) {
    return products.filter(function (product) {
      var matcher = MATCHERS[key];
      return matcher ? matcher.test(product.title) : product.title.indexOf(key) !== -1;
    }).length;
  }

  function tile(category) {
    var href = "category.html?c=" + encodeURIComponent(category.key);
    var count = countFor(category.key);

    return (
      '<div class="cat-item">' +
      '<a class="cat-tile" href="' +
      href +
      '"><img src="assets/img/' +
      encodeURIComponent(category.img) +
      '" alt="' +
      PM.esc(category.name) +
      '"></a>' +
      '<h2><a href="' +
      href +
      '">' +
      PM.esc(category.name) +
      "</a></h2>" +
      '<span class="cat-count">' +
      (count ? PM.fa(count) + " کالا" : "مشاهده کالاها") +
      "</span>" +
      "</div>"
    );
  }

  grid.innerHTML = DATA.categories.map(tile).join("");
})();
