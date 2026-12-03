'use strict';

// آدرس API؛ چون بک‌اند همین سایت را سرو می‌کند، خالی گذاشته شده است.
// اگر روزی API روی دامنهٔ جدا رفت، فقط همین مقدار عوض می‌شود.
const API_BASE = '';

const api = {
  online: false,

  async request(path, options = {}) {
    const response = await fetch(API_BASE + path, {
      headers: { 'Content-Type': 'application/json' },
      cache: 'no-store',
      ...options,
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok || data.ok === false) {
      throw new Error(data.error || 'ارتباط با سرور برقرار نشد.');
    }

    return data;
  },

  // سرور را یک بار چک می‌کند تا بدانیم سفارش واقعی ثبت می‌شود یا نه
  async connect() {
    // روی GitHub Pages فقط فایل استاتیک سرو می‌شود و API وجود ندارد؛
    // پس درخواست بی‌مورد نمی‌فرستیم تا کنسول خطای ۴۰۴ نگیرد.
    if (/\.github\.io$/.test(location.hostname)) {
      this.online = false;
      return false;
    }

    try {
      const data = await this.request('/api/health');
      this.online = data.ok === true && data.products > 0;
    } catch {
      this.online = false;
    }
    return this.online;
  },

  async catalog() {
    const [products, categories, settings] = await Promise.all([
      this.request('/api/products?per_page=200'),
      this.request('/api/categories'),
      this.request('/api/settings'),
    ]);

    return {
      products: products.products,
      categories: categories.categories,
      settings,
    };
  },

  async createOrder(payload) {
    return this.request('/api/orders', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async order(code) {
    return this.request(`/api/orders/${encodeURIComponent(code)}`);
  },
};

// اگر سرور بالا باشد، محصولات و دسته‌بندی‌ها از دیتابیس خوانده می‌شوند
async function loadCatalogFromServer() {
  const connected = await api.connect();
  if (!connected) return false;

  try {
    const data = await api.catalog();
    if (!data.products.length) return false;

    PRODUCTS.splice(0, PRODUCTS.length, ...data.products);
    CATEGORIES.splice(0, CATEGORIES.length, ...data.categories);
    return true;
  } catch {
    return false;
  }
}
