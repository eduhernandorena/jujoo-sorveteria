# Testes unitários - CaixaService
import pytest

from src.services.caixa_service import CaixaService


class MockRepo:
    """Repositório em memória para isolar os testes do JSON real."""

    def __init__(self, dados=None):
        self.dados = dados or []

    def listar(self):
        return list(self.dados)


def _service_com(dados=None):
    """Cria um CaixaService com repositório em memória.

    Evita usar o arquivo src/data/caixa.json e o grava_id global dos helpers.
    """
    service = CaixaService.__new__(CaixaService)
    service.repo = MockRepo(dados)
    return service


MOVIMENTO_ENTRADA = {
    "id": "mov_1",
    "data": "2026-01-01T10:00:00",
    "tipo": "entrada",
    "valor": 100.0,
    "origem": "venda",
    "descricao": "Venda de sorvete",
    "forma_pagamento": "dinheiro",
}

MOVIMENTO_SAIDA = {
    "id": "mov_2",
    "data": "2026-01-01T11:00:00",
    "tipo": "saida",
    "valor": 30.0,
    "origem": "compra",
    "descricao": "Compra de leite",
    "forma_pagamento": "pix",
}


class TestCalcularFechamento:
    """Testes do agregador compartilhado por fechamento diário e mensal."""

    def test_agrega_entradas_e_saidas_por_forma_de_pagamento(self):
        service = _service_com()

        resultado = service._calcular_fechamento([MOVIMENTO_ENTRADA, MOVIMENTO_SAIDA])

        assert resultado["entrada_dinheiro"] == 100.0
        assert resultado["saida_pix"] == 30.0
        assert resultado["total_entradas"] == 100.0
        assert resultado["total_saidas"] == 30.0
        assert resultado["saldo"] == 70.0

    def test_lista_vazia_retorna_todos_os_totais_zero(self):
        service = _service_com()

        resultado = service._calcular_fechamento([])

        assert resultado["total_entradas"] == 0.0
        assert resultado["total_saidas"] == 0.0
        assert resultado["saldo"] == 0.0

    def test_forma_pagamento_desconhecida_e_ignorada(self):
        """Formas fora da lista de constantes não entram em nenhum total."""
        service = _service_com()
        movimento = {**MOVIMENTO_ENTRADA, "forma_pagamento": "bitcoin"}

        resultado = service._calcular_fechamento([movimento])

        assert resultado["total_entradas"] == 0.0
        assert resultado["saldo"] == 0.0

    def test_sem_forma_pagamento_assume_dinheiro(self):
        service = _service_com()
        movimento = {k: v for k, v in MOVIMENTO_ENTRADA.items() if k != "forma_pagamento"}

        resultado = service._calcular_fechamento([movimento])

        assert resultado["entrada_dinheiro"] == 100.0

    def test_valores_sao_arredondados_para_duas_casas(self):
        service = _service_com()
        movimentos = [
            {**MOVIMENTO_ENTRADA, "valor": 10.005},
            {**MOVIMENTO_ENTRADA, "id": "mov_3", "valor": 10.005},
        ]

        resultado = service._calcular_fechamento(movimentos)

        assert resultado["entrada_dinheiro"] == 20.01
        assert resultado["saldo"] == 20.01


class TestFechamentoDiario:
    """Testes de fazer_fechamento_diario."""

    def test_ignora_movimentos_de_outros_dias(self):
        movimento_outro_dia = {**MOVIMENTO_ENTRADA, "id": "mov_4", "data": "2026-01-02T10:00:00"}
        service = _service_com([MOVIMENTO_ENTRADA, movimento_outro_dia])

        fechamento = service.fazer_fechamento_diario("2026-01-01")

        assert fechamento.total_entradas == 100.0
        assert fechamento.saldo == 100.0

    def test_saldo_combina_entradas_e_saidas_do_dia(self):
        service = _service_com([MOVIMENTO_ENTRADA, MOVIMENTO_SAIDA])

        fechamento = service.fazer_fechamento_diario("2026-01-01")

        assert fechamento.data == "2026-01-01"
        assert fechamento.total_entradas == 100.0
        assert fechamento.total_saidas == 30.0
        assert fechamento.saldo == 70.0
        assert fechamento.status == "fechado"

    def test_sem_movimentos_retorna_zeros(self):
        service = _service_com()

        fechamento = service.fazer_fechamento_diario("2026-01-01")

        assert fechamento.total_entradas == 0.0
        assert fechamento.total_saidas == 0.0
        assert fechamento.saldo == 0.0

    def test_data_malformada_levanta_value_error(self):
        service = _service_com([{**MOVIMENTO_ENTRADA, "data": "not-a-date"}])

        with pytest.raises(ValueError, match="Data inválida"):
            service.fazer_fechamento_diario("2026-01-01")

    def test_data_ausente_levanta_value_error(self):
        movimento_sem_data = {k: v for k, v in MOVIMENTO_ENTRADA.items() if k != "data"}
        service = _service_com([movimento_sem_data])

        with pytest.raises(ValueError, match="sem data informada"):
            service.fazer_fechamento_diario("2026-01-01")


class TestFechamentoMensal:
    """Testes de fazer_fechamento_mensal."""

    def test_ignora_movimentos_de_outros_meses(self):
        outro_mes = {**MOVIMENTO_ENTRADA, "id": "mov_5", "data": "2026-02-01T10:00:00"}
        service = _service_com([MOVIMENTO_ENTRADA, outro_mes])

        fechamento = service.fazer_fechamento_mensal("2026-01")

        assert fechamento.total_entradas == 100.0
        assert fechamento.saldo == 100.0

    def test_saldo_mensal_agrega_todo_o_mes(self):
        mesmo_mes = {**MOVIMENTO_ENTRADA, "id": "mov_6", "data": "2026-01-31T23:00:00"}
        service = _service_com([MOVIMENTO_ENTRADA, mesmo_mes, MOVIMENTO_SAIDA])

        fechamento = service.fazer_fechamento_mensal("2026-01")

        assert fechamento.mes == "2026-01"
        assert fechamento.total_entradas == 200.0
        assert fechamento.total_saidas == 30.0
        assert fechamento.saldo == 170.0
        assert fechamento.status == "fechado"

    def test_sem_movimentos_no_mes_retorna_zeros(self):
        service = _service_com([MOVIMENTO_ENTRADA])

        fechamento = service.fazer_fechamento_mensal("2025-12")

        assert fechamento.total_entradas == 0.0
        assert fechamento.saldo == 0.0

    def test_data_malformada_levanta_value_error(self):
        service = _service_com([{**MOVIMENTO_ENTRADA, "data": "31/01/2026"}])

        with pytest.raises(ValueError, match="Data inválida"):
            service.fazer_fechamento_mensal("2026-01")