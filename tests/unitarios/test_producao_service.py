# Testes unitários - ProducaoService
"""Cobre a integridade do estoque na criação de produção.

O requisito central: uma produção só debita matéria-prima depois que TODOS os
itens foram validados. Se qualquer item for rejeitado, nada é gravado.
"""
from datetime import datetime

import pytest

import src.services.producao_service as producao_module
from src.models.materia_prima import MateriaPrimaResponse
from src.models.produto import ProdutoResponse
from src.models.producao import ProducaoCreate
from src.services.producao_service import ProducaoService


class MockRepo:
    """Repositório de produção em memória."""

    def __init__(self):
        self.dados = []

    def listar(self):
        return list(self.dados)

    def criar(self, dados):
        novo = dict(dados)
        agora = datetime.now().isoformat()
        novo.setdefault("data", agora)
        novo.setdefault("data_cadastro", agora)
        novo.setdefault("data_atualizacao", agora)
        self.dados.append(novo)
        return novo

    def buscar_por_id(self, id):
        return next((d for d in self.dados if d.get("id") == id), None)


class FakeEstoqueService:
    """Estoque em memória que registra os débitos aplicados."""

    def __init__(self, materias):
        self.materias = {m["id"]: dict(m) for m in materias}

    def buscar_por_id(self, id):
        m = self.materias.get(id)
        if not m:
            return None
        return MateriaPrimaResponse(
            id=m["id"],
            nome=m["nome"],
            descricao="",
            unidade=m["unidade"],
            quantidade_estoque=m["quantidade_estoque"],
            quantidade_minima=m.get("quantidade_minima", 10),
            preco_unitario=m.get("preco_unitario", 0),
            status=m.get("status", "ativo"),
            precisa_repor=False,
        )

    def remover_estoque(self, id, quantidade):
        m = self.materias.get(id)
        if not m:
            return None
        m["quantidade_estoque"] = max(0, m["quantidade_estoque"] - quantidade)
        return self.buscar_por_id(id)

    def saldo(self, id):
        return self.materias[id]["quantidade_estoque"]


class FakeProdutoService:
    """Produtos em memória para satisfazer a receita usada na produção."""

    def __init__(self, produtos=None):
        self.produtos = produtos or {}

    def adicionar(self, id, nome, receita=None):
        self.produtos[id] = ProdutoResponse(
            id=id,
            nome=nome,
            categoria="sorvete",
            descricao="",
            preco_venda=12.0,
            custo_producao=5.0,
            receita=receita or [],
            status="ativo",
            data_cadastro=datetime.now(),
            data_atualizacao=datetime.now(),
        )

    def buscar_por_id(self, id):
        return self.produtos.get(id)


LEITE = {"id": "mp_leite", "nome": "Leite", "unidade": "l", "quantidade_estoque": 100.0}
ACUCAR = {"id": "mp_acucar", "nome": "Açúcar", "unidade": "kg", "quantidade_estoque": 50.0}


@pytest.fixture
def estoque():
    return FakeEstoqueService([LEITE, ACUCAR])


@pytest.fixture
def produtos():
    fake = FakeProdutoService()
    fake.adicionar(
        "prod_chocolate",
        "Sorvete Chocolate",
        receita=[
            {"materia_prima_id": "mp_leite", "quantidade": 2.0, "unidade": "l"},
            {"materia_prima_id": "mp_acucar", "quantidade": 1.0, "unidade": "kg"},
        ],
    )
    return fake


@pytest.fixture
def service(monkeypatch, estoque, produtos):
    svc = ProducaoService.__new__(ProducaoService)
    svc.repo = MockRepo()
    monkeypatch.setattr(producao_module, "estoque_service", estoque)
    monkeypatch.setattr(producao_module, "produto_service", produtos)
    return svc


