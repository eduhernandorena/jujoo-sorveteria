# Testes unitários - leitura de registros com data corrompida
"""Garante que listagens com filtro de data não estouram erro de framework.

Cada serviço filtra por `data` chamando datetime.fromisoformat direto sobre o
JSON. Um registro corrompido hoje resulta em pydantic.ValidationError
(herdeira de ValueError), que a API reporta como 500. Os serviços devem levantar
o erro de domínio `ValueError` de parse_data_movimento, nomeando o registro.
"""
from datetime import datetime

import pytest

from src.services.compra_service import CompraService
from src.services.producao_service import ProducaoService
from src.services.venda_service import VendaService


class MockRepo:
    """Repositório somente-leitura em memória."""

    def __init__(self, dados):
        self.dados = list(dados)

    def listar(self):
        return list(self.dados)


def _venda(data):
    return {
        "id": "venda_1", "data": data, "itens": [], "subtotal": 10.0,
        "desconto_total": 0, "total": 10.0, "forma_pagamento": "dinheiro",
        "status": "ativo", "nfce_id": None, "observacoes": "",
    }


def _compra(data):
    return {
        "id": "compra_1", "data": data, "fornecedor": "Fornecedor X", "itens": [],
        "subtotal": 20.0, "desconto": 0, "total": 20.0,
        "forma_pagamento": "dinheiro", "status": "ativo", "observacoes": "",
    }


def _producao(data):
    return {
        "id": "prod_1", "data": data, "itens": [], "total_itens": 5,
        "status": "ativo", "observacoes": "",
    }


SERVICOS = [
    (VendaService, _venda, "VendaService"),
    (CompraService, _compra, "CompraService"),
    (ProducaoService, _producao, "ProducaoService"),
]


class TestListagemComDataInvalida:
    """Registro corrompido deve virar erro de domínio, não erro de framework."""

    @pytest.mark.parametrize("classe,montar,nome", SERVICOS)
    def test_data_corrompida_levanta_erro_de_dominio(self, classe, montar, nome):
        """Levanta ValueError explícito, não ValidationError do pydantic."""
        service = classe.__new__(classe)
        service.repo = MockRepo([montar("data-quebrada")])

        with pytest.raises(ValueError, match="Data inválida em registro") as exc_info:
            service.listar(data="2026-01-15")

        # type is ValueError (exatamente) distingue o erro de domínio do
        # pydantic.ValidationError, que é subclasse de ValueError.
        assert type(exc_info.value) is ValueError, (
            f"{nome} deve levantar ValueError de domínio, "
            f"veio {type(exc_info.value).__name__}"
        )

    @pytest.mark.parametrize("classe,montar,nome", SERVICOS)
    def test_mensagem_do_erro_nomeia_o_registro(self, classe, montar, nome):
        """A mensagem precisa apontar qual registro está corrompido."""
        service = classe.__new__(classe)
        service.repo = MockRepo([montar("data-quebrada")])

        with pytest.raises(ValueError, match="data-quebrada"):
            service.listar(data="2026-01-15")

    @pytest.mark.parametrize("classe,montar,nome", SERVICOS)
    def test_sem_filtro_data_corrompida_levanta_erro_de_dominio(self, classe, montar, nome):
        """Sem filtro, a data chega ao modelo e viraria 500: também é erro de domínio."""
        service = classe.__new__(classe)
        service.repo = MockRepo([montar("data-quebrada")])

        with pytest.raises(ValueError, match="Data inválida em registro") as exc_info:
            service.listar()

        assert type(exc_info.value) is ValueError, (
            f"{nome} deve levantar ValueError de domínio, "
            f"veio {type(exc_info.value).__name__}"
        )

    @pytest.mark.parametrize("classe,montar,nome", SERVICOS)
    def test_registro_sem_data_levanta_erro_de_dominio(self, classe, montar, nome):
        """Registro sem data é tão corrompido quanto data ilegível."""
        service = classe.__new__(classe)
        registro = montar(datetime.now().isoformat())
        registro["data"] = ""
        service.repo = MockRepo([registro])

        with pytest.raises(ValueError, match="sem data informada") as exc_info:
            service.listar(data="2026-01-15")

        assert type(exc_info.value) is ValueError

    @pytest.mark.parametrize("classe,montar,nome", SERVICOS)
    def test_data_valida_continua_filtrando(self, classe, montar, nome):
        """Registros íntegros seguem filtrados por data normalmente."""
        service = classe.__new__(classe)
        service.repo = MockRepo([
            montar("2026-01-15T10:00:00"),
            montar("2026-02-20T10:00:00"),
        ])

        resultado = service.listar(data="2026-01-15")

        assert len(resultado) == 1
        assert resultado[0].id.endswith("_1")