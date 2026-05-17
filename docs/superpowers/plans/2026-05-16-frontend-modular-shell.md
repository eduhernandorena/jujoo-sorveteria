# Frontend Modular Shell Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create the first modular frontend slice: FastAPI static serving, ES module app shell, shared API client/components, and a working "Hoje na loja" dashboard page.

**Architecture:** Keep the existing `frontend.html` route intact as a fallback/reference. Add a new dependency-free ES module frontend under `frontend/` and serve it from FastAPI at `/app`, with static assets under `/app/assets`. The first migrated page consumes the current `/api/relatorios/dashboard` endpoint through a central `apiClient`.

**Tech Stack:** FastAPI, Python stdlib, vanilla JavaScript ES modules, CSS, pytest/httpx TestClient.

---

## File Structure

- Modify: `src/api/main.py`
  - Mount new static frontend files.
  - Add `/app` route that returns `frontend/index.html`.
  - Preserve `/frontend` route for the current single-file UI.
- Create: `frontend/index.html`
  - Minimal HTML document that loads `src/main.js`.
- Create: `frontend/src/main.js`
  - App bootstrap and initial render.
- Create: `frontend/src/layout/AppShell.js`
  - Navigation shell and page container.
- Create: `frontend/src/pages/HojeNaLojaPage.js`
  - Dashboard page backed by `/api/relatorios/dashboard`.
- Create: `frontend/src/api/client.js`
  - Central request helper with JSON parsing and consistent error shape.
- Create: `frontend/src/api/relatorios.js`
  - Domain API wrapper for dashboard data.
- Create: `frontend/src/components/ui.js`
  - Small shared render helpers for cards, alerts, loading, and empty states.
- Create: `frontend/src/styles.css`
  - Modular frontend styling.
- Create: `scripts/verify_frontend.py`
  - Static verification for required files and direct `fetch` usage.
- Modify: `tests/integrados/test_api.py`
  - Add route checks for `/app` and `/app/assets/src/main.js`.

## Task 1: Serve New Modular Frontend From FastAPI

**Files:**
- Modify: `src/api/main.py`
- Test: `tests/integrados/test_api.py`

- [ ] **Step 1: Write failing integration tests**

Append these tests to `tests/integrados/test_api.py`:

```python
def test_app_route_serves_modular_frontend(client):
    response = client.get("/app")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert 'type="module"' in response.text
    assert "/app/assets/src/main.js" in response.text


def test_app_assets_serves_frontend_module(client):
    response = client.get("/app/assets/src/main.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    assert "mountApp" in response.text
```

- [ ] **Step 2: Run tests and verify they fail**

Run:

```bash
pytest tests/integrados/test_api.py::test_app_route_serves_modular_frontend tests/integrados/test_api.py::test_app_assets_serves_frontend_module -q
```

Expected: both tests fail with `404` because `/app` and `/app/assets/src/main.js` do not exist yet.

- [ ] **Step 3: Create placeholder frontend files**

Create `frontend/index.html`:

```html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Jujoo Sorveteria</title>
  <link rel="stylesheet" href="/app/assets/src/styles.css">
</head>
<body>
  <div id="app"></div>
  <script type="module" src="/app/assets/src/main.js"></script>
</body>
</html>
```

Create `frontend/src/main.js`:

```javascript
export function mountApp(root) {
  root.innerHTML = '<main><h1>Jujoo Sorveteria</h1></main>';
}

mountApp(document.getElementById('app'));
```

Create `frontend/src/styles.css`:

```css
:root {
  color: #172026;
  background: #f7f8f3;
  font-family: Inter, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

body {
  margin: 0;
}
```

- [ ] **Step 4: Mount static assets and add `/app` route**

Update `src/api/main.py` imports:

```python
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
```

Add these constants after app creation:

```python
PROJECT_ROOT = Path(__file__).parent.parent.parent
LEGACY_FRONTEND_PATH = PROJECT_ROOT / "frontend.html"
MODULAR_FRONTEND_DIR = PROJECT_ROOT / "frontend"
MODULAR_FRONTEND_INDEX = MODULAR_FRONTEND_DIR / "index.html"
```

Replace the existing `/frontend` route with:

