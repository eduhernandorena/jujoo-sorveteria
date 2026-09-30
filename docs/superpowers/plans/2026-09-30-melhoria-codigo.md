# Melhorias Jujoo Sorveteria — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Refactor FastAPI lifespan, standardize error handling, deduplicate caixa closing logic, and add edge-case tests without breaking existing APIs.

**Architecture:** TDD per improvement — write failing test first, implement minimal code, verify, commit. Each improvement is an independent task producing testable software.

**Tech Stack:** FastAPI, Pydantic, pytest, Python 3.12

**Spec:** docs/superpowers/design/bounded-melhorias-2026-09-30.md (this design)

## Global Constraints

- Keep existing API contracts (route signatures/responses unchanged)
- Python 3.12 compatible, 4-space indentation, type hints at boundaries
- Commits per task; branch `main` must stay green after each commit
- No new external dependencies

## Review Focus

- Empty data sets (zero movements) → closing should return zeros, not crash
- Invalid `tipo` / `forma_pagamento` values → Pydantic validation or explicit error
- `datetime.fromisoformat` failures on malformed `data` → graceful handling
- `None` returns from `buscar_por_id` → consistent `HTTPException(404)`

---

### Task 1: Migrate startup/shutdown to FastAPI lifespan

**Files:**
- Modify: `src/api/main.py:68-76`
- Test: `tests/unitarios/test_monitor.py` (extend)

**Interfaces:**
- Consumes: `startup_event`, `shutdown_event` functions
- Produces: `lifespan(app)` context manager with same log messages

- [ ] **Step 1: Write failing test** — verify `app.router.lifespan_context` exists and startup/shutdown logs fire
```python
def test_lifespan_logs_startup_shutdown(caplog):
    from src.api.main import app
    import contextlib
    with caplog.at_level("INFO"), contextlib.asynchronous_context_manager(app.router.lifespan_context)():
        pass
    assert any("Iniciando Jujoo Sorveteria" in m for m in caplog.messages)
    assert any("Encerrando API" in m for m in caplog.messages)
```
- [ ] **Step 2: Run test to verify it fails**
Run: `pytest tests/unitarios/test_monitor.py::test_lifespan_logs_startup_shutdown -v`
Expected: FAIL (lifespan not configured)

- [ ] **Step 3: Implement lifespan in `src/api/main.py:68-76`**
Replace `@app.on_event("startup")` / `@app.on_event("shutdown")` with:
```python
from contextlib import asynccontextmanager
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Iniciando {API_TITLE} v{API_VERSION}")
    yield
    logger.info("Encerrando API")
app = FastAPI(..., lifespan=lifespan)
```

- [ ] **Step 4: Run test to verify it passes**
Run: `pytest tests/unitarios/test_monitor.py::test_lifespan_logs_startup_shutdown -v`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add src/api/main.py tests/unitarios/test_monitor.py
git commit -m "refactor: migrate FastAPI startup/shutdown to lifespan"
```

---

### Task 2: Deduplicate caixa closing logic

**Files:**
- Modify: `src/services/caixa_service.py`
- Test: `tests/unitarios/test_caixa_service.py` (extend)

**Interfaces:**
- Consumes: `self.repo.listar()`, `TIPO_ENTRADA`, `TIPO_SAIDA`
- Produces: new private method `_calcular_fechamento(movimentos)` returning dict com `entrada_dinheiro`, `saida_dinheiro`, ... `saldo`

- [ ] **Step 1: Write failing test** — verify deduplicated helper returns same result as manual loop for daily closing
```python
def test_fechamento_diario_retorna_saldo_correto(mock_repo):
    from src.services.caixa_service import CaixaService
    service = CaixaService(mock_repo)
    movimentos = [
        {"id": "m1", "data": "2026-01-01T10:00:00", "tipo": "entrada", "valor": 100.0, "forma_pagamento": "dinheiro"},
        {"id": "m2", "data": "2026-01-01T11:00:00", "tipo": "saida", "valor": 30.0, "forma_pagamento": "pix"},
    ]
    result = service._calcular_fechamento(movimentos, "2026-01-01")
    assert result["entrada_dinheiro"] == 100.0
    assert result["saida_pix"] == 30.0
    assert result["saldo"] == 70.0
