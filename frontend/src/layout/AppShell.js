const NAV_ITEMS = [
  { id: 'hoje', label: 'Hoje na loja' },
  { id: 'balcao', label: 'Balcao' },
  { id: 'producao', label: 'Producao' },
  { id: 'estoque-compras', label: 'Estoque e Compras' },
  { id: 'gestao', label: 'Gestao' },
];

export function renderAppShell(activePageId = 'hoje') {
  const nav = NAV_ITEMS.map((item) => `
    <button class="nav-item ${item.id === activePageId ? 'active' : ''}" type="button" data-page="${item.id}">
      ${item.label}
    </button>
  `).join('');

  return `
    <div class="app-shell">
      <header class="app-header">
        <div>
          <span class="eyebrow">Operacao da loja</span>
          <h1>Jujoo Sorveteria</h1>
        </div>
        <a class="legacy-link" href="/frontend">Abrir frontend legado</a>
      </header>
      <nav class="app-nav" aria-label="Areas de trabalho">
        ${nav}
      </nav>
      <main id="page-root" class="page-root"></main>
    </div>
  `;
}

export function bindNavigation(root, onNavigate) {
  root.querySelectorAll('[data-page]').forEach((button) => {
    button.addEventListener('click', () => {
      onNavigate(button.dataset.page);
    });
  });
}