```python
@app.get("/frontend")
def get_frontend():
    """Serve o frontend HTML legado."""
    if not LEGACY_FRONTEND_PATH.exists():
        raise HTTPException(status_code=404, detail="Frontend nao disponivel")
    return FileResponse(LEGACY_FRONTEND_PATH)
```

Add the new route and mount after `/frontend`:

```python
@app.get("/app")
def get_modular_frontend():
    """Serve o novo frontend modular."""
    if not MODULAR_FRONTEND_INDEX.exists():
        raise HTTPException(status_code=404, detail="Frontend modular nao disponivel")
    return FileResponse(MODULAR_FRONTEND_INDEX)


if MODULAR_FRONTEND_DIR.exists():
    app.mount("/app/assets", StaticFiles(directory=MODULAR_FRONTEND_DIR), name="app-assets")
else:
    logger.info("Frontend modular nao encontrado; rota /app/assets nao sera montada.")
```

- [ ] **Step 5: Run tests and verify they pass**

Run:

```bash
pytest tests/integrados/test_api.py::test_app_route_serves_modular_frontend tests/integrados/test_api.py::test_app_assets_serves_frontend_module -q
```

Expected: `2 passed`.

- [ ] **Step 6: Commit**

```bash
git add src/api/main.py frontend/index.html frontend/src/main.js frontend/src/styles.css tests/integrados/test_api.py
git commit -m "feat: serve modular frontend shell"
```

## Task 2: Add API Client and Dashboard Domain Wrapper

**Files:**
- Create: `frontend/src/api/client.js`
- Create: `frontend/src/api/relatorios.js`
- Modify: `frontend/src/main.js`

- [ ] **Step 1: Create the API client**

Create `frontend/src/api/client.js`:

```javascript
const DEFAULT_API_BASE = `${window.location.origin}/api`;

export class ApiError extends Error {
  constructor(message, { status, detail } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status || 0;
    this.detail = detail || message;
  }
}

export function getApiBase() {
  return window.__API_BASE_URL__ || DEFAULT_API_BASE;
}

export async function request(path, options = {}) {
  const response = await fetch(`${getApiBase()}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  let payload = null;
  try {
    payload = await response.json();
  } catch (error) {
    payload = null;
  }

  if (!response.ok) {
    const detail = payload && payload.detail ? payload.detail : 'Erro ao comunicar com a API';
    const message = Array.isArray(detail) ? detail.join(', ') : detail;
    throw new ApiError(message, { status: response.status, detail });
  }

  return payload;
}
```

- [ ] **Step 2: Create dashboard wrapper**

Create `frontend/src/api/relatorios.js`:

```javascript
import { request } from './client.js';

export function getDashboard() {
  return request('/relatorios/dashboard');
}
```

- [ ] **Step 3: Update bootstrap to import through modules**

Replace `frontend/src/main.js` with:

```javascript
import { getDashboard } from './api/relatorios.js';

export async function mountApp(root) {
  root.innerHTML = '<main><h1>Jujoo Sorveteria</h1><p>Carregando...</p></main>';
  await getDashboard();
}

mountApp(document.getElementById('app'));
```

- [ ] **Step 4: Verify static module is served**

Run:

```bash
pytest tests/integrados/test_api.py::test_app_assets_serves_frontend_module -q
```

Expected: `1 passed`.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/api/client.js frontend/src/api/relatorios.js frontend/src/main.js
git commit -m "feat: add modular frontend api client"
```

## Task 3: Build App Shell and Shared UI Helpers

**Files:**
- Create: `frontend/src/components/ui.js`
- Create: `frontend/src/layout/AppShell.js`
- Modify: `frontend/src/main.js`
- Modify: `frontend/src/styles.css`

- [ ] **Step 1: Create shared UI helpers**

Create `frontend/src/components/ui.js`:

```javascript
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
```

- [ ] **Step 2: Create app shell**

Create `frontend/src/layout/AppShell.js`:

```javascript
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
```

- [ ] **Step 3: Wire shell into bootstrap**

Replace `frontend/src/main.js` with:

```javascript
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
```

- [ ] **Step 4: Add shell styles**

Replace `frontend/src/styles.css` with:

