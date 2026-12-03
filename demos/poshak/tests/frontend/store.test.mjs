/**
 * تست فروشگاه: وقتی سرور در دسترس نیست، هیچ سفارش ساختگی در مرورگر ساخته
 * نمی‌شود و سبد خرید هم خالی نمی‌شود.
 *
 * اجرا: node --test tests/frontend/
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const source = readFileSync(
  new URL("../../frontend/js/store.js", import.meta.url),
  "utf8",
);

function loadStore({ storage = {}, fetchImpl } = {}) {
  const localStorage = {
    getItem: (key) => (key in storage ? storage[key] : null),
    setItem: (key, value) => {
      storage[key] = value;
    },
  };

  const context = {
    localStorage,
    JSON,
    URLSearchParams,
    console,
    API_BASE: "/api/v1",
    fetch:
      fetchImpl ||
      (async () => {
        throw new Error("offline");
      }),
    Settings: {
      get: () => ({ threshold: 5_000_000, discountAmount: 1_000_000 }),
    },
    getProduct: (id) =>
      id === 1
        ? { id: 1, title: "کفش تست", price: 1_000_000, discount: 0 }
        : undefined,
    finalPrice: (p) => Math.round((p.price * (100 - p.discount)) / 100),
  };

  vm.createContext(context);
  vm.runInContext(`${source}\n;globalThis.__Store = Store;`, context);
  return { store: context.__Store, storage };
}

const seededCart = {
  "digistyle:state": JSON.stringify({ cart: { "1|M": 2 } }),
};

test("سرور قطع است: خطا برمی‌گردد، سفارش محلی ساخته نمی‌شود، سبد می‌ماند", async () => {
  const { store, storage } = loadStore({ storage: { ...seededCart } });

  const result = await store.placeOrder();

  assert.equal(result.ok, false);
  assert.match(result.error, /ثبت نشد/);
  assert.equal(store.cartEntries().length, 1);
  assert.equal(store.cartEntries()[0].qty, 2);
  assert.equal(storage["codelaine:orders"], undefined);
  assert.ok(!store.lastOrder);
});

test("پاسخ نامعتبر سرور: پیام خطا، سبد دست‌نخورده", async () => {
  const { store, storage } = loadStore({
    storage: { ...seededCart },
    fetchImpl: async () => ({ ok: false, json: async () => ({}) }),
  });

  const result = await store.placeOrder();

  assert.equal(result.ok, false);
  assert.match(result.error, /ثبت نشد/);
  assert.equal(store.cartEntries().length, 1);
  assert.equal(storage["codelaine:orders"], undefined);
});

test("سفارش موفق سرور: سبد خالی و کد رهگیری ذخیره می‌شود", async () => {
  const order = { id: "CL-0123456789ABCDEF", total: 2_000_000 };
  const { store, storage } = loadStore({
    storage: { ...seededCart },
    fetchImpl: async () => ({ ok: true, json: async () => ({ ok: true, order }) }),
  });

  const result = await store.placeOrder();

  assert.equal(result.ok, true);
  assert.equal(result.order.id, order.id);
  assert.equal(store.cartEntries().length, 0);
  assert.ok(store.lastOrder);
  assert.equal(store.lastOrder.id, order.id);
  assert.equal(storage["codelaine:orders"], undefined);
});

test("پیگیری آفلاین هیچ سفارش محلی را جایگزین نمی‌کند", async () => {
  const { store } = loadStore();

  const result = await store.trackOrder("CL-0123456789ABCDEF", "09121234567");

  assert.equal(result.ok, false);
  assert.match(result.error, /سرور/);
});
