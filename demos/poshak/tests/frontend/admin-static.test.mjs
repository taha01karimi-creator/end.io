/**
 * تست ایستای پنل مدیریت:
 *  - ورود بدون رمز (fallback) فقط پشت پرچم build-time فعال است.
 *  - هیچ خروجی کاربر بدون escapeHTML در innerHTML قرار نمی‌گیرد.
 *
 * اجرا: node --test tests/frontend/*.test.mjs
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const source = readFileSync(
  new URL("../../frontend/js/admin.js", import.meta.url),
  "utf8",
);

test("حالت نمایشی فقط با window.CODELAINE_DEMO === true", () => {
  assert.match(source, /const DEMO_ENABLED = window\.CODELAINE_DEMO === true;/);

  // بررسی پرچم باید *قبل از* ورود به شاخهٔ fallback انجام شود
  const guard = source.indexOf("if (noBackend && !DEMO_ENABLED)");
  const fallback = source.indexOf("if (noBackend) {");
  assert.ok(guard > 0, "گارد DEMO_ENABLED وجود ندارد");
  assert.ok(fallback > guard, "شاخهٔ fallback قبل از گارد اجرا می‌شود");
});

test("قطع سرور پیام خطا می‌دهد، نه ورود مهمان", () => {
  assert.match(source, /سرور در دسترس نیست؛ ورود انجام نشد/);
});

test("نشست نمایشی ذخیره‌شده وقتی پرچم خاموش است رد می‌شود", () => {
  assert.match(source, /if \(!DEMO_ENABLED\) \{\s*return expired\(/);
});

test("session.title با escapeHTML در innerHTML قرار می‌گیرد", () => {
  assert.equal(source.includes("${session.title}"), false);
  assert.ok(source.includes("${escapeHTML(session.title)}"));
});
