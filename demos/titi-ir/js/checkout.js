'use strict';

// فرم تکمیل سفارش؛ سفارش را به API می‌فرستد و کد پیگیری را نشان می‌دهد
const CHECKOUT_FIELDS = [
  {
    name: 'name',
    label: 'نام و نام خانوادگی',
    placeholder: 'مثلاً نیلوفر احمدی',
    type: 'text',
    autocomplete: 'name',
  },
  {
    name: 'phone',
    label: 'شمارهٔ موبایل',
    placeholder: '۰۹۱۲۳۴۵۶۷۸۹',
    type: 'tel',
    autocomplete: 'tel',
  },
  {
    name: 'city',
    label: 'شهر',
    placeholder: 'مثلاً تهران',
    type: 'text',
    autocomplete: 'address-level2',
  },
  {
    name: 'address',
    label: 'نشانی کامل',
    placeholder: 'خیابان، کوچه، پلاک و واحد',
    type: 'text',
    autocomplete: 'street-address',
  },
  {
    name: 'postal',
    label: 'کد پستی (اختیاری)',
    placeholder: '۱۰ رقم',
    type: 'text',
    autocomplete: 'postal-code',
  },
];

let checkoutLayer = null;

// روی هاست استاتیک (مثل GitHub Pages) API وجود ندارد؛ سفارش به‌صورت نمایشی ثبت می‌شود
const DEMO_CHECKOUT =
  location.protocol === 'file:' ||
  /\.github\.io$/.test(location.hostname) ||
  /^(localhost|127\.0\.0\.1)$/.test(location.hostname);

// ارقام فارسی/عربی و فاصله‌ها را به رقم عادی تبدیل می‌کند تا اعتبارسنجی شماره درست کار کند
function normalizeDigits(value) {
  return String(value || '')
    .replace(/[۰-۹]/g, (d) => String('۰۱۲۳۴۵۶۷۸۹'.indexOf(d)))
    .replace(/[٠-٩]/g, (d) => String('٠١٢٣٤٥٦٧٨٩'.indexOf(d)))
    .replace(/[\s()-]/g, '');
}

function demoOrderCode() {
  const alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  let code = '';
  for (let i = 0; i < 6; i += 1) code += alphabet[Math.floor(Math.random() * alphabet.length)];
  return `CL-${code}`;
}

function checkoutFormHTML() {
  const rows = CHECKOUT_FIELDS.map(
    (field) => `
      <label class="checkout__field">
        <span>${field.label}</span>
        <input
          type="${field.type}"
          name="${field.name}"
          placeholder="${field.placeholder}"
          autocomplete="${field.autocomplete}"
          inputmode="${field.name === 'phone' || field.name === 'postal' ? 'numeric' : 'text'}"
        >
      </label>`
  ).join('');

  return `
    <div class="checkout" role="dialog" aria-modal="true" aria-labelledby="checkoutTitle">
      <header class="checkout__head">
        <h2 id="checkoutTitle">تکمیل سفارش</h2>
        <button class="icon-btn" type="button" data-checkout-close aria-label="بستن">
          <svg><use href="#i-close"/></svg>
        </button>
      </header>

      <form class="checkout__form" id="checkoutForm" novalidate>
        <div class="checkout__grid">${rows}</div>

        <label class="checkout__field">
          <span>یادداشت سفارش (اختیاری)</span>
          <input type="text" name="note" placeholder="ساعت تحویل، توضیح بسته‌بندی…" maxlength="300">
        </label>

        <div class="checkout__summary" id="checkoutSummary"></div>

        <button class="btn btn--primary btn--block" type="submit" id="checkoutSubmit">
          ثبت سفارش
        </button>
        <p class="checkout__note" id="checkoutNote" role="status"></p>
      </form>

      <div class="checkout__done" id="checkoutDone" hidden>
        <svg class="checkout__tick"><use href="#i-check"/></svg>
        <h3>سفارش ثبت شد</h3>
        <p>کد پیگیری شما:</p>
        <strong class="checkout__code" id="checkoutCode">—</strong>
        <p class="checkout__done-note" id="checkoutDoneNote"></p>
        <a class="btn btn--ghost btn--block" href="shop.html" data-checkout-close>ادامهٔ خرید</a>
      </div>
    </div>`;
}

function ensureCheckoutLayer() {
  if (checkoutLayer) return checkoutLayer;

  checkoutLayer = document.createElement('div');
  checkoutLayer.className = 'checkout-layer';
  checkoutLayer.id = 'checkoutLayer';
  checkoutLayer.setAttribute('aria-hidden', 'true');
  checkoutLayer.innerHTML = checkoutFormHTML();
  document.body.appendChild(checkoutLayer);

  checkoutLayer.addEventListener('click', (event) => {
    if (event.target === checkoutLayer || event.target.closest('[data-checkout-close]')) {
      closeCheckout();
    }
  });

  const form = checkoutLayer.querySelector('#checkoutForm');
  form.addEventListener('submit', submitCheckout);

  return checkoutLayer;
}