```css
:root {
  color: #172026;
  background: #f7f8f3;
  font-family: Inter, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  min-width: 320px;
}

button,
input,
select {
  font: inherit;
}

.app-shell {
  width: min(1180px, calc(100% - 32px));
  margin: 0 auto;
  padding: 24px 0 40px;
}

.app-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 22px 0;
}

.eyebrow {
  color: #66735f;
  font-size: 0.78rem;
  font-weight: 700;
  text-transform: uppercase;
}

.app-header h1,
.page-section h2 {
  margin: 4px 0 0;
  letter-spacing: 0;
}

.legacy-link {
  color: #25635a;
  font-weight: 700;
  text-decoration: none;
}

.app-nav {
  display: flex;
  gap: 8px;
  overflow-x: auto;
  padding: 8px;
  background: #ffffff;
  border: 1px solid #dce2d4;
  border-radius: 8px;
}

.nav-item {
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: #36443d;
  cursor: pointer;
  font-weight: 700;
  min-height: 42px;
  padding: 0 14px;
  white-space: nowrap;
}

.nav-item.active {
  background: #25635a;
  color: #ffffff;
}

.page-root {
  padding-top: 22px;
}

.page-section {
  display: grid;
  gap: 16px;
}

.state,
.alert {
  border-radius: 8px;
  padding: 16px;
}

.state-empty,
.state-loading {
  background: #ffffff;
  border: 1px solid #dce2d4;
  color: #66735f;
}

.alert-error {
  background: #fff1f0;
  border: 1px solid #ffb4aa;
  color: #9f2b1f;
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.metric-card {
  background: #ffffff;
  border: 1px solid #dce2d4;
  border-radius: 8px;
  padding: 16px;
}

.metric-card span {
  color: #66735f;
  display: block;
  font-size: 0.86rem;
  font-weight: 700;
}

.metric-card strong {
  display: block;
  font-size: 1.5rem;
  margin-top: 8px;
}

@media (max-width: 760px) {
  .app-shell {
    width: min(100% - 20px, 1180px);
    padding-top: 10px;
  }

  .app-header {
    display: grid;
  }

  .metric-grid {
    grid-template-columns: 1fr;
  }
}
```

- [ ] **Step 5: Verify module asset still passes**

Run:

```bash
pytest tests/integrados/test_api.py::test_app_assets_serves_frontend_module -q
```

Expected: `1 passed`.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/ui.js frontend/src/layout/AppShell.js frontend/src/main.js frontend/src/styles.css
git commit -m "feat: add modular frontend app shell"
```

## Task 4: Implement "Hoje na loja" Dashboard Page

**Files:**
- Create: `frontend/src/pages/HojeNaLojaPage.js`
- Modify: `frontend/src/main.js`

- [ ] **Step 1: Create dashboard page**

Create `frontend/src/pages/HojeNaLojaPage.js`:

```javascript
import { getDashboard } from '../api/relatorios.js';
import { emptyState, errorState, formatCurrency, loadingState, metricCard } from '../components/ui.js';

