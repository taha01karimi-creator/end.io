// Kodline shop initialization
import { products } from './data.js';

// Render product cards
function renderProducts(filter = 'all') {
  const grid = document.getElementById('productGrid');
  if (!grid) return;
  const filtered = products.filter(p => filter === 'all' || p.tags.includes(filter));
  if (!filtered.length) {
    grid.innerHTML = '<p class="empty-state" style="color:var(--muted);">محصولی در این دسته پیدا نشد.</p>';
    return;
  }
  grid.innerHTML = filtered.map(p => `
    <article class="product-card" tabindex="0" role="button" aria-label="محصول: ${p.title}">
      <img src="${p.img}" alt="${p.title}" loading="lazy" class="product-img" />
      <div class="product-info">
        <h3 class="product-title">${p.title}</h3>
        <p class="product-price">${(p.price / 1000000).toLocaleString()} میلیون تومان</p>
      </div>
    </article>
  `).join('');
}

// Activate filter chips
document.addEventListener('DOMContentLoaded', () => {
  renderProducts();
  const chips = document.querySelectorAll('.chip[data-cat]');
  chips.forEach(chip => {
    chip.addEventListener('click', () => {
      chips.forEach(c => c.classList.remove('active'));
      chip.classList.add('active');
      renderProducts(chip.dataset.cat);
    });
  });
});