function summaryHTML() {
  const totals = cartTotals();
  const shipping = totals.shipping ? money(totals.shipping) : 'رایگان';

  return `
    <div class="sum-row"><span>جمع کالاها (${faNum(totals.count)} قلم)</span><b>${money(totals.subtotal)}</b></div>
    <div class="sum-row"><span>هزینهٔ ارسال</span><b>${shipping}</b></div>
    <div class="sum-row sum-row--total"><span>مبلغ قابل پرداخت</span><b>${money(totals.total)}</b></div>`;
}

function openCheckout() {
  if (!state.cart.length) {
    toast('سبد خرید خالی است؛ اول یک عینک انتخاب کن.', 'warn');
    return;
  }

  const layer = ensureCheckoutLayer();
  const note = layer.querySelector('#checkoutNote');
  const done = layer.querySelector('#checkoutDone');
  const form = layer.querySelector('#checkoutForm');

  note.textContent = api.online
    ? ''
    : DEMO_CHECKOUT
      ? 'این نسخهٔ نمایشی است؛ سفارش بدون پرداخت و به‌صورت آزمایشی ثبت می‌شود.'
      : 'سرور فروشگاه در دسترس نیست؛ برای ثبت سفارش باید سرور روشن باشد.';
  note.classList.toggle('is-error', !api.online && !DEMO_CHECKOUT);
  done.hidden = true;
  form.hidden = false;
  layer.querySelector('#checkoutSummary').innerHTML = summaryHTML();

  closeLayers();
  layer.classList.add('is-open');
  layer.setAttribute('aria-hidden', 'false');
  document.body.classList.add('is-locked');

  const first = form.querySelector('input[name="name"]');
  if (first) first.focus();
}

function closeCheckout() {
  if (!checkoutLayer) return;
  checkoutLayer.classList.remove('is-open');
  checkoutLayer.setAttribute('aria-hidden', 'true');
  document.body.classList.remove('is-locked');
}

function validateCheckout(values) {
  if (values.name.trim().length < 3) return 'نام و نام خانوادگی را کامل بنویس.';
  if (!/^09\d{9}$/.test(normalizeDigits(values.phone))) return 'شمارهٔ موبایل باید ۱۱ رقم و با ۰۹ شروع شود.';
  if (values.city.trim().length < 2) return 'نام شهر را بنویس.';
  if (values.address.trim().length < 10) return 'نشانی را کامل‌تر بنویس (حداقل ۱۰ کاراکتر).';
  if (values.postal.trim() && !/^\d{10}$/.test(normalizeDigits(values.postal)))
    return 'کد پستی باید ۱۰ رقم باشد.';
  return '';
}

function showCheckoutDone(layer, code, total) {
  layer.querySelector('#checkoutCode').textContent = code;
  layer.querySelector('#checkoutDoneNote').textContent =
    `مبلغ ${money(total)} — این کد فقط برای پیگیری نسخهٔ نمایشی است.`;
  layer.querySelector('#checkoutForm').hidden = true;
  layer.querySelector('#checkoutDone').hidden = false;
}

async function submitCheckout(event) {
  event.preventDefault();

  const layer = ensureCheckoutLayer();
  const form = layer.querySelector('#checkoutForm');
  const note = layer.querySelector('#checkoutNote');
  const submit = layer.querySelector('#checkoutSubmit');

  const data = new FormData(form);
  const values = Object.fromEntries(data.entries());
  const problem = validateCheckout(values);

  if (problem) {
    note.textContent = problem;
    note.classList.add('is-error');
    return;
  }

  if (!api.online && !DEMO_CHECKOUT) {
    note.textContent = 'سرور فروشگاه در دسترس نیست؛ برای ثبت سفارش باید سرور روشن باشد.';
    note.classList.add('is-error');
    return;
  }

  if (!api.online && DEMO_CHECKOUT) {
    showCheckoutDone(layer, demoOrderCode(), cartTotals().total);
    state.cart = [];
    saveCart();
    renderCart();
    updateBadges();
    toast('سفارش نمایشی ثبت شد؛ پرداخت واقعی ندارد');
    return;
  }

  submit.disabled = true;
  submit.textContent = 'در حال ثبت…';
  note.textContent = '';
  note.classList.remove('is-error');

  try {
    const result = await api.createOrder({
      customer: {
        name: values.name.trim(),
        phone: normalizeDigits(values.phone),
        city: values.city.trim(),
        address: values.address.trim(),
        postal: normalizeDigits(values.postal || ''),
      },
      items: state.cart.map((line) => ({ id: line.id, qty: line.qty })),
      note: values.note || '',
    });

    showCheckoutDone(layer, result.order.code, result.order.total);

    state.cart = [];
    saveCart();
    renderCart();
    updateBadges();
    toast('سفارش با موفقیت ثبت شد');
  } catch (error) {
    note.textContent = error.message || 'ثبت سفارش انجام نشد؛ دوباره تلاش کن.';
    note.classList.add('is-error');
  } finally {
    submit.disabled = false;
    submit.textContent = 'ثبت سفارش';
  }
}
