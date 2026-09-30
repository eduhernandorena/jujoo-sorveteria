# Testes unitários - parse_data_movimento
import pytest

from src.utils.helpers import parse_data_movimento


class TestParseDataMovimento:
    """Contrato de leitura do campo `data` vindo do JSON."""

    def test_converte_data_iso_completa(self):
        resultado = parse_data_movimento("2026-01-15T10:30:00")
        assert resultado.year == 2026
        assert resultado.month == 1
        assert resultado.day == 15
        assert resultado.hour == 10
        assert resultado.minute == 30

    def test_converte_data_iso_com_data_simples(self):
        resultado = parse_data_movimento("2026-01-15")
        assert resultado.year == 2026
        assert resultado.day == 15

    @pytest.mark.parametrize("valor", ["", None])
    def test_valor_vazio_levanta_value_error(self, valor):
        with pytest.raises(ValueError, match="sem data informada"):
            parse_data_movimento(valor)

    @pytest.mark.parametrize(
        "valor",
        ["data-quebrada", "31/01/2026", "15-01-2026", "2026-13-45T99:99:99"],
    )
    def test_data_invalida_levanta_value_error(self, valor):
        with pytest.raises(ValueError, match="Data inválida"):
            parse_data_movimento(valor)

    def test_tipo_invalido_levanta_value_error(self):
        with pytest.raises(ValueError, match="Data inválida"):
            parse_data_movimento(12345)

    def test_mensagem_inclui_o_valor_ofensivo(self):
        """A mensagem de erro precisa apontar qual registro está corrompido."""
        with pytest.raises(ValueError, match="data-quebrada"):
            parse_data_movimento("data-quebrada")