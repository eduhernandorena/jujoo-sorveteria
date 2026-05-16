export function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

export function formatCurrency(value) {
  return new Intl.NumberFormat('pt-BR', {
    style: 'currency',
    currency: 'BRL',
  }).format(Number(value || 0));
}

export function loadingState(label = 'Carregando dados') {
  return `<div class="state state-loading">${escapeHtml(label)}</div>`;
}

export function errorState(message) {
  return `<div class="alert alert-error">${escapeHtml(message)}</div>`;
}

export function emptyState(message) {
  return `<div class="state state-empty">${escapeHtml(message)}</div>`;
}

export function metricCard(label, value, tone = 'neutral') {
  return `
    <article class="metric-card metric-card-${tone}">
      <span>${escapeHtml(label)}</span>
      <strong>${escapeHtml(value)}</strong>
    </article>
  `;
}
