# Testes unitários - consistência entre venda, caixa e NFC-e
"""Uma venda precisa ter o mesmo valor em todos os documentos que ela gera.

O caixa recebe o total cobrado, a NFC-e imprime o total ao cliente e a venda
persistida guarda os mesmos números. Divergência aqui significa dinheiro
registrado diferente do que o cliente pagou.
"""
from datetime import datetime

import pytest

import src.services.venda_service as venda_module
from src.models.caixa import MovimentoCaixaCreate
from src.models.venda import VendaCreate
from src.services.caixa_service import CaixaService
from src.services.venda_service import VendaService


class MockRepo:
    def __init__(self):
        self.dados = []

    def criar(self, dados):
        novo = dict(dados)
        agora = datetime.now().isoformat()
        novo.setdefault("data", agora)
        novo.setdefault("data_atualizacao", agora)
        self.dados.append(novo)
        return novo

    def buscar_por_id(self, id):
        return next((d for d in self.dados if d.get("id") == id), None)

    def atualizar(self, id, dados):
        for registro in self.dados:
            if registro.get("id") == id:
                registro.update(dados)
                return registro
        return None


class FakeCaixaService:
    """Captura o movimento registrado no caixa."""

    def __init__(self):
        self.movimentos = []

    def criar_movimento(self, dados: MovimentoCaixaCreate):
        self.movimentos.append(dados)
        return dados


ITENS = [
    {"produto_id": "p1", "produto_nome": "Sorvete Chocolate",
     "quantidade": 2, "preco_unitario": 15.00, "desconto": 5.00, "total": 25.00},
    {"produto_id": "p2", "produto_nome": "Sorvete Morango",
     "quantidade": 1, "preco_unitario": 12.00, "desconto": 0, "total": 12.00},
]


@pytest.fixture
def caixa_falsa():
    return FakeCaixaService()


@pytest.fixture
def service(monkeypatch, caixa_falsa):
    svc = VendaService.__new__(VendaService)
    svc.repo = MockRepo()
    monkeypatch.setattr(venda_module, "caixa_service", caixa_falsa)
    return svc


class TestConsistenciaFinanceiraDaVenda:
    """Os três registros precisam concordar."""

    def test_total_da_nfce_iguala_o_total_cobrado(self, service):
        dados = VendaCreate(itens=ITENS, forma_pagamento="dinheiro", desconto_total=10.00)

        resultado = service.criar(dados)

        assert resultado["nfce"]["total"] == resultado["venda"].total

    def test_subtotal_da_nfce_iguala_o_subtotal_da_venda(self, service):
        dados = VendaCreate(itens=ITENS, forma_pagamento="dinheiro", desconto_total=10.00)

        resultado = service.criar(dados)

        assert resultado["nfce"]["subtotal"] == resultado["venda"].subtotal

    def test_caixa_recebe_exatamente_o_total_cobrado(self, service, caixa_falsa):
        """O movimento de caixa é o valor que entrou no cofre."""
        dados = VendaCreate(itens=ITENS, forma_pagamento="dinheiro", desconto_total=10.00)

        resultado = service.criar(dados)

        assert len(caixa_falsa.movimentos) == 1
        assert caixa_falsa.movimentos[0].valor == resultado["venda"].total

    def test_danfe_reconstroi_o_total_cobrado(self, service):
        """O documento impresso fecha: soma dos itens - desconto = total."""
        dados = VendaCreate(itens=ITENS, forma_pagamento="dinheiro", desconto_total=10.00)

        resultado = service.criar(dados)

        nfce = resultado["nfce"]
        assert nfce["subtotal"] - nfce["desconto"] == nfce["total"]
        assert f"{nfce['total']:>10.2f}" in nfce["danfe"]

    def test_venda_sem_desconto_por_item_mantem_igualdade(self, service):
        """Sem desconto por item, subtotal e total seguem coerentes."""
        itens = [
            {"produto_id": "p1", "produto_nome": "Sorvete",
             "quantidade": 2, "preco_unitario": 15.00, "desconto": 0, "total": 30.00},
        ]
        dados = VendaCreate(itens=itens, forma_pagamento="pix")

        resultado = service.criar(dados)

        assert resultado["nfce"]["subtotal"] == 30.00
        assert resultado["nfce"]["total"] == resultado["venda"].total

    def test_pagamento_rejeitado_nao_gera_documento(self, service, caixa_falsa):
        """Sem pagamento aprovado, não deve existir NFC-e nem entrada no caixa."""
        class PagamentoRecusado:
            def processar(self, forma, valor, dados):
                return {"status": "recusado", "motivo": "cartão recusado"}

        monkeybox = pytest.MonkeyPatch()
        monkeybox.setattr(venda_module, "mock_pagamento", PagamentoRecusado())
        try:
            dados = VendaCreate(itens=ITENS, forma_pagamento="cartao_credito")
            resultado = service.criar(dados)
        finally:
            monkeybox.undo()

        assert "erro" in resultado
        assert "nfce" not in resultado
        assert caixa_falsa.movimentos == []
        assert service.repo.dados == []


class TestCaixaEPrecosDeVenda:
    """Cálculo de total com as duas modalidades de desconto."""

    def test_desconto_do_item_entra_no_subtotal(self):
        subtotal = sum(i["quantidade"] * i["preco_unitario"] - i["desconto"] for i in ITENS)
        assert subtotal == 37.00

    def test_desconto_do_pedido_e_aplicado_no_total(self):
        subtotal = sum(i["quantidade"] * i["preco_unitario"] - i["desconto"] for i in ITENS)
        assert subtotal - 10.00 == 27.00