function renderDashboard(data) {
  const vendas = data.vendas_do_dia || {};
  const caixa = data.caixa || {};
  const estoque = data.estoque || {};
  const producao = data.producao_do_dia || {};
  const alertas = estoque.itens_baixo_estoque || [];

  return `
    <section class="page-section">
      <div>
        <h2>Hoje na loja</h2>
        <p class="page-intro">Resumo rapido de vendas, caixa, estoque e producao.</p>
      </div>
      <div class="metric-grid">
        ${metricCard('Vendas do dia', formatCurrency(vendas.total || 0), 'success')}
        ${metricCard('Quantidade vendida', vendas.quantidade || 0)}
        ${metricCard('Saldo de caixa', formatCurrency(caixa.saldo_atual || 0))}
        ${metricCard('Produzido hoje', producao.total_itens || 0)}
      </div>
      <section class="panel">
        <h3>Alertas de estoque</h3>
        ${alertas.length ? `
          <div class="compact-list">
            ${alertas.map((item) => `
              <div class="compact-list-item">
                <span>${item.nome}</span>
                <strong>${item.quantidade_estoque} ${item.unidade}</strong>
              </div>
            `).join('')}
          </div>
        ` : emptyState('Nenhum item abaixo do minimo.')}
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
```

- [ ] **Step 2: Wire dashboard page into navigation**

Replace `frontend/src/main.js` with:

```javascript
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
```

- [ ] **Step 3: Add dashboard styles**

Append to `frontend/src/styles.css`:

```css
.page-intro {
  color: #66735f;
  margin: 6px 0 0;
}

.panel {
  background: #ffffff;
  border: 1px solid #dce2d4;
  border-radius: 8px;
  padding: 18px;
}

.panel h3 {
  margin: 0 0 14px;
}

.compact-list {
  display: grid;
  gap: 8px;
}

.compact-list-item {
  align-items: center;
  border-top: 1px solid #edf0e8;
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 0;
}

.compact-list-item:first-child {
  border-top: 0;
}
```

- [ ] **Step 4: Run route tests**

Run:

```bash
pytest tests/integrados/test_api.py::test_app_route_serves_modular_frontend tests/integrados/test_api.py::test_app_assets_serves_frontend_module -q
```

Expected: `2 passed`.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/pages/HojeNaLojaPage.js frontend/src/main.js frontend/src/styles.css
git commit -m "feat: add hoje na loja dashboard page"
```

## Task 5: Add Frontend Static Verification

**Files:**
- Create: `scripts/verify_frontend.py`
- Modify: `README.md`

- [ ] **Step 1: Create verification script**

Create `scripts/verify_frontend.py`:

```python
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
REQUIRED_FILES = [
    FRONTEND / "index.html",
    FRONTEND / "src" / "main.js",
    FRONTEND / "src" / "api" / "client.js",
    FRONTEND / "src" / "api" / "relatorios.js",
    FRONTEND / "src" / "components" / "ui.js",
    FRONTEND / "src" / "layout" / "AppShell.js",
    FRONTEND / "src" / "pages" / "HojeNaLojaPage.js",
    FRONTEND / "src" / "styles.css",
]


def main() -> int:
    missing = [str(path.relative_to(ROOT)) for path in REQUIRED_FILES if not path.exists()]
    if missing:
        print("Arquivos obrigatorios ausentes:")
        for path in missing:
            print(f"- {path}")
        return 1

    direct_fetch_violations = []
    for path in (FRONTEND / "src").rglob("*.js"):
        if path.name == "client.js":
            continue
        text = path.read_text(encoding="utf-8")
        if "fetch(" in text:
            direct_fetch_violations.append(str(path.relative_to(ROOT)))

    if direct_fetch_violations:
        print("Chamadas fetch diretas fora do api/client.js:")
        for path in direct_fetch_violations:
            print(f"- {path}")
        return 1

    print("Frontend modular verificado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 2: Run verification**

Run:

```bash
python scripts/verify_frontend.py
```

Expected: `Frontend modular verificado.`

- [ ] **Step 3: Document new commands**

Add this section to `README.md` under "Rodando localmente":

````markdown
### Frontend modular

O frontend modular fica em `frontend/` e e servido pela API em:

- Novo app: `http://localhost:8000/app`
- Frontend legado: `http://localhost:8000/frontend`

Verifique a estrutura modular com:

```bash
python scripts/verify_frontend.py
```
````

- [ ] **Step 4: Run final verification**

Run:

```bash
python scripts/verify_frontend.py
pytest tests/integrados/test_api.py::test_app_route_serves_modular_frontend tests/integrados/test_api.py::test_app_assets_serves_frontend_module -q
```

Expected:

```text
Frontend modular verificado.
2 passed
```

- [ ] **Step 5: Commit**

```bash
git add scripts/verify_frontend.py README.md
git commit -m "chore: add modular frontend verification"
```

## Final Verification

Run:

```bash
python scripts/verify_frontend.py
pytest -q
```

Expected:

```text
Frontend modular verificado.
pytest exits with code 0 and no failed tests.
```

## Scope Notes for Later Fase 1 Work

This plan intentionally creates the shell and migrates only "Hoje na loja". The next implementation plans should migrate one area at a time:

1. Balcao: venda rapida, products list, payment feedback.
2. Producao: recipe-driven production and stock preview.
3. Estoque e Compras: stock list, low-stock filters, purchase form.
4. Gestao: reports and cash summaries.

Each later area should keep using `frontend/src/api/client.js`, `frontend/src/components/ui.js`, and `frontend/src/layout/AppShell.js`.
