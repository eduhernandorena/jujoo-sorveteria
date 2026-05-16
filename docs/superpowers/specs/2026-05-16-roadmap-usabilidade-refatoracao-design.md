# Roadmap de Usabilidade e Refatoracao Gradual

Data: 2026-05-16

## Contexto

O Jujoo Sorveteria ja cobre o ciclo operacional principal: produtos, receitas, estoque, producao, vendas, compras, caixa, relatorios, mocks de pagamento/NFC-e e monitoramento. A arquitetura backend esta separada em rotas, servicos, modelos e repositorios JSON. O frontend, porem, esta concentrado em `frontend.html`, com HTML, CSS, estado de tela, chamadas `fetch` e renderizacao no mesmo arquivo.

Esse formato permitiu entregar rapido, mas agora dificulta evoluir com seguranca. O objetivo do roadmap e melhorar usabilidade e recursos em fases, sem interromper a operacao atual nem iniciar uma reescrita completa de producao.

## Decisoes Aprovadas

- Horizonte: roadmap incremental de 1 a 3 meses.
- Escopo de produto: operacao completa, atendendo balcao, cozinha/estoque e dono/gestor.
- Limite tecnico: refatorar gradualmente, mantendo FastAPI e preparando o frontend para crescer.
- Dor prioritaria: manutencao tecnica do frontend unico.
- Abordagem escolhida: separar o frontend por modulos, migrando telas e fluxos em etapas.

## Objetivos

1. Reduzir o risco de evoluir a interface.
2. Preservar os endpoints e regras de negocio existentes no backend.
3. Criar uma base frontend organizada por paginas, componentes, cliente API e estado de tela.
4. Melhorar fluxos operacionais depois que a base modular existir.
5. Preparar o caminho para PostgreSQL, autenticacao e perfis sem trazer essa complexidade para a primeira fase.

## Nao Objetivos

- Migrar imediatamente de JSON para banco relacional.
- Implementar autenticacao, autorizacao ou multiusuario real na primeira fase.
- Reescrever regras de negocio que ja funcionam no backend.
- Substituir todos os fluxos de uma vez.
- Transformar o projeto em plataforma de producao antes de estabilizar a experiencia atual.

## Arquitetura Proposta

Criar uma aplicacao frontend em `frontend/`, com build separado e integracao ao FastAPI. O FastAPI continua servindo a aplicacao e mantendo os endpoints em `/api`.

Estrutura conceitual:

```text
frontend/
  src/
    api/
      client.*
      produtos.*
      estoque.*
      vendas.*
      producao.*
      compras.*
      caixa.*
      relatorios.*
    components/
      Button.*
      Field.*
      Alert.*
      Card.*
      Table.*
      EmptyState.*
      LoadingState.*
    pages/
      HojeNaLoja.*
      Balcao.*
      Producao.*
      EstoqueCompras.*
      Gestao.*
    state/
      appState.*
      domainCaches.*
    layout/
      AppShell.*
      Navigation.*
```

O `frontend.html` atual permanece como referencia de paridade durante a migracao. Novas funcionalidades relevantes devem entrar na base modular depois que ela existir.

## Navegacao Proposta

A navegacao deve evoluir de modulos tecnicos para areas de trabalho orientadas a intencao:

- **Hoje na loja**: resumo operacional, vendas do dia, saldo de caixa, producao do dia e alertas.
- **Balcao**: venda rapida, busca de produtos, carrinho, pagamento e NFC-e.
- **Producao**: receitas, lotes, previa de consumo, estoque insuficiente e historico do dia.
- **Estoque e Compras**: insumos, minimos, reposicao, compras e fornecedores.
- **Gestao**: relatorios, lucratividade, fechamento, indicadores e tendencias.

Na fase 1, essa navegacao pode ser entregue com paridade funcional simples. Na fase 2, cada area passa a ter fluxos redesenhados.

## Fase 1: Base Frontend Modular

Entregas:

- Criar projeto frontend modular com build local.
- Configurar integracao de build/arquivos estaticos com FastAPI.
- Implementar cliente API centralizado:
  - URL base unica;
  - parsing consistente de JSON;
  - tratamento padrao de erros HTTP;
  - funcoes por dominio, evitando `fetch` espalhado.
- Criar componentes compartilhados:
  - botoes;
  - campos;
  - cards;
  - tabelas;
  - alertas;
  - estados vazios;
  - estados de carregamento.
- Migrar telas atuais com paridade funcional suficiente:
  - dashboard;
  - produtos/receitas/producao rapida;
  - estoque;
  - vendas;
  - compras;
  - caixa;
  - relatorios.
- Manter `frontend.html` ate a nova interface cobrir os fluxos principais.
- Adicionar verificacao automatizada minima para build e smoke de telas principais.

Resultado esperado: o produto continua fazendo o que faz hoje, mas passa a ter uma base de UI mais facil de manter, testar e evoluir.