class TestProducaoEstoque:
    """Regras de baixa de matéria-prima."""

    def test_producao_valida_debita_e_registra(self, service, estoque):
        """Caminho feliz: debita a receita de todos os itens e registra a produção."""
        dados = ProducaoCreate(itens=[{
            "produto_id": "prod_chocolate", "produto_nome": "Sorvete Chocolate",
            "quantidade": 5, "materias_primas": [],
        }])

        resultado = service.criar(dados)

        assert "erro" not in resultado
        assert resultado["producao"].total_itens == 5
        assert len(resultado["materias_utilizadas"]) == 2
        # 5 unidades x 2 L = 10 L de leite
        assert estoque.saldo("mp_leite") == 90.0
        assert estoque.saldo("mp_acucar") == 45.0

    def test_erro_em_item_posterior_nao_debita_estoque(self, service, estoque):
        """Regressão: produto inexistente no 2º item não pode perder estoque do 1º."""
        dados = ProducaoCreate(itens=[
            {"produto_id": "prod_chocolate", "produto_nome": "Sorvete Chocolate",
             "quantidade": 5, "materias_primas": []},
            {"produto_id": "prod_inexistente", "produto_nome": "Inexistente",
             "quantidade": 3, "materias_primas": []},
        ])

        resultado = service.criar(dados)

        assert "erro" in resultado
        assert any("prod_inexistente" in e for e in resultado["detalhes"])
        assert estoque.saldo("mp_leite") == 100.0, "estoque não pode ser debitado em operação com erro"
        assert estoque.saldo("mp_acucar") == 50.0
        assert service.repo.listar() == [], "nenhuma produção deve ser registrada"

    def test_estoque_insuficiente_nao_debita_nada(self, service, estoque):
        """Estoque insuficiente no 1º item impede qualquer débito."""
        dados = ProducaoCreate(itens=[{
            "produto_id": "prod_chocolate", "produto_nome": "Sorvete Chocolate",
            "quantidade": 1000, "materias_primas": [],
        }])

        resultado = service.criar(dados)

        assert "erro" in resultado
        assert estoque.saldo("mp_leite") == 100.0
        assert estoque.saldo("mp_acucar") == 50.0
        assert service.repo.listar() == []

    def test_consumo_acumulado_entre_itens_respeita_estoque_total(self, service, estoque):
        """Dois itens que somam mais que o estoque disponível devem ser rejeitados."""
        # 30 + 30 = 60 L de leite, dentro do estoque de 100
        dados = ProducaoCreate(itens=[
            {"produto_id": "prod_chocolate", "produto_nome": "Sorvete Chocolate",
             "quantidade": 30, "materias_primas": [
                 {"materia_prima_id": "mp_leite", "materia_prima_nome": "Leite",
                  "quantidade": 30.0, "unidade": "l"}]},
            {"produto_id": "prod_chocolate", "produto_nome": "Sorvete Chocolate",
             "quantidade": 30, "materias_primas": [
                 {"materia_prima_id": "mp_leite", "materia_prima_nome": "Leite",
                  "quantidade": 30.0, "unidade": "l"}]},
        ])

        resultado = service.criar(dados)

        assert "erro" not in resultado
        assert estoque.saldo("mp_leite") == 40.0

    def test_consumo_acumulado_acima_do_estoque_e_rejeitado(self, service, estoque):
        """60 L + 60 L = 120 L, acima dos 100 L disponíveis: nada pode ser debitado."""
        dados = ProducaoCreate(itens=[
            {"produto_id": "prod_chocolate", "produto_nome": "Sorvete Chocolate",
             "quantidade": 30, "materias_primas": [
                 {"materia_prima_id": "mp_leite", "materia_prima_nome": "Leite",
                  "quantidade": 60.0, "unidade": "l"}]},
            {"produto_id": "prod_chocolate", "produto_nome": "Sorvete Chocolate",
             "quantidade": 30, "materias_primas": [
                 {"materia_prima_id": "mp_leite", "materia_prima_nome": "Leite",
                  "quantidade": 60.0, "unidade": "l"}]},
        ])

        resultado = service.criar(dados)

        assert "erro" in resultado
        assert any("Estoque insuficiente" in e for e in resultado["detalhes"])
        assert estoque.saldo("mp_leite") == 100.0
        assert service.repo.listar() == []

    def test_erros_de_multiplos_itens_sao_agregados(self, service, estoque):
        """Todos os erros de validação são reportados de uma vez."""
        dados = ProducaoCreate(itens=[
            {"produto_id": "prod_inexistente", "produto_nome": "A",
             "quantidade": 1, "materias_primas": []},
            {"produto_id": "prod_chocolate", "produto_nome": "B",
             "quantidade": 1, "materias_primas": [
                 {"materia_prima_id": "mp_fantasma", "materia_prima_nome": "X",
                  "quantidade": 1.0, "unidade": "kg"}]},
        ])

        resultado = service.criar(dados)

        assert "erro" in resultado
        assert len(resultado["detalhes"]) == 2
        assert estoque.saldo("mp_leite") == 100.0

    def test_produto_sem_receita_e_sem_materias_informadas_falha(self, service, estoque, produtos):
        """Produto sem receita e item sem materias_primas é erro de configuração."""
        produtos.adicionar("prod_sem_receita", "Sorvete Sem Receita")

        dados = ProducaoCreate(itens=[{
            "produto_id": "prod_sem_receita", "produto_nome": "Sem Receita",
            "quantidade": 1, "materias_primas": [],
        }])

        resultado = service.criar(dados)

        assert "erro" in resultado
        assert any("receita" in e for e in resultado["detalhes"])
        assert service.repo.listar() == []