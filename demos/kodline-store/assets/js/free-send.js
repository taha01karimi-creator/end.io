(function () {
  "use strict";

  var PM = window.PM;
  var DATA = window.PADMIRA || { freeSend: [] };
  var items = DATA.freeSend || [];

  document.getElementById("free-summary").textContent = items.length
    ? PM.fa(items.length) + " کالا با ارسال رایگان"
    : "محصولی در این مجموعه موجود نیست.";

  document.getElementById("free-page-grid").innerHTML = items
    .map(function (product) {
      return PM.card(product, { tall: true, lazy: true });
    })
    .join("");
})();
