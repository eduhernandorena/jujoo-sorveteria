import { getDashboard } from './api/relatorios.js';

export async function mountApp(root) {
  root.innerHTML = '<main><h1>Jujoo Sorveteria</h1><p>Carregando...</p></main>';
  await getDashboard();
}

mountApp(document.getElementById('app'));
