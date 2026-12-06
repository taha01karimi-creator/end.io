(function () {
  "use strict";

  var PM = window.PM;
  var params = new URLSearchParams(window.location.search);
  var phone = PM.toEnglishDigits(params.get("phone") || "").replace(/\D/g, "");
  var step = params.get("step") === "code" && phone ? "code" : "phone";
  var card = document.getElementById("auth-card");

  function phoneView(error, value) {
    document.title = "ورود / عضویت | فروشگاه اینترنتی کدلاین";
    card.innerHTML =
      "<h1>ورود / عضویت</h1>" +
      '<p class="auth-sub">شماره موبایل خود را وارد کنید تا کد تأیید برایتان ارسال شود.</p>' +
      '<form id="phone-form" novalidate>' +
      '<label class="auth-label" for="phone">شماره موبایل</label>' +
      '<input id="phone" type="tel" inputmode="numeric" maxlength="11" dir="ltr" placeholder="09123456789" autocomplete="tel" value="' +
      (value ? PM.esc(value) : "") +
      '">' +
      (error ? '<p class="auth-error">' + PM.esc(error) + "</p>" : "") +
      '<button type="submit" class="btn-primary">دریافت کد تأیید</button>' +
      "</form>" +
      '<p class="auth-note">این نسخه فقط فرانت‌اند است؛ کد تأیید واقعی ارسال نمی‌شود و اطلاعاتی ذخیره نمی‌گردد.</p>';

    document.getElementById("phone-form").addEventListener("submit", function (event) {
      event.preventDefault();
      var value = PM.toEnglishDigits(document.getElementById("phone").value).replace(/\D/g, "");
      if (!/^09\d{9}$/.test(value)) {
        phoneView("شماره موبایل باید ۱۱ رقم و با ۰۹ شروع شود؛ نمونه: ۰۹۱۲۳۴۵۶۷۸۹", value);
        return;
      }
      window.location.href = "login.html?step=code&phone=" + value;
    });
  }

  function codeView(error) {
    document.title = "کد تأیید | فروشگاه اینترنتی کدلاین";
    card.innerHTML =
      "<h1>کد تأیید</h1>" +
      '<p class="auth-sub">کد ۶ رقمی ارسال‌شده به <strong dir="ltr">' +
      PM.fa(phone) +
      "</strong> را وارد کنید. در این نمایش هر کد ۶ رقمی پذیرفته می‌شود.</p>" +
      '<form id="code-form" novalidate>' +
      '<label class="auth-label" for="code">کد تأیید</label>' +
      '<input id="code" type="tel" inputmode="numeric" maxlength="6" dir="ltr" placeholder="000000" autocomplete="one-time-code" class="auth-code-input">' +
      (error ? '<p class="auth-error">' + PM.esc(error) + "</p>" : "") +
      '<button type="submit" class="btn-primary">ورود به حساب</button>' +
      "</form>" +
      '<a class="auth-change" href="login.html">ویرایش شماره موبایل</a>' +
      '<a class="auth-guest" href="index.html">ادامه خرید بدون عضویت ›</a>';

    document.getElementById("code-form").addEventListener("submit", function (event) {
      event.preventDefault();
      var code = PM.toEnglishDigits(document.getElementById("code").value).replace(/\D/g, "");
      if (code.length !== 6) {
        codeView("کد تأیید باید ۶ رقم باشد.");
        return;
      }
      try {
        localStorage.setItem("padmira_user", phone);
      } catch (storageError) {
        return;
      }
      window.location.href = "index.html";
    });
  }

  if (step === "code") codeView("");
  else phoneView("");
})();
