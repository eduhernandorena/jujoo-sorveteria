# Testes unitários - RelatorioService (filtro de período)
"""Relatórios com filtro de período (data_inicio / data_fim).

As vendas e compras chegam como modelos Pydantic, ou seja, `venda.data` já é
um datetime. Passá-lo para datetime.fromisoformat (que exige str) quebrava
qualquer relatório com filtro de período.
"""
from datetime import datetime

import pytest

import src.services.relatorio_service as relatorio_module
from src.models.compra import CompraResponse
from src.models.venda import VendaResponse
from src.services.relatorio_service import RelatorioService


def _venda(id, data, total=100.0):
    return VendaResponse(
        id=id, data=data, itens=[], subtotal=total, desconto_total=0.0,
        total=total, forma_pagamento="dinheiro", status="ativo",
        nfce_id=None, observacoes="",
    )


def _compra(id, data, total=50.0):
    return CompraResponse(
        id=id, data=data, fornecedor="Fornecedor X", itens=[], subtotal=total,
        desconto=0.0, total=total, forma_pagamento="dinheiro",
        status="ativo", observacoes="",
    )


class FakeVendaService:
    def __init__(self, vendas):
        self.vendas = vendas

    def listar(self, data=None):
        return list(self.vendas)


class FakeCompraService:
    def __init__(self, compras):
        self.compras = compras

    def listar(self, data=None):
        return list(self.compras)


JAN = datetime(2026, 1, 15)
FEV = datetime(2026, 2, 20)
MAR = datetime(2026, 3, 25)


@pytest.fixture
def service(monkeypatch):
    svc = RelatorioService()
    monkeypatch.setattr(
        relatorio_module, "venda_service",
        FakeVendaService([_venda("v_jan", JAN), _venda("v_fev", FEV), _venda("v_mar", MAR)]),
    )
    monkeypatch.setattr(
        relatorio_module, "compra_service",
        FakeCompraService([_compra("c_jan", JAN), _compra("c_mar", MAR)]),
    )
    return svc


class TestRelatorioComPeriodo:
    """Filtro de período por data."""

    def test_relatorio_vendas_com_periodo_nao_quebra(self, service):
        """Regressão: fromisoformat recebia datetime e levantava TypeError."""
        resultado = service.relatorio_vendas(data_inicio="2026-01-01", data_fim="2026-12-31")
        assert resultado["resumo"]["quantidade_vendas"] == 3

    def test_relatorio_vendas_filtra_por_periodo(self, service):
        """Somente vendas dentro da janela entram no relatório."""
        resultado = service.relatorio_vendas(data_inicio="2026-01-01", data_fim="2026-02-28")
        assert resultado["resumo"]["quantidade_vendas"] == 2
        assert resultado["resumo"]["total_vendido"] == 200.0
        assert [v["id"] for v in resultado["vendas"]] == ["v_jan", "v_fev"]

    def test_relatorio_vendas_apenas_data_inicio(self, service):
        """data_inicio isolado seleciona a partir da data informada."""
        resultado = service.relatorio_vendas(data_inicio="2026-02-01")
        assert resultado["resumo"]["quantidade_vendas"] == 2

    def test_relatorio_vendas_apenas_data_fim(self, service):
        """data_fim isolado seleciona até a data informada (inclusivo)."""
        resultado = service.relatorio_vendas(data_fim="2026-01-31")
        assert resultado["resumo"]["quantidade_vendas"] == 1
        assert resultado["vendas"][0]["id"] == "v_jan"

    def test_relatorio_vendas_periodo_vazio(self, service):
        """Janela sem vendas não quebra nem divide por zero."""
        resultado = service.relatorio_vendas(data_inicio="2020-01-01", data_fim="2020-01-02")
        assert resultado["resumo"]["quantidade_vendas"] == 0
        assert resultado["resumo"]["ticket_medio"] == 0
        assert resultado["vendas"] == []

    def test_relatorio_compras_com_periodo_nao_quebra(self, service):
        """Regressão para compras: mesmo caminho de código das vendas."""
        resultado = service.relatorio_compras(data_inicio="2026-01-01", data_fim="2026-12-31")
        assert resultado["resumo"]["quantidade_compras"] == 2

    def test_relatorio_compras_filtra_por_periodo(self, service):
        """Compras de março ficam fora da janela de janeiro."""
        resultado = service.relatorio_compras(data_inicio="2026-01-01", data_fim="2026-01-31")
        assert resultado["resumo"]["quantidade_compras"] == 1
        assert resultado["compras"][0]["id"] == "c_jan"

    def test_relatorio_lucratividade_com_periodo_nao_quebra(self, service):
        """Lucratividade delega aos dois relatórios: propaga a correção."""
        resultado = service.relatorio_lucratividade(data_inicio="2026-01-01", data_fim="2026-12-31")
        assert resultado["resumo"]["receita_vendas"] == 300.0
        assert resultado["resumo"]["custo_mercadorias"] == 100.0
        assert resultado["resumo"]["lucro_bruto"] == 200.0