import { renderAppShell, bindNavigation } from './layout/AppShell.js';
import { emptyState } from './components/ui.js';
import { renderHojeNaLojaPage } from './pages/HojeNaLojaPage.js';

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
  async function navigate(pageId) {
    root.innerHTML = renderAppShell(pageId);
    bindNavigation(root, navigate);

    const pageRoot = root.querySelector('#page-root');
    if (pageId === 'hoje') {
      await renderHojeNaLojaPage(pageRoot);
      return;
    }

    pageRoot.innerHTML = renderPlaceholder(pageId);
  }

  navigate('hoje');
}

mountApp(document.getElementById('app'));