## Fase 2: Fluxos Operacionais

Entregas:

- **Balcao**:
  - venda rapida com busca de produto;
  - carrinho;
  - totais em tempo real;
  - forma de pagamento clara;
  - feedback de pagamento/NFC-e.
- **Producao**:
  - previa de consumo antes de confirmar;
  - alerta de estoque insuficiente;
  - uso direto da receita padrao;
  - historico do dia mais visivel.
- **Estoque e Compras**:
  - busca e filtros;
  - destaque de itens abaixo do minimo;
  - sugestao simples de reposicao baseada no minimo;
  - compras com contexto do saldo atual.
- **Caixa**:
  - saldo do dia;
  - movimentos recentes;
  - fechamento diario mais guiado;
  - mensagens claras quando houver erro.

Resultado esperado: menos cliques, menos erro operacional e telas mais orientadas a acao.

## Fase 3: Gestao e Preparacao Tecnica

Entregas:

- Relatorios com filtros de periodo.
- Indicadores comparativos de dia, semana e mes.
- Alertas acionaveis no dashboard.
- Revisao de contratos de API para consistencia de erros, datas e respostas.
- Plano tecnico para PostgreSQL:
  - entidades;
  - migracao de JSON;
  - backups;
  - estrategia de compatibilidade.
- Plano tecnico para autenticacao e perfis:
  - dono/gestor;
  - atendente;
  - cozinha;
  - permissoes por area.

Resultado esperado: o dono consegue decidir melhor e a base fica pronta para futuras mudancas estruturais.

## Fluxo de Dados

1. A pagina chama uma funcao de dominio do cliente API, por exemplo `registrarVenda`.
2. O cliente API chama o endpoint atual em `/api`.
3. O backend executa a regra de negocio nos servicos existentes.
4. O cliente API normaliza sucesso ou erro.
5. A pagina atualiza estado local, cache de dominio e feedback visual.

As regras de negocio continuam no backend. O frontend deve validar entradas para orientar o usuario, mas nao deve substituir validacoes do servidor.

## Tratamento de Erros e Estados

- Erros aparecem perto da acao que falhou.
- Mensagens do backend devem ser preservadas quando forem claras.
- Botao em processamento deve evitar duplo envio.
- Tabelas e cards devem ter estados de carregamento.
- Telas sem dados devem explicar o proximo passo operacional.
- Falhas de pagamento/NFC-e mock devem ser visiveis no fluxo de venda.
- Estoque insuficiente deve aparecer antes da confirmacao quando o frontend tiver dados suficientes e tambem ser validado pelo backend.

## Testes e Verificacao

Backend:

- Manter `pytest -q`.
- Ampliar testes quando regras de negocio mudarem.

Frontend:

- Fase 1 deve ter verificacao de build.
- Adicionar smoke tests para rotas ou telas principais quando a stack permitir.
- Fluxos redesenhados na fase 2 devem cobrir:
  - venda com pagamento mock;
  - falha de pagamento/NFC-e mock;
  - producao com estoque suficiente;
  - producao com estoque insuficiente;
  - compra atualizando estoque;
  - caixa com fechamento diario.

## Riscos

- Introduzir stack frontend pesada demais para o tamanho do projeto.
- Migrar telas sem manter paridade funcional.
- Duplicar regra de negocio no frontend.
- Expandir escopo para PostgreSQL/autenticacao antes de estabilizar a base modular.
- Quebrar o deploy simples atual.

## Mitigacoes

- Escolher uma stack enxuta e compativel com o deploy FastAPI.
- Migrar por fluxo, mantendo o `frontend.html` como referencia temporaria.
- Centralizar chamadas no cliente API e regras no backend.
- Manter uma checklist de paridade por tela.
- Rodar build frontend e `pytest -q` antes de considerar uma fase concluida.

## Criterios de Aceite

Fase 1:

- Aplicacao frontend modular roda localmente.
- FastAPI serve o novo frontend ou aponta para os arquivos gerados.
- Fluxos atuais principais seguem acessiveis.
- `fetch` direto nao fica espalhado pelas paginas migradas.
- Erros e loading seguem um padrao unico.
- Build frontend e testes backend passam.

Fase 2:

- Venda rapida permite registrar venda com menos passos que a tela atual.
- Producao mostra consumo e risco de estoque antes da confirmacao.
- Estoque e compras ajudam a decidir reposicao.
- Caixa mostra contexto do dia e fechamento guiado.

Fase 3:

- Relatorios aceitam filtros de periodo.
- Dashboard exibe alertas acionaveis.
- Existe plano documentado para PostgreSQL e autenticacao.

## Proxima Etapa

Depois da aprovacao desta spec, o proximo passo e criar um plano de implementacao detalhado, com ordem de migracao, escolha de stack frontend, arquivos a criar, estrategia de build e verificacoes por fase.
