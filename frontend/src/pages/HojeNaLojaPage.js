import { getDashboard } from '../api/relatorios.js';
import { emptyState, errorState, escapeHtml, formatCurrency, loadingState, metricCard } from '../components/ui.js';

function renderDashboard(data) {
  const vendas = data.vendas_do_dia || data.vendas || {};
  const caixa = data.caixa || {};
  const estoque = data.estoque || {};
  const producao = data.producao_do_dia || data.producao || {};
  const alertas = estoque.itens_baixo_estoque || [];
  const estoqueBaixo = estoque.estoque_baixo || alertas.length || 0;

  return `
    <section class="page-section">
      <div>
        <h2>Hoje na loja</h2>
        <p class="page-intro">Resumo rapido de vendas, caixa, estoque e producao.</p>
      </div>
      <div class="metric-grid">
        ${metricCard('Vendas do dia', formatCurrency(vendas.do_dia || vendas.total || vendas.valor_total || 0), 'success')}
        ${metricCard('Quantidade vendida', vendas.quantidade || vendas.quantidade_vendas || 0)}
        ${metricCard('Saldo de caixa', formatCurrency(caixa.saldo_atual || 0))}
        ${metricCard('Produzido hoje', producao.do_dia || producao.total_itens || producao.quantidade || 0)}
      </div>
      <section class="panel">
        <h3>Alertas de estoque</h3>
        ${alertas.length ? `
          <div class="compact-list">
            ${alertas.map((item) => `
              <div class="compact-list-item">
                <span>${escapeHtml(item.nome)}</span>
                <strong>${escapeHtml(item.quantidade_estoque)} ${escapeHtml(item.unidade)}</strong>
              </div>
            `).join('')}
          </div>
        ` : emptyState(estoqueBaixo ? `${estoqueBaixo} item(ns) abaixo do minimo.` : 'Nenhum item abaixo do minimo.')}
      </section>
    </section>
  `;
}

export async function renderHojeNaLojaPage(container) {
  container.innerHTML = loadingState('Carregando resumo da loja');

  try {
    const data = await getDashboard();
    container.innerHTML = renderDashboard(data || {});
  } catch (error) {
    container.innerHTML = errorState(error.message || 'Nao foi possivel carregar o dashboard.');
  }
}
