(() => {
  const ALL_INFO = { label: "همهٔ استایل‌ها", image: "images/hero/fall.jpg" };

  let gender = GENDERS[getParam("gender")] ? getParam("gender") : "all";
  const query = (getParam("q") || "").trim();
  const type = TYPE_LABELS[getParam("type")] ? getParam("type") : "";
  const pick = Number(getParam("pick")) || 0;

  const info = GENDERS[gender] || ALL_INFO;
  const flatMode = Boolean(query || type);

  const pageTitle = () => {
    if (query) return query;
    if (type) return TYPE_LABELS[type];
    return gender === "all" ? "همهٔ محصولات" : `استایل ${info.label}`;
  };

  document.title = `${pageTitle()} | کدلاین`;

  const SORTERS = {
    default: null,
    cheapest: (a, b) => finalPrice(a) - finalPrice(b),
    expensive: (a, b) => finalPrice(b) - finalPrice(a),
    discount: (a, b) => b.discount - a.discount,
  };

  const filters = { sort: "default", onlyDiscount: false };
  const app = $("#app");
  const TAB_HREF = (key) =>
    key === "all" ? "index.html" : `category.html?gender=${key}`;

  const inGender = (p) => gender === "all" || p.gender === gender;

  // آدرس این صفحه با حفظ فیلترهای فعلی (جنسیت، بخش و محصول پوستر)
  function hrefOf({ gender: g = gender } = {}) {
    const params = new URLSearchParams();
    if (g && g !== "all") params.set("gender", g);
    if (type) params.set("type", type);
    if (query) params.set("q", query);
    // محصول پوستر فقط برای همان استایل معنی داره
    if (pick && g === gender) params.set("pick", pick);
    const qs = params.toString();
    return qs ? `category.html?${qs}` : "category.html";
  }

  const sectionTitle = () => {
    if (query) return `نتایج «${query}»`;
    if (type) return gender === "all" ? TYPE_LABELS[type] : `${TYPE_LABELS[type]} ${info.label}`;
    return gender === "all" ? "همهٔ محصولات" : `استایل ${info.label}`;
  };

  function baseList() {
    let list = query ? searchProducts(query) : PRODUCTS.slice();
    list = list.filter(inGender);
    if (type) list = list.filter((p) => p.type === type);
    return list;
  }

  function sorted(list) {
    let out = filters.onlyDiscount ? list.filter((p) => p.discount > 0) : list.slice();
    if (filters.sort === "default" && pick) {
      out.sort((a, b) => (a.id === pick ? -1 : b.id === pick ? 1 : 0));
    }
    if (SORTERS[filters.sort]) out = out.sort(SORTERS[filters.sort]);
    return out;
  }

  function markPick() {
    if (!pick) return;
    const card = $(`.card[data-id="${pick}"]`);
    if (!card) return;
    card.classList.add("picked");
    const badge = document.createElement("span");
    badge.className = "pick-badge";
    badge.textContent = "همین محصول را در پوستر دیدید";
    card.appendChild(badge);
  }

  function toolbarHTML() {
    return `
      <div class="toolbar">
        <label>مرتب‌سازی:
          <select id="sort">
            <option value="default">پیش‌فرض</option>
            <option value="cheapest">ارزان‌ترین</option>
            <option value="expensive">گران‌ترین</option>
            <option value="discount">بیشترین تخفیف</option>
          </select>
        </label>
        <label><input type="checkbox" id="onlyDiscount"> فقط کالاهای تخفیف‌دار</label>
      </div>`;
  }

  function bindToolbar(rerender) {
    const sort = $("#sort");
    if (sort) {
      sort.value = filters.sort;
      sort.addEventListener("change", (e) => {
        filters.sort = e.target.value;
        rerender();
      });
    }
    const only = $("#onlyDiscount");
    if (only) {
      only.checked = filters.onlyDiscount;
      only.addEventListener("change", (e) => {
        filters.onlyDiscount = e.target.checked;
        rerender();
      });
    }
    markPick();
  }

  function pillsHTML() {
    const items = [["all", ALL_INFO.label], ...Object.entries(GENDERS).map(([k, g]) => [k, g.label])];
    return `
      <div class="pills">
        ${items
          .map(([key, label]) => {
            const href = key === "all" && !type && !query ? "index.html" : hrefOf({ gender: key });
            return `<a href="${href}" class="${key === gender ? "on" : ""}">${label}</a>`;
          })
          .join("")}
      </div>`;
  }

  function emptyHTML() {
    return `
      <div class="empty cat-empty">
        <p>محصولی با این فیلتر پیدا نشد.</p>
        <div class="cat-empty__links">
          <a class="pb" href="category.html${gender === "all" ? "" : `?gender=${gender}`}">همهٔ محصولات${gender === "all" ? "" : ` ${info.label}`}</a>
          <a class="cat-empty__shop" href="index.html">بازگشت به صفحهٔ اصلی</a>
        </div>
      </div>`;
  }

  function gridHTML(list) {
    const cards = sorted(list).map(UI.productCard).join("");
    if (!cards) return emptyHTML();
    return `<div class="cat-grid"><div class="search-results__grid">${cards}</div></div>`;
  }

  // صفحهٔ یک بخش/جستجو: یک صفحهٔ جدید با همهٔ محصولات همان بخش
  function renderFlat() {
    const list = baseList();
    app.innerHTML = `
      <div class="cat-hero" style="background-image:linear-gradient(to left,#000000b8 5%,#0000004d 50%,#0000001a 95%),url('${info.image}');background-size:cover;background-position:center">
        <div>
          <h1>${escapeHTML(sectionTitle())}</h1>
          <p>${formatNumber(list.length)} کالا${gender === "all" ? "" : ` در استایل ${info.label}`}</p>
        </div>
      </div>
      ${pillsHTML()}
      ${toolbarHTML()}
      <div id="rows">${gridHTML(list)}</div>
      ${UI.footerHTML()}`;

    bindToolbar(() => {
      $("#rows").innerHTML = gridHTML(baseList());
      markPick();
    });
    UI.setActiveTab(gender, TAB_HREF);
  }

  function productsOfType(list, t) {
    let rows = list.filter((p) => p.type === t);
    if (filters.onlyDiscount) rows = rows.filter((p) => p.discount > 0);
    if (SORTERS[filters.sort]) rows = [...rows].sort(SORTERS[filters.sort]);
    return rows;
  }

  function rowsHTML(list) {
    const rows = SECTIONS.map(({ type: t, title }) => {
      const label =
        t === "cold" || t === "warm" || gender === "all" ? title : `${title} ${info.label}`;
      return UI.railSection(label, productsOfType(list, t));
    }).filter(Boolean);

    return rows.join("") || emptyHTML();
  }

  function renderRails() {
    const all = PRODUCTS.filter(inGender);
    const total = all.length;
    const rowTitles = SECTIONS.filter(({ type: t }) =>
      PRODUCTS.some((p) => inGender(p) && p.type === t),
    ).map(({ title }) => title);

    app.innerHTML = `
      <div class="cat-hero" style="background-image:linear-gradient(to left,#000000b8 5%,#0000004d 50%,#0000001a 95%),url('${info.image}');background-size:cover;background-position:center">
        <div>
          <h1>${sectionTitle()}</h1>
          <p>${formatNumber(total)} کالا در ${formatNumber(rowTitles.length)} دسته‌ی ${rowTitles.join("، ")}</p>
        </div>
      </div>

      ${pillsHTML()}
      ${toolbarHTML()}
      <div id="rows">${rowsHTML(all)}</div>
      ${UI.footerHTML()}`;

    bindToolbar(() => {
      $("#rows").innerHTML = rowsHTML(PRODUCTS.filter(inGender));
    });
    UI.setActiveTab(gender, TAB_HREF);
  }

  async function start() {
    await loadCatalog();
    UI.mount({
      active: gender,
      tabHref: TAB_HREF,
    });
    if (flatMode) renderFlat();
    else renderRails();
    window.scrollTo({ top: 0 });
  }

  start();
})();
