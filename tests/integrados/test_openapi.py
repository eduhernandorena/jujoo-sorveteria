# Testes de integração - exemplos no OpenAPI
"""Os exemplos de uso devem aparecer em /docs.

Regressão: os `json_schema_extra` estavam declarados nos modelos base
(`Venda`, `Compra`, `Producao`, `MateriaPrima`, `MovimentoCaixa`), que não são
expostos por nenhuma rota. A API publica os schemas `*Response`, então o Swagger
mostrava campos vazios enquanto o exemplo existia em código morto.
"""
import pytest

from src.api.main import app


SCHEMAS_COM_EXEMPLARO = [
    "VendaResponse",
    "CompraResponse",
    "ProducaoResponse",
    "MateriaPrimaResponse",
    "MovimentoCaixaResponse",
]


@pytest.fixture(scope="module")
def schemas():
    return app.openapi()["components"]["schemas"]


class TestExemplosNoOpenAPI:
    """Cada schema de resposta publicado carrega um exemplo utilizável."""

    @pytest.mark.parametrize("nome", SCHEMAS_COM_EXEMPLARO)
    def test_schema_publicado_tem_exemplo(self, schemas, nome):
        assert "example" in schemas[nome], f"{nome} publicado sem exemplo em /docs"

    @pytest.mark.parametrize("nome", SCHEMAS_COM_EXEMPLARO)
    def test_exemplo_tem_os_campos_do_schema(self, schemas, nome):
        """O exemplo tem que ser utilizável: cobrir os campos do schema."""
        exemplo = schemas[nome]["example"]
        campos = set(schemas[nome].get("properties", {}))
        assert campos, f"{nome} sem properties no schema"
        assert campos <= set(exemplo), (
            f"exemplo de {nome} não cobre {campos - set(exemplo)}"
        )

    def test_exemplos_sao_reeferenciados_por_uma_rota(self, schemas):
        """Nenhum exemplo pode ficar órfão: precisa haver rota que o use."""
        orfaos = [nome for nome in SCHEMAS_COM_EXEMPLARO if nome not in schemas]
        assert not orfaos, f"schemas sem exemplo: {orfaos}"