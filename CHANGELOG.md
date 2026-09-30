# Changelog

Todas as mudanças relevantes do projeto **Jujoo Sorveteria**.

Este arquivo foi consolidado a partir do histórico de commits do repositório.

## [1.4.0] - 2026-09-30

Correções de integridade de dados descobertas em revisão extensiva de código e testes.

### Fixed
- **Perda de matéria-prima em produção**: `ProducaoService.criar` debitava o estoque item a item enquanto validava. Um erro em item posterior devolvia HTTP 400 mas mantinha as baixas anteriores — o cliente recebia erro, nenhuma produção era registrada e o estoque sumia. Agora o lote inteiro é validado antes da primeira baixa, com a demanda de cada matéria-prima acumulada entre itens para rejeitar consumo acima do saldo disponível.
- **NFC-e com conta quebrada**: `MockNFCe.emitir` ignorava o desconto por item, então uma venda de 2xR$ 15 com R$ 5 de desconto gerava documento com subtotal R$ 30 contra R$ 25 da venda. O DANFE impresso exibia `30.00 - 10.00 = 15.00`, equação que não fecha, e ICMS/PIS/COFINS eram tributados sobre a base inflada. Subtotal e total passaram a ser derivados dos itens, na mesma conta da venda.
- **Datas corrompidas viravam HTTP 500**: filtro por data em vendas, compras, produção e caixa chamava `datetime.fromisoformat` direto sobre o JSON e estourava erro de framework. Registros com data ilegível ou ausente agora levantam erro de domínio nomeando o registro.
- **Relatórios com período devolviam HTTP 500**: `relatorio_vendas`, `relatorio_compras` e `relatorio_lucratividade` aplicavam `fromisoformat` sobre um `datetime` já convertido.

### Fixed
- **Exemplos ausentes no `/docs`**: os blocos `json_schema_extra` estavam declarados nos modelos base (`Venda`, `Compra`, `Producao`, `MateriaPrima`, `MovimentoCaixa`), que nenhuma rota publica — a API serve os schemas `*Response`. O Swagger mostrava campos vazios enquanto o exemplo existia em código morto. Os exemplos foram movidos para os modelos de resposta e ajustados aos campos reais (`precisa_repor` em vez de `data_cadastro`, `observacoes`/`nfce_id` em `VendaResponse`).
- **Artefatos de build e runtime versionados**: 52 arquivos `.pyc` foram commitados antes de o `.gitignore` listá-los, e regra de ignore não alcança caminho já rastreado. eles reapareciam como modificados a cada execução e faziam `git stash` falhar em silêncio por conflito. `src/logs/jujoo.log`, que muda a cada requisição da API, também saiu do rastreamento.

### Changed
- Inicialização e encerramento da API migrados de `@app.on_event` (deprecado) para `lifespan`.
- Lógica de fechamento do caixa deduplicada em `_calcular_fechamento`, compartilhada pelo fechamento diário e mensal.
- Os 6 modelos Pydantic migraram de `class Config` para `ConfigDict`, eliminando todos os avisos de depreciação.
- Persistência isolada em testes: `JUJOO_DATA_DIR` e `JUJOO_LOGS_DIR` redirecionam a suíte para diretório temporário, e `src/data/*.json` deixa de ser reescrito a cada execução de `pytest`.

### Added
- 103 testes cobrindo rollback de estoque, consistência financeira da venda e NFC-e, datas corrompidas, fechamento de caixa, lifespan da API, registros corrompidos, isolamento de dados, exemplos publicados no OpenAPI e higiene do versionamento.

### Commits
- `0f09f11` - chore: untrack build and runtime artifacts
- `0135d44` - fix: publish JSON examples on the schemas /docs actually serves
- `3628170` - fix: derive NFC-e totals from items instead of a passed total
- `18cb38a` - refactor: migrate model Config to Pydantic v2 ConfigDict
- `531d38e` - test: isolate persistence so the suite stops polluting seed data
- `874363f` - fix: reject corrupted movement dates with a domain error
- `0966d77` - fix: validate all production items before debiting stock
- `8e8a84f` - refactor: deduplicate caixa closing logic into _calcular_fechamento
- `28eba16` - refactor: migrate FastAPI startup/shutdown to lifespan
- `a783b79` - docs: add implementation plan for code improvements

---

## [1.3.0] - 2026-04-26

### Added
- Refinamento visual amplo do `frontend.html`, com melhorias de UI/UX para operação diária.
- Ajustes de acessibilidade e responsividade para melhor uso em mobile, tablet e desktop pequeno.

### Changed
- Evolução da navegação, tipografia, áreas de toque, espaçamentos e distribuição de blocos da interface.
- Ajustes de estados visuais (hover/focus) e legibilidade dos cards de produtos.

### Commits
- `3c4e49e` - style: improve frontend design and accessibility
- `c5578f9` - style: enhance frontend layout and responsiveness

---

## [1.2.0] - 2026-04-26

### Added
- Frontend operacional expandido em `frontend.html` com fluxo integrado de:
  - cadastro/edição de produtos e receita;
  - produção com consumo de matérias-primas;
  - estoque, vendas, compras, caixa e relatórios.
- Configurações de deploy e ambiente:
  - `.env.example`
  - `Dockerfile`
  - `.dockerignore`
- Dados iniciais nos JSONs de `src/data` para uso imediato.

### Changed
- Ajustes de rotas/modelos/serviços para suportar receita no produto e produção baseada em receita.
- Melhorias no repositório de persistência em arquivo (`ArquivoRepositorio`) com campos de data e robustez de gravação.
- Atualização do `README.md` na época para refletir deploy e execução.

### Commits
- `169635d` - feat: add initial product and sales data to JSON files

---

## [1.1.1] - 2026-04-26

### Changed
- Atualização de dependências em `requirements.txt`.

### Commits
- `af65d6e` - as

---

## [1.1.0] - 2026-04-26

### Added
- Primeira versão funcional da API FastAPI com módulos de:
  - produtos;
  - estoque;
  - vendas;
  - compras;
  - produção;
  - caixa;
  - relatórios;
  - monitoramento.
- Estrutura em camadas com `routes`, `services`, `models` e `repositories`.
- Persistência local em JSON dentro de `src/data`.
- Mock de pagamento e emissão de NFC-e.
- Testes unitários e integrados.

### Commits
- `31fded4` - Commit Inicial - Projeto Jujoo

---

## [1.0.0] - 2026-04-26

### Added
- Criação inicial do projeto e documentação base.

### Commits
- `75e0795` - first commit
## Unreleased

- Rodada 4: Documentação e Governança
  - Adicionado guia de QA/CI, CI/Repo governance, migração API entre as Rodadas, e checklist de validação.
  - Criação workflow CI básico (.github/workflows/ci.yml) para execução de testes em PRs e push.
