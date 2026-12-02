const templatesData = [
  {
    id: 1,
    title: "Developer Portfolio Pro",
    category: "portfolio",
    price: 29,
    description: "Minimalist Bento Grid portfolio designed to showcase projects, skills, and services cleanly.",
    tags: ["HTML/CSS", "Tailwind Ready", "JS"],
    previewClass: "preview-1",
    demoUrl: "templates/portfolio-pro/index.html"
  },
  {
    id: 2,
    title: "AI SaaS Landing Page",
    category: "saas",
    price: 35,
    description: "High-converting startup landing page with pricing toggles, feature cards, and smooth animations.",
    tags: ["HTML/CSS", "Tailwind", "GSAP"],
    previewClass: "preview-2",
    demoUrl: "templates/ai-saas/index.html"
  },
  {
    id: 3,
    title: "Modern Bistro & Menu",
    category: "business",
    price: 29,
    description: "Interactive digital menu and restaurant showcase with instant WhatsApp order integration.",
    tags: ["HTML/CSS", "Vanilla JS"],
    previewClass: "preview-3",
    demoUrl: "#"
  }
];

const gridContainer = document.getElementById('templates-grid');
const searchInput = document.getElementById('search-input');
const filterButtons = document.querySelectorAll('.filter-btn');
const noResultsMsg = document.getElementById('no-results');
const countDisplay = document.getElementById('template-count');

let currentCategory = 'all';
let currentSearch = '';

countDisplay.textContent = `${templatesData.length}+`;

function renderTemplates() {
  const filtered = templatesData.filter(item => {
    const matchesCategory = currentCategory === 'all' || item.category === currentCategory;
    const matchesSearch = item.title.toLowerCase().includes(currentSearch) ||
                          item.description.toLowerCase().includes(currentSearch) ||
                          item.tags.some(tag => tag.toLowerCase().includes(currentSearch));
    return matchesCategory && matchesSearch;
  });

  gridContainer.innerHTML = '';

  if (filtered.length === 0) {
    noResultsMsg.style.display = 'block';
    return;
  }

  noResultsMsg.style.display = 'none';

  filtered.forEach(template => {
    const tagsHtml = template.tags.map(tag => `<span class="tech-tag">${tag}</span>`).join('');

    const card = document.createElement('article');
    card.className = 'bento-card template-card';
    card.innerHTML = `
      <div class="preview-box ${template.previewClass}">
        <div class="mock-grid">
          <div class="mock-item tall"></div>
          <div class="mock-item"></div>
          <div class="mock-item"></div>
        </div>
      </div>
      <div class="card-body">
        <div class="tech-tags">${tagsHtml}</div>
        <div class="card-top">
          <h3>${template.title}</h3>
          <span class="price">$${template.price}</span>
        </div>
        <p>${template.description}</p>
        <div class="card-actions">
          <button class="btn-outline" onclick="openQuickPreview(${template.id})">Quick Preview</button>
          <button class="btn-primary" onclick="buyNow(event, '${template.title}', ${template.price})">Buy Now</button>
        </div>
      </div>
    `;
    gridContainer.appendChild(card);
  });
}

// فتح نافذة المعاينة السريعة
function openQuickPreview(id) {
  const item = templatesData.find(t => t.id === id);
  if (!item) return;

  document.getElementById('modal-category').textContent = item.category.toUpperCase();
  document.getElementById('modal-title').textContent = item.title;
  document.getElementById('modal-desc').textContent = item.description;
  document.getElementById('modal-price').textContent = `$${item.price}`;

  const liveLink = document.getElementById('modal-live-link');
  liveLink.href = item.demoUrl;

  const buyBtn = document.getElementById('modal-buy-btn');
  buyBtn.onclick = (e) => buyNow(e, item.title, item.price);

  document.getElementById('preview-modal').classList.add('active');
}

function closeModal() {
  document.getElementById('preview-modal').classList.remove('active');
}

filterButtons.forEach(btn => {btn.addEventListener('click', () => {
    filterButtons.forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentCategory = btn.dataset.category;
    renderTemplates();
  });
});

searchInput.addEventListener('input', (e) => {
  currentSearch = e.target.value.toLowerCase().trim();
  renderTemplates();
});

function showToast(message) {
  const toast = document.getElementById('toast');
  toast.textContent = message;
  toast.classList.add('show');
  setTimeout(() => toast.classList.remove('show'), 3200);
}

function buyItem(event, itemName, price) {
  event.preventDefault();

  // ضع هنا روابط منتجاتك من Gumroad حسب اسم كل منتج في موقعك
  const gumroadLinks = {
    'Atwinner AI SaaS': 'https://mouine3.gumroad.com/l/kkddi?wanted=true',
    'Full Bundle': 'https://gumroad.com',
    'Template 1': 'https://gumroad.com',
    'Template 2': 'https://gumroad.com'
  };

  // البحث عن الرابط المناسب للمنتج، أو استخدام الرابط الرئيسي كاحتياطي
  const checkoutUrl = gumroadLinks[itemName] || 'https://gumroad.com';

  showToast(`Opening checkout for: ${itemName}...`);
  window.open(checkoutUrl, '_blank');
}

// تبديل ألوان المتجر بضغطة زر
function setTheme(themeName, btnElement) {
  if (themeName === 'default') {
    document.documentElement.removeAttribute('data-theme');
  } else {
    document.documentElement.setAttribute('data-theme', themeName);
  }
  document.querySelectorAll('.theme-dot').forEach(dot => dot.classList.remove('active'));
  btnElement.classList.add('active');
}

renderTemplates();
