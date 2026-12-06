(function () {
  "use strict";

  var DATA = window.PADMIRA || { products: [], freeSend: [], categories: [] };
  var PM = window.PM;
  var PER_PAGE = 30;
  var params = new URLSearchParams(window.location.search);
  var state = { page: 1, sort: "newer", filter: null };

  var KEY_MATCHERS = {
    "بچه": /بچه|کودک|نوجوان|بوت/,
    "مردانه": /مردانه|مردونه/,
    "زنانه": /زنانه|دخترانه/,
    "اسلیپر": /اسلیپر|دمپایی/
  };

  var grid = document.getElementById("product-grid");
  var freeGrid = document.getElementById("free-grid");
  var categories = document.getElementById("categories");
  var sortSelect = document.getElementById("sort");
  var paginationTop = document.getElementById("pagination-top");
  var paginationBottom = document.getElementById("pagination-bottom");
  var listCount = document.getElementById("list-count");
  var filterChip = document.getElementById("filter-chip");
  var filterChipText = document.getElementById("filter-chip-text");
  var breadcrumb = document.getElementById("breadcrumb-current");

  function categoryByKey(key) {
    return DATA.categories.find(function (category) {
      return category.key === key;
    });
  }

  function matches(product, filter) {
    if (!filter) return true;
    if (filter.type === "off") return Boolean(product.off || product.oldPrice);

    var title = PM.normalize(product.title);
    var matcher = KEY_MATCHERS[filter.value];
    return matcher ? matcher.test(title) : title.indexOf(PM.normalize(filter.value)) !== -1;
  }

  function visibleProducts() {
    var list = DATA.products.filter(function (product) {
      return matches(product, state.filter);
    });

    if (state.sort === "topoff") {
      list.sort(function (a, b) {
        return (Number(b.off) || (b.oldPrice ? 1 : 0)) - (Number(a.off) || (a.oldPrice ? 1 : 0));
      });
    } else if (state.sort === "active") {
      list.sort(function (a, b) {
        return (b.count ? 1 : 0) - (a.count ? 1 : 0);
      });
    }

    return list;
  }

  function pageList(total, current) {
    if (total <= 7) {
      return Array.from({ length: total }, function (_, index) {
        return index + 1;
      });
    }

    var pages = [1, 2];
    var start = Math.max(3, current - 1);
    var end = Math.min(total - 2, current + 1);

    if (start > 3) pages.push("gap");
    for (var page = start; page <= end; page++) pages.push(page);
    if (end < total - 2) pages.push("gap");
    pages.push(total - 1, total);
    return pages;
  }

  function paginationMarkup(totalPages) {
    if (totalPages < 2) return "";

    var buttons = pageList(totalPages, state.page)
      .map(function (page) {
        if (page === "gap") return '<span class="page-dots">…</span>';
        var active = page === state.page;
        return (
          '<button type="button" class="page-btn' +
          (active ? " is-active" : "") +
          '" data-page="' +
          page +
          '"' +
          (active ? ' aria-current="page"' : "") +
          ">" +
          PM.fa(page) +
          "</button>"
        );
      })
      .join("");

    return (
      '<button type="button" class="page-btn" data-page="' +
      (state.page - 1) +
      '" aria-label="صفحه قبل"' +
      (state.page === 1 ? " disabled" : "") +
      ">‹</button>" +
      buttons +
      '<button type="button" class="page-btn" data-page="' +
      (state.page + 1) +
      '" aria-label="صفحه بعد"' +
      (state.page === totalPages ? " disabled" : "") +
      ">›</button>"
    );
  }

  function renderCategories() {
    categories.innerHTML = DATA.categories
      .map(function (category) {
        var href = "category.html?c=" + encodeURIComponent(category.key);
        return (
          '<div class="cat-item">' +
          '<a class="cat-tile" href="' +
          href +
          '"><img src="assets/img/' +
          encodeURIComponent(category.img) +
          '" alt="' +
          PM.esc(category.name) +
          '" loading="lazy"></a>' +
          '<h2><a href="' +
          href +
          '">' +
          PM.esc(category.name) +
          "</a></h2>" +
          "</div>"
        );
      })
      .join("");
  }

  function heading() {
    var title = "کفش و صندل";
    if (state.filter) title = state.filter.label;
    breadcrumb.textContent = title;
    document.title = title + " | فروشگاه اینترنتی کدلاین";
  }

  function render(scroll) {
    var products = visibleProducts();
    var totalPages = Math.max(1, Math.ceil(products.length / PER_PAGE));
    if (state.page > totalPages) state.page = totalPages;

    var start = (state.page - 1) * PER_PAGE;
    var current = products.slice(start, start + PER_PAGE);

    grid.innerHTML = current.length
      ? current
          .map(function (product, index) {
            return PM.card(product, { lazy: index > 5 });
          })
          .join("")
      : '<div class="empty-state"><p>محصولی با این مشخصات پیدا نشد.</p>' +
        '<a class="btn-primary btn-small" href="index.html">حذف فیلترها</a></div>';

    var pagination = paginationMarkup(totalPages);
    paginationTop.innerHTML = pagination;
    paginationBottom.innerHTML = pagination;

    listCount.textContent = products.length
      ? "نمایش " +
        PM.fa(start + 1) +
        " تا " +
        PM.fa(Math.min(start + PER_PAGE, products.length)) +
        " از " +
        PM.fa(products.length) +
        " کالا"
      : "کالایی برای نمایش وجود ندارد.";

    filterChip.hidden = !state.filter;
    if (state.filter) filterChipText.textContent = state.filter.label;

    heading();

    if (scroll) {
      var top = grid.getBoundingClientRect().top + window.pageYOffset - 20;
      window.scrollTo({ top: top, behavior: "smooth" });
    }
  }

  function renderFree() {
    freeGrid.innerHTML = DATA.freeSend
      .slice(0, 4)
      .map(function (product) {
        return PM.card(product, { tall: true, lazy: true });
      })
      .join("");
  }

  function goToPage(event) {
    var button = event.target.closest(".page-btn");
    if (!button || button.disabled) return;
    var page = Number(button.getAttribute("data-page"));
    if (!page || page === state.page) return;
    state.page = page;
    render(true);
  }

  paginationTop.addEventListener("click", goToPage);
  paginationBottom.addEventListener("click", goToPage);

  sortSelect.addEventListener("change", function () {
    state.sort = sortSelect.value;
    state.page = 1;
    render(false);
  });

  if (params.get("c")) {
    var category = categoryByKey(params.get("c"));
    state.filter = {
      type: "key",
      value: params.get("c"),
      label: category ? category.name : params.get("c")
    };
  } else if (params.get("off")) {
    state.filter = { type: "off", label: "پرتخفیف‌ترین‌ها" };
  }

  renderCategories();
  renderFree();
  render(false);
})();