```
- [ ] **Step 2: Run test to verify it fails**
Run: `pytest tests/unitarios/test_caixa_service.py::test_fechamento_diario_retorna_saldo_correto -v`
Expected: FAIL (`_calcular_fechamento` not defined)

- [ ] **Step 3: Implement `_calcular_fechamento` in `src/services/caixa_service.py`**
Extract loop from `fazer_fechamento_diario` and `fazer_fechamento_mensal` into:
```python
def _calcular_fechamento(self, movimentos: List[dict], data_ref: str) -> dict:
    ...
```
Refactor both public methods to call `_calcular_fechamento`.

- [ ] **Step 4: Run test to verify it passes**
Run: `pytest tests/unitarios/test_caixa_service.py::test_fechamento_diario_retorna_saldo_correto -v`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add src/services/caixa_service.py tests/unitarios/test_caixa_service.py
git commit -m "refactor: deduplicate caixa closing logic into _calcular_fechamento"
```

---

### Task 3: Standardize error handling across services

**Files:**
- Modify: `src/services/caixa_service.py`, `src/services/produto_service.py`, `src/services/relatorio_service.py`, `src/services/compra_service.py`, `src/services/venda_service.py`, `src/services/producao_service.py`, `src/services/estoque_service.py`
- Test: each module's test file

**Interfaces:**
- Consumes: existing repo methods
- Produces: consistent behavior — methods return valid objects or raise `HTTPException(status_code=404)` / `HTTPException(status_code=422)` instead of returning `None` silently

- [ ] **Step 1: Write failing tests** — add tests for missing resource handling
```python
def test_buscar_por_id_inexistente_raise(mock_repo):
    from src.services.produto_service import ProdutoService
    service = ProdutoService(mock_repo)
    with pytest.raises(HTTPException) as exc:
        service.buscar_por_id("inexistente")
    assert exc.value.status_code == 404
```
- [ ] **Step 2: Run test to verify it fails**
Run: `pytest tests/unitarios/test_produto_service.py::test_buscar_por_id_inexistente_raise -v`
Expected: FAIL (no exception, returns None)

- [ ] **Step 3: Update service methods**
In each service, replace `return None` paths with `raise HTTPException(status_code=404, detail="<recurso> não encontrado")`. Keep `Optional` returns only where the API already handles 404 in routes (caixa listar_movimentos).

- [ ] **Step 4: Run all service tests**
Run: `pytest tests/unitarios/ -q`
Expected: all PASS

- [ ] **Step 5: Commit**
```bash
git add src/services/ tests/unitarios/
git commit -m "refactor: standardize 404 handling across services"
```

---

### Task 4: Add edge-case tests (empty data, malformed dates, invalid values)

**Files:**
- Test: `tests/unitarios/`, `tests/integrados/`

**Interfaces:**
- Consumes: existing test fixtures
- Produces: new test cases covering Review Focus items

- [ ] **Step 1: Write failing tests**
```python
def test_fechamento_sem_movimentos(mock_repo):
    from src.services.caixa_service import CaixaService
    service = CaixaService(mock_repo)
    result = service.fazer_fechamento_diario("2026-01-01")
    assert result.saldo == 0
    assert result.total_entradas == 0
    assert result.total_saidas == 0

def test_fechamento_data_malformada(mock_repo):
    mock_repo.listar.return_value = [{"id": "m1", "data": "not-a-date", "tipo": "entrada", "valor": 10}]
    from src.services.caixa_service import CaixaService
    service = CaixaService(mock_repo)
    with pytest.raises(ValueError):
        service.fazer_fechamento_diario("2026-01-01")
```
- [ ] **Step 2: Run tests to verify they fail**
Run: `pytest tests/unitarios/test_caixa_service.py::test_fechamento_sem_movimentos tests/unitarios/test_caixa_service.py::test_fechamento_data_malformada -v`
Expected: FAIL

- [ ] **Step 3: Implement fixes** (if needed for malformed dates) or mark expected behavior
Ensure `fazer_fechamento_diario` handles empty list (returns zeros) and malformed data raises `ValueError`.

- [ ] **Step 4: Run tests to verify they pass**
Run: `pytest tests/unitarios/test_caixa_service.py -v`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add tests/
git commit -m "test: add edge cases for empty data and malformed dates"
```
