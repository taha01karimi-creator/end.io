import { products } from './data.js';

const faDigits = (value) => String(value).replace(/\d/g, (d) => '۰۱۲۳۴۵۶۷۸۹'[d]);
const formatPrice = (price) => `${faDigits((price / 1_000_000).toFixed(3).replace(/\.?0+$/, ''))} میلیون تومان`;

function cardTemplate(product) {
  return `
    <article class="product-card">
      <div class="product-thumb" style="background:${product.tint}">
        <span class="product-glyph">${product.glyph}</span>
      </div>
      <div class="product-body">
        <h3 class="product-title">${product.title}</h3>
        <div class="product-tags">
          ${product.tags.map((tag) => `<span class="tag">${tag}</span>`).join('')}
        </div>
        <div class="product-colors">
          ${product.colors
            .map((color) => `<span class="dot" style="background:${color}"></span>`)
            .join('')}
        </div>
        <p class="product-price">${formatPrice(product.price)}</p>
      </div>
    </article>
  `;
}

function renderProducts(category = 'all') {
  const grid = document.getElementById('productGrid');
  if (!grid) return;

  const items = products.filter(
    (product) => category === 'all' || product.tags.includes(category),
  );

  grid.innerHTML = items.length
    ? items.map(cardTemplate).join('')
    : '<p class="empty-state">محصولی در این دسته پیدا نشد.</p>';
}

document.addEventListener('DOMContentLoaded', () => {
  renderProducts();

  document.querySelectorAll('.chip-btn').forEach((chip) => {
    chip.addEventListener('click', () => {
      document
        .querySelectorAll('.chip-btn')
        .forEach((other) => other.classList.remove('is-active'));
      chip.classList.add('is-active');
      renderProducts(chip.dataset.cat);
    });
  });
});
