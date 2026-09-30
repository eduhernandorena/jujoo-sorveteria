# Testes unitários - modelos Pydantic sem configuração depreciada
"""Nenhum modelo deve usar `class Config`, removido no Pydantic v3.

O aviso `PydanticDeprecatedSince20` só dispara no momento em que a classe é
definida, então o teste reexecuta cada módulo em um namespace isolado — sem
trocar as classes de verdade, que outros testes já referenciam.
"""
import importlib.util
import warnings
from pathlib import Path

import pytest
from pydantic import BaseModel
from pydantic.warnings import PydanticDeprecatedSince20

from src.models.caixa import MovimentoCaixaResponse
from src.models.compra import CompraResponse
from src.models.materia_prima import MateriaPrimaResponse
from src.models.nfce import NFCe
from src.models.producao import ProducaoResponse
from src.models.venda import VendaResponse

MODELOS_DIR = Path(__file__).resolve().parents[2] / "src" / "models"

MODULOS = ["venda", "caixa", "nfce", "producao", "materia_prima", "compra"]


def _definir_em_namespace_isolado(nome: str):
    """Reexecuta src/models/<nome>.py como módulo separado."""
    spec = importlib.util.spec_from_file_location(
        f"_verificacao_{nome}", MODELOS_DIR / f"{nome}.py"
    )
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


class TestModelosSemConfigDepreciado:
    """A configuração de schema deve usar ConfigDict."""

    @pytest.mark.parametrize("nome", MODULOS)
    def test_definicao_do_modelo_nao_emite_deprecao(self, nome):
        with warnings.catch_warnings(record=True) as capturados:
            warnings.simplefilter("always")
            _definir_em_namespace_isolado(nome)

        deprecacoes = [
            aviso for aviso in capturados
            if issubclass(aviso.category, PydanticDeprecatedSince20)
            and "config" in str(aviso.message).lower()
        ]
        assert not deprecacoes, (
            f"src/models/{nome}.py usa `class Config`, que o Pydantic v3 remove. "
            f"Use `model_config = ConfigDict(...)`."
        )

    @pytest.mark.parametrize(
        "modelo",
        [
            VendaResponse,
            MovimentoCaixaResponse,
            ProducaoResponse,
            MateriaPrimaResponse,
            CompraResponse,
            NFCe,
        ],
        ids=lambda m: m.__name__,
    )
    def test_modelo_expoe_example_no_openapi(self, modelo):
        """A migração precisa preservar os exemplos do /docs.

        Verifica os schemas de resposta (`*Response`), e não os modelos base:
        as rotas não publicam os modelos base, então um exemplo lá não aparece
        no Swagger.
        """
        schema = modelo.model_json_schema()

        assert "example" in schema, f"{modelo.__name__} perdeu o exemplo do OpenAPI"
        assert isinstance(modelo, type) and issubclass(modelo, BaseModel)

    def test_nenhum_arquivo_de_modelo_usa_class_config(self):
        """Rede de segurança textual, caso um modelo novo reintroduza o padrão."""
        offenders = [
            caminho.name
            for caminho in MODELOS_DIR.glob("*.py")
            if "class Config" in caminho.read_text(encoding="utf-8")
        ]
        assert not offenders, f"ainda usam `class Config`: {offenders}"