import { renderAppShell, bindNavigation } from './layout/AppShell.js';
import { emptyState } from './components/ui.js';

export function renderPlaceholder(pageId) {
  const titles = {
    balcao: 'Balcao',
    producao: 'Producao',
    'estoque-compras': 'Estoque e Compras',
    gestao: 'Gestao',
  };

  return `
    <section class="page-section">
      <h2>${titles[pageId] || 'Hoje na loja'}</h2>
      ${emptyState('Esta area sera migrada depois que a base modular estiver estabilizada.')}
    </section>
  `;
}

export function mountApp(root) {
  function navigate(pageId) {
    root.innerHTML = renderAppShell(pageId);
    bindNavigation(root, navigate);
    root.querySelector('#page-root').innerHTML = renderPlaceholder(pageId);
  }

  navigate('hoje');
}

mountApp(document.getElementById('app'